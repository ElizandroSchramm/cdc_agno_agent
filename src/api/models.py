from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from enum import Enum

class CaseStatus(str, Enum):
    """Status possíveis de um caso"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"
    CONSENT_REQUIRED = "consent_required"

class CaseType(str, Enum):
    """Tipos de casos"""
    COBRANCA_INDEVIDA = "cobranca_indevida"
    RENEGOCIACAO_DIVIDA = "renegociacao_divida"
    ATRASO_ENTREGA = "atraso_entrega"
    GARANTIA = "garantia"
    CANCELAMENTO = "cancelamento"
    SERVICO_ESSENCIAL = "servico_essencial"
    OUTROS = "outros"

class UrgencyLevel(str, Enum):
    """Níveis de urgência"""
    BAIXA = "baixa"
    MEDIA = "media"
    ALTA = "alta"

class ConfidenceLevel(str, Enum):
    """Níveis de confiança"""
    BAIXA = "baixa"
    MEDIA = "media"
    ALTA = "alta"

# Modelos de requisição
class CaseRequest(BaseModel):
    """Requisição para processar um caso"""
    user_input: str = Field(
        ..., 
        description="Descrição do problema do consumidor",
        min_length=10,
        max_length=5000
    )
    user_id: Optional[str] = Field(
        None, 
        description="ID do usuário (opcional)"
    )
    consent_given: bool = Field(
        False, 
        description="Consentimento LGPD dado"
    )
    user_name: Optional[str] = Field(
        None,
        description="Nome do usuário"
    )
    user_cpf: Optional[str] = Field(
        None,
        description="CPF do usuário"
    )
    
    @validator('user_input')
    def validate_user_input(cls, v):
        if len(v.strip()) < 10:
            raise ValueError('Descrição deve ter pelo menos 10 caracteres')
        return v.strip()

class ConsentRequest(BaseModel):
    """Requisição para confirmar consentimento"""
    case_id: str = Field(..., description="ID do caso")
    consent: bool = Field(..., description="Confirmação de consentimento")
    user_confirmation: Optional[str] = Field(
        None,
        description="Confirmação adicional do usuário"
    )

class TokenRequest(BaseModel):
    """Requisição para autenticação"""
    username: str = Field(..., description="Nome de usuário")
    password: str = Field(..., description="Senha")
    
    @validator('username')
    def validate_username(cls, v):
        if len(v) < 3:
            raise ValueError('Username deve ter pelo menos 3 caracteres')
        return v.lower()

# Modelos de resposta
class CaseResponse(BaseModel):
    """Resposta de processamento de caso"""
    case_id: str = Field(..., description="ID único do caso")
    status: CaseStatus = Field(..., description="Status atual do caso")
    message: str = Field(..., description="Mensagem de status")
    data: Optional[Dict[str, Any]] = Field(
        None, 
        description="Dados estruturados do caso"
    )
    next_steps: Optional[List[str]] = Field(
        None, 
        description="Próximos passos recomendados"
    )
    recommendations: Optional[List[str]] = Field(
        None, 
        description="Recomendações gerais"
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="Data de criação"
    )
    updated_at: datetime = Field(
        default_factory=datetime.now,
        description="Data da última atualização"
    )

class TokenResponse(BaseModel):
    """Resposta de autenticação"""
    access_token: str = Field(..., description="Token de acesso")
    token_type: str = Field(default="bearer", description="Tipo do token")
    expires_in: int = Field(..., description="Tempo de expiração em segundos")
    user_role: str = Field(..., description="Papel do usuário")

class HealthResponse(BaseModel):
    """Resposta de health check"""
    status: str = Field(..., description="Status da API")
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp da verificação"
    )
    version: str = Field(..., description="Versão da API")
    agents_status: Dict[str, str] = Field(
        ..., 
        description="Status dos agentes"
    )
    uptime: Optional[float] = Field(
        None,
        description="Tempo de atividade em segundos"
    )

class CaseStatusResponse(BaseModel):
    """Resposta de status de caso"""
    case_id: str = Field(..., description="ID do caso")
    status: CaseStatus = Field(..., description="Status atual")
    created_at: datetime = Field(..., description="Data de criação")
    last_updated: datetime = Field(..., description="Última atualização")
    progress: Optional[Dict[str, Any]] = Field(
        None,
        description="Progresso do processamento"
    )

class AgentsStatusResponse(BaseModel):
    """Resposta de status dos agentes"""
    orchestrator: str = Field(..., description="Status do orquestrador")
    retriever: str = Field(..., description="Status do retriever")
    rag_system: str = Field(..., description="Status do sistema RAG")
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp da verificação"
    )
    performance: Optional[Dict[str, Any]] = Field(
        None,
        description="Métricas de performance"
    )

# Modelos internos para comunicação entre agentes
class CaseData(BaseModel):
    """Dados estruturados de um caso"""
    case_id: str
    user_input: str
    user_name: Optional[str] = None
    user_cpf: Optional[str] = None
    tipo_problema: Optional[str] = None
    empresas_envolvidas: List[str] = []
    datas_eventos: List[str] = []
    valores_envolvidos: List[str] = []
    provas_evidencias: List[str] = []
    tentativas_previas: List[str] = []
    preferencia_negociacao: Optional[str] = None
    aceita_negativacao: Optional[bool] = None
    contatos_empresa: List[str] = []
    consentimento_dado: bool = False
    consentimento_necessario: bool = True
    status: str = "intake_pending"
    urgencia: UrgencyLevel = UrgencyLevel.MEDIA
    riscos_identificados: List[str] = []

class ClassificationResult(BaseModel):
    """Resultado da classificação"""
    case_id: str
    classification: CaseType
    entities: Dict[str, Any]
    confidence: ConfidenceLevel
    needs_clarification: bool = False
    questions: List[str] = []
    urgency: UrgencyLevel
    complexity: str = "media"

class RightsAnalysis(BaseModel):
    """Análise de direitos"""
    case_id: str
    resumo_caso: str
    direitos_aplicaveis: List[Dict[str, str]]
    plano_acao_sugerido: List[Dict[str, Any]]
    riscos_limites: List[str]
    documentos_necessarios: List[str]
    prazo_limite: Optional[str] = None

class MessageGeneration(BaseModel):
    """Geração de mensagens"""
    case_id: str
    mensagens_geradas: Dict[str, str]
    placeholders_usados: Dict[str, str]
    status: str
    escalacao: str

# Modelos de erro
class ErrorResponse(BaseModel):
    """Resposta de erro"""
    error: str = Field(..., description="Tipo do erro")
    message: str = Field(..., description="Mensagem de erro")
    details: Optional[Dict[str, Any]] = Field(
        None,
        description="Detalhes adicionais"
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp do erro"
    )
