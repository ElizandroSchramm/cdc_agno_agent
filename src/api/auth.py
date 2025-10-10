from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import os
import logging
import hashlib
import bcrypt

from src.api.models import TokenRequest, TokenResponse
from src.api.settings import api_settings

logger = logging.getLogger(__name__)

# Configuração de segurança
security = HTTPBearer()

class AuthService:
    """Serviço de autenticação"""
    
    def __init__(self):
        self.secret_key = api_settings.secret_key
        self.algorithm = api_settings.algorithm
        self.access_token_expire_minutes = api_settings.access_token_expire_minutes
        
        # Usuários mock (em produção, usar banco de dados)
        self.users_db = {
            "admin": {
                "username": "admin",
                "hashed_password": self._hash_password(api_settings.admin_password),
                "role": "admin",
                "permissions": ["read", "write", "admin"]
            },
            "user": {
                "username": "user", 
                "hashed_password": self._hash_password(api_settings.user_password),
                "role": "user",
                "permissions": ["read", "write"]
            },
            "api": {
                "username": "api",
                "hashed_password": self._hash_password(api_settings.api_password),
                "role": "api",
                "permissions": ["read", "write"]
            }
        }
    
    def _preprocess_password(self, password: str) -> bytes:
        """
        Pré-processa a senha para compatibilidade com bcrypt.
        Usa SHA-256 para reduzir senhas longas a um hash fixo de 32 bytes.
        """
        # Se a senha for muito longa (> 72 bytes), aplica SHA-256 primeiro
        password_bytes = password.encode('utf-8')
        if len(password_bytes) > 72:
            # Usa SHA-256 para criar um hash de tamanho fixo (32 bytes)
            sha256_hash = hashlib.sha256(password_bytes).digest()
            return sha256_hash
        return password_bytes
    
    def _hash_password(self, password: str) -> str:
        """
        Gera hash da senha usando bcrypt diretamente com pré-processamento adequado.
        """
        processed_password = self._preprocess_password(password)
        # Gera salt e hash usando bcrypt diretamente
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(processed_password, salt)
        return hashed.decode('utf-8')
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verifica senha usando bcrypt diretamente com o mesmo pré-processamento usado no hash"""
        processed_password = self._preprocess_password(plain_password)
        hashed_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(processed_password, hashed_bytes)
    
    def get_password_hash(self, password: str) -> str:
        """Gera hash da senha usando o método interno"""
        return self._hash_password(password)
    
    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """Cria token de acesso"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verifica token de acesso"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            username: str = payload.get("sub")
            if username is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token inválido",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            return payload
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Autentica usuário"""
        user = self.users_db.get(username)
        if not user:
            return None
        if not self.verify_password(password, user["hashed_password"]):
            return None
        return user
    
    def login(self, token_request: TokenRequest) -> TokenResponse:
        """Realiza login e retorna token"""
        user = self.authenticate_user(token_request.username, token_request.password)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuário ou senha incorretos",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        access_token_expires = timedelta(minutes=self.access_token_expire_minutes)
        access_token = self.create_access_token(
            data={
                "sub": user["username"], 
                "role": user["role"],
                "permissions": user["permissions"]
            }, 
            expires_delta=access_token_expires
        )
        
        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=self.access_token_expire_minutes * 60,
            user_role=user["role"]
        )
    
    def get_current_user(self, credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
        """Obtém usuário atual a partir do token"""
        payload = self.verify_token(credentials.credentials)
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return username
    
    def get_current_user_info(self, credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
        """Obtém informações completas do usuário atual"""
        payload = self.verify_token(credentials.credentials)
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        user_info = {
            "username": username,
            "role": payload.get("role"),
            "permissions": payload.get("permissions", []),
            "exp": payload.get("exp")
        }
        return user_info
    
    def check_permission(self, user_info: Dict[str, Any], required_permission: str) -> bool:
        """Verifica se usuário tem permissão específica"""
        user_permissions = user_info.get("permissions", [])
        return required_permission in user_permissions or "admin" in user_permissions
    
    def require_permission(self, required_permission: str):
        """Decorator para exigir permissão específica"""
        def permission_dependency(user_info: Dict[str, Any] = Depends(self.get_current_user_info)):
            if not self.check_permission(user_info, required_permission):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permissão '{required_permission}' necessária"
                )
            return user_info
        return permission_dependency

# Instância global do serviço de autenticação
auth_service = AuthService()

# Dependências para injeção
def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """Dependência para obter usuário atual"""
    return auth_service.get_current_user(credentials)

def get_current_user_info(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    """Dependência para obter informações do usuário atual"""
    return auth_service.get_current_user_info(credentials)

def require_admin(user_info: Dict[str, Any] = Depends(get_current_user_info)) -> Dict[str, Any]:
    """Dependência para exigir permissão de admin"""
    if not auth_service.check_permission(user_info, "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permissão de administrador necessária"
        )
    return user_info

def require_write_permission(user_info: Dict[str, Any] = Depends(get_current_user_info)) -> Dict[str, Any]:
    """Dependência para exigir permissão de escrita"""
    if not auth_service.check_permission(user_info, "write"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permissão de escrita necessária"
        )
    return user_info
