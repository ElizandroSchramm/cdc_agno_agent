from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from enum import Enum

class ConversationStatus(str, Enum):
    """Status da conversa"""
    ACTIVE = "active"
    COMPLETED = "completed"
    WAITING_INPUT = "waiting_input"
    ERROR = "error"

class MessageRole(str, Enum):
    """Papel da mensagem"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"

class MessageRequest(BaseModel):
    """Request para enviar mensagem"""
    message: str = Field(..., description="Mensagem do usuário")
    session_id: Optional[str] = Field(None, description="ID da sessão (opcional para nova conversa)")
    user_id: Optional[str] = Field(None, description="ID do usuário (opcional)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Preciso de ajuda com uma cobrança indevida da empresa X",
                "session_id": "sess_123456",
                "user_id": "user_789"
            }
        }

class MessageResponse(BaseModel):
    """Response da mensagem"""
    session_id: str = Field(..., description="ID da sessão")
    message: str = Field(..., description="Resposta do assistente")
    status: ConversationStatus = Field(..., description="Status da conversa")
    needs_input: bool = Field(..., description="Se precisa de mais informações do usuário")
    next_steps: List[str] = Field(default_factory=list, description="Próximos passos sugeridos")
    case_data: Optional[Dict[str, Any]] = Field(None, description="Dados coletados do caso")
    recommendations: List[str] = Field(default_factory=list, description="Recomendações")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadados da conversa")
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "sess_123456",
                "message": "Entendi que você tem um problema com cobrança indevida. Para te ajudar melhor, preciso de algumas informações: qual empresa está cobrando?",
                "status": "waiting_input",
                "needs_input": True,
                "next_steps": ["Informar nome da empresa", "Descrever o problema"],
                "case_data": {
                    "case_type": "cobranca_indevida",
                    "progress": 0.2
                },
                "recommendations": ["Tenha em mãos os documentos da cobrança"]
            }
        }

class SessionInfo(BaseModel):
    """Informações da sessão"""
    session_id: str
    user_id: Optional[str]
    status: ConversationStatus
    created_at: datetime
    last_activity: datetime
    message_count: int
    case_data: Optional[Dict[str, Any]]
    
class SessionListResponse(BaseModel):
    """Lista de sessões"""
    sessions: List[SessionInfo]
    total: int
    
class ConversationHistory(BaseModel):
    """Histórico da conversa"""
    session_id: str
    messages: List[Dict[str, Any]]
    case_data: Optional[Dict[str, Any]]
    status: ConversationStatus
    created_at: datetime
    updated_at: datetime

class ErrorResponse(BaseModel):
    """Response de erro"""
    error: str
    message: str
    session_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
