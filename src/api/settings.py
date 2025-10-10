from pydantic_settings import BaseSettings
from typing import Optional
import os

class APISettings(BaseSettings):
    """Configurações específicas da API"""
    
    # Configurações do servidor
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = True
    log_level: str = "info"
    
    # Configurações de segurança
    secret_key: str = ""
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Configurações CORS
    cors_origins: list = ["*"]
    cors_allow_credentials: bool = True
    cors_allow_methods: list = ["*"]
    cors_allow_headers: list = ["*"]
    
    # Configurações de usuários (em produção, usar banco)
    admin_password: str = ""
    user_password: str = ""
    api_password: str = ""
    
    # Configurações de rate limiting
    rate_limit_requests: int = 100
    rate_limit_window: int = 60  # segundos
    
    # Configurações de logging
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    log_file: Optional[str] = None
    
    # API Keys (opcional - para compatibilidade com outras configurações)
    google_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    
    class Config:
        env_file = ".env"
        env_prefix = "API_"
        extra = "ignore"  # Ignora campos extras em vez de rejeitar

api_settings = APISettings()
