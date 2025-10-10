from fastapi import FastAPI, HTTPException, Depends, status, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from typing import Optional, List, Dict, Any
import os
import sys
from pathlib import Path
import logging
from datetime import datetime
import asyncio

# Adiciona src ao path
sys.path.append(str(Path(__file__).parent / "src"))

from src.agents.conversational_orchestrator import ConversationalOrchestrator
from src.rag.retriever import Retriever
from src.rag.vectorstore import VectorStore
from src.rag.embedder import Embedder
from src.core.settings import settings
from src.core.telemetry import telemetry
from src.api.conversational_models import (
    MessageRequest, MessageResponse, ConversationStatus, 
    SessionInfo, SessionListResponse, ConversationHistory, ErrorResponse
)
from src.api.models import TokenRequest
from src.api.conversation_service import conversation_service
from src.api.auth import auth_service, get_current_user, get_current_user_info, require_admin
from src.api.settings import api_settings

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Variáveis globais para os agentes
conversational_orchestrator: Optional[ConversationalOrchestrator] = None
retriever: Optional[Retriever] = None
startup_time: Optional[datetime] = None

# Lifespan event handler
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gerencia ciclo de vida da aplicação"""
    global conversational_orchestrator, retriever, startup_time
    
    # Startup
    try:
        startup_time = datetime.now()
        logger.info("Inicializando ReclamAI Conversational API...")
        
        # Valida configurações
        settings.validate()
        logger.info("✅ Configurações validadas")
        
        # Inicializa sistema RAG
        logger.info("🔄 Inicializando sistema RAG...")
        embedder = Embedder()
        vector_store = VectorStore(settings.vector_db_path, embedder.get_embedding_dimension())
        retriever = Retriever(vector_store, embedder)
        logger.info("✅ Sistema RAG inicializado")
        
        # Inicializa orquestrador conversacional
        logger.info("🔄 Inicializando orquestrador conversacional...")
        conversational_orchestrator = ConversationalOrchestrator(retriever)
        logger.info("✅ Orquestrador conversacional inicializado")
        
        logger.info("🚀 ReclamAI Conversational API pronta!")
        
    except Exception as e:
        logger.error(f"Erro na inicialização: {str(e)}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Encerrando ReclamAI Conversational API...")

# Inicialização da aplicação
app = FastAPI(
    title="ReclamAI Conversational API",
    description="API conversacional para o sistema de agentes de defesa do consumidor brasileiro",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    openapi_tags=[
        {
            "name": "conversation",
            "description": "Operações conversacionais principais"
        },
        {
            "name": "sessions",
            "description": "Gerenciamento de sessões"
        },
        {
            "name": "auth",
            "description": "Operações de autenticação"
        },
        {
            "name": "health",
            "description": "Monitoramento da API"
        }
    ]
)

# Configuração CORS - Mais permissiva para desenvolvimento
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Permite todas as origens
    allow_credentials=False,  # Desabilita credentials para evitar problemas
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"],  # Expõe todos os headers para o cliente
)

# ============================================================================
# ENDPOINTS PRINCIPAIS CONVERSACIONAIS
# ============================================================================

@app.options("/{path:path}")
async def options_handler(path: str):
    """Handler para requisições OPTIONS (CORS preflight)"""
    return {"message": "OK"}

@app.get("/", response_model=Dict[str, str], tags=["health"])
async def root():
    """Endpoint raiz"""
    return {
        "message": "ReclamAI Conversational API - Sistema de Agentes para Defesa do Consumidor",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/health",
        "status": "active",
        "main_endpoint": "POST /message"
    }

@app.post("/message", response_model=MessageResponse, tags=["conversation"])
async def send_message(
    message_request: MessageRequest,
    current_user: str = Depends(get_current_user)
):
    """
    🎯 ENDPOINT PRINCIPAL - Envia mensagem para o sistema conversacional
    
    Este é o endpoint principal da API. Envie mensagens aqui e o sistema irá:
    1. Manter contexto da conversa
    2. Coletar informações progressivamente  
    3. Processar o caso através dos agentes
    4. Retornar respostas conversacionais
    
    Para nova conversa: envie apenas 'message'
    Para continuar conversa: envie 'message' + 'session_id'
    """
    try:
        if not conversational_orchestrator:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Sistema não inicializado"
            )
        
        logger.info(f"Processando mensagem para usuário {current_user}")
        
        # Determina session_id
        session_id = message_request.session_id
        if not session_id:
            # Cria nova sessão
            session_id = conversation_service.create_session(current_user)
            logger.info(f"Nova sessão criada: {session_id}")
        
        # Verifica se sessão existe
        session_info = conversation_service.get_session(session_id)
        if not session_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sessão não encontrada"
            )
        
        # Adiciona mensagem do usuário ao histórico
        conversation_service.add_message(
            session_id, 
            "user", 
            message_request.message,
            {"user_id": current_user}
        )
        
        # Obtém histórico da conversa
        conversation_history = conversation_service.get_conversation_history(session_id)
        
        # Processa mensagem com orquestrador conversacional
        result = conversational_orchestrator.process_message(
            message_request.message,
            session_info.case_data,
            conversation_history
        )
        
        # Adiciona resposta do assistente ao histórico
        conversation_service.add_message(
            session_id,
            "assistant", 
            result["message"],
            {"status": result["status"], "needs_input": result["needs_input"]}
        )
        
        # Atualiza dados do caso na sessão
        conversation_service.update_case_data(session_id, result["case_data"])
        
        # Atualiza status da sessão
        conversation_status = ConversationStatus(result["status"])
        conversation_service.update_session_status(session_id, conversation_status)
        
        # Prepara resposta
        response = MessageResponse(
            session_id=session_id,
            message=result["message"],
            status=conversation_status,
            needs_input=result["needs_input"],
            next_steps=result["next_steps"],
            case_data=result["case_data"],
            recommendations=result["recommendations"],
            metadata={
                "user_id": current_user,
                "message_count": len(conversation_history) + 2,  # +2 porque adicionamos user e assistant
                "conversation_state": result["status"]
            }
        )
        
        logger.info(f"Mensagem processada para sessão {session_id}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao processar mensagem: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro interno: {str(e)}"
        )

# ============================================================================
# ENDPOINTS DE GERENCIAMENTO DE SESSÕES
# ============================================================================

@app.get("/sessions", response_model=SessionListResponse, tags=["sessions"])
async def list_sessions(
    current_user: str = Depends(get_current_user),
    limit: int = Query(20, ge=1, le=100)
):
    """Lista sessões do usuário"""
    try:
        sessions = conversation_service.list_user_sessions(current_user, limit)
        
        return SessionListResponse(
            sessions=sessions,
            total=len(sessions)
        )
        
    except Exception as e:
        logger.error(f"Erro ao listar sessões: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro interno: {str(e)}"
        )

@app.get("/sessions/{session_id}", response_model=ConversationHistory, tags=["sessions"])
async def get_session_details(
    session_id: str,
    current_user: str = Depends(get_current_user)
):
    """Obtém detalhes de uma sessão específica"""
    try:
        session_info = conversation_service.get_session(session_id)
        if not session_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sessão não encontrada"
            )
        
        # Obtém histórico da conversa
        messages = conversation_service.get_conversation_history(session_id)
        
        return ConversationHistory(
            session_id=session_id,
            messages=messages,
            case_data=session_info.case_data,
            status=session_info.status,
            created_at=session_info.created_at,
            updated_at=session_info.last_activity
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao obter sessão {session_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro interno: {str(e)}"
        )

@app.delete("/sessions/{session_id}", tags=["sessions"])
async def delete_session(
    session_id: str,
    current_user: str = Depends(get_current_user)
):
    """Remove uma sessão"""
    try:
        session_info = conversation_service.get_session(session_id)
        if not session_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sessão não encontrada"
            )
        
        # TODO: Implementar remoção de sessão
        return {"message": "Sessão removida com sucesso", "session_id": session_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao remover sessão {session_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro interno: {str(e)}"
        )

# ============================================================================
# ENDPOINTS DE AUTENTICAÇÃO
# ============================================================================

@app.post("/auth/token", tags=["auth"])
async def login(token_request: TokenRequest):
    """Autenticação e geração de token"""
    return auth_service.login(token_request)

# ============================================================================
# ENDPOINTS DE MONITORAMENTO
# ============================================================================

@app.get("/health", tags=["health"])
async def health_check():
    """Health check da API"""
    agents_status = {
        "conversational_orchestrator": "active" if conversational_orchestrator else "inactive",
        "retriever": "active" if retriever else "inactive",
        "rag_system": "active" if retriever else "inactive",
        "conversation_service": "active"
    }
    
    uptime = None
    if startup_time:
        uptime = (datetime.now() - startup_time).total_seconds()
    
    return {
        "status": "healthy",
        "timestamp": datetime.now(),
        "version": "2.0.0",
        "agents_status": agents_status,
        "uptime": uptime
    }

@app.get("/stats", tags=["health"])
async def get_statistics(
    current_user: str = Depends(get_current_user),
    admin_user: Dict[str, Any] = Depends(require_admin)
):
    """Obtém estatísticas gerais (apenas admin)"""
    return conversation_service.get_session_statistics()

# ============================================================================
# MIDDLEWARE DE TRATAMENTO DE ERROS
# ============================================================================

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Tratamento global de exceções"""
    logger.error(f"Erro não tratado: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Erro interno do servidor"}
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Tratamento de exceções HTTP"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "conversational_api:app",
        host=api_settings.host,
        port=api_settings.port,
        reload=api_settings.reload,
        log_level=api_settings.log_level
    )
