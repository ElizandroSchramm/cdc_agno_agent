from fastapi import FastAPI, HTTPException, Depends, status, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Optional, List, Dict, Any
import os
import sys
from pathlib import Path
import logging
from datetime import datetime
import asyncio

# Adiciona src ao path
sys.path.append(str(Path(__file__).parent / "src"))

from src.agents.orchestrator import OrchestratorAgent
from src.rag.retriever import Retriever
from src.rag.vectorstore import VectorStore
from src.rag.embedder import Embedder
from src.core.settings import settings
from src.core.telemetry import telemetry
from src.api.models import (
    CaseRequest, CaseResponse, ConsentRequest, TokenRequest, TokenResponse,
    HealthResponse, CaseStatusResponse, AgentsStatusResponse, ErrorResponse
)
from src.api.auth import auth_service, get_current_user, get_current_user_info, require_admin
from src.api.case_service import case_service
from src.api.settings import api_settings

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Inicialização da aplicação
app = FastAPI(
    title="ReclamAI API",
    description="API REST para o sistema de agentes de defesa do consumidor brasileiro",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_tags=[
        {
            "name": "auth",
            "description": "Operações de autenticação"
        },
        {
            "name": "cases",
            "description": "Gerenciamento de casos"
        },
        {
            "name": "agents",
            "description": "Status dos agentes"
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

# Variáveis globais para os agentes
orchestrator: Optional[OrchestratorAgent] = None
retriever: Optional[Retriever] = None
startup_time: Optional[datetime] = None

# Eventos da aplicação
@app.on_event("startup")
async def startup_event():
    """Inicializa os agentes na startup"""
    global orchestrator, retriever, startup_time
    
    try:
        startup_time = datetime.now()
        logger.info("Inicializando ReclamAI API...")
        
        # Valida configurações
        settings.validate()
        logger.info("✅ Configurações validadas")
        
        # Inicializa sistema RAG
        logger.info("🔄 Inicializando sistema RAG...")
        embedder = Embedder()
        vector_store = VectorStore(settings.vector_db_path, embedder.get_embedding_dimension())
        retriever = Retriever(vector_store, embedder)
        logger.info("✅ Sistema RAG inicializado")
        
        # Inicializa orquestrador
        logger.info("🔄 Inicializando orquestrador...")
        orchestrator = OrchestratorAgent(retriever)
        logger.info("✅ Orquestrador inicializado")
        
        logger.info("🚀 ReclamAI API pronta!")
        
    except Exception as e:
        logger.error(f"Erro na inicialização: {str(e)}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup na shutdown"""
    logger.info("Encerrando ReclamAI API...")

# Endpoints da API

@app.options("/{path:path}")
async def options_handler(path: str):
    """Handler para requisições OPTIONS (CORS preflight)"""
    return {"message": "OK"}

@app.get("/", response_model=Dict[str, str], tags=["health"])
async def root():
    """Endpoint raiz"""
    return {
        "message": "ReclamAI API - Sistema de Agentes para Defesa do Consumidor",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "status": "active"
    }

@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check():
    """Health check da API"""
    agents_status = {
        "orchestrator": "active" if orchestrator else "inactive",
        "retriever": "active" if retriever else "inactive",
        "rag_system": "active" if retriever else "inactive",
        "case_service": "active",
        "auth_service": "active"
    }
    
    uptime = None
    if startup_time:
        uptime = (datetime.now() - startup_time).total_seconds()
    
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now(),
        version="1.0.0",
        agents_status=agents_status,
        uptime=uptime
    )

@app.post("/auth/token", response_model=TokenResponse, tags=["auth"])
async def login(token_request: TokenRequest):
    """Autenticação e geração de token"""
    return auth_service.login(token_request)

@app.post("/cases/process", response_model=CaseResponse, tags=["cases"])
async def process_case(
    case_request: CaseRequest,
    current_user: str = Depends(get_current_user)
):
    """Processa um caso de consumidor"""
    try:
        if not orchestrator:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Sistema não inicializado"
            )
        
        logger.info(f"Processando caso para usuário {current_user}")
        
        # Cria caso no banco
        case_response = case_service.create_case(case_request, current_user)
        
        # Se não há consentimento, retorna imediatamente
        if not case_request.consent_given:
            return case_response
        
        # Processa o caso com os agentes
        result = orchestrator.handle(case_request.user_input)
        
        # Atualiza status do caso
        case_service.update_case_status(
            case_response.case_id, 
            "completed", 
            result
        )
        
        # Prepara resposta final
        final_response = CaseResponse(
            case_id=case_response.case_id,
            status="completed",
            message="Caso processado com sucesso",
            data=result,
            next_steps=["Revisar mensagens geradas", "Enviar para empresa"],
            recommendations=["Manter cópias de todos os documentos", "Acompanhar prazos"]
        )
        
        return final_response
        
    except Exception as e:
        logger.error(f"Erro ao processar caso: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro interno: {str(e)}"
        )

@app.post("/cases/{case_id}/consent", response_model=CaseResponse, tags=["cases"])
async def give_consent(
    case_id: str,
    consent_request: ConsentRequest,
    current_user: str = Depends(get_current_user)
):
    """Confirma consentimento para um caso"""
    try:
        if not orchestrator:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Sistema não inicializado"
            )
        
        # Atualiza consentimento no banco
        success = case_service.update_consent(case_id, consent_request.consent, current_user)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Caso não encontrado"
            )
        
        if consent_request.consent:
            # Busca o caso para reprocessar
            case = case_service.get_case(case_id, current_user)
            if not case:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Caso não encontrado"
                )
            
            # Reprocessa com consentimento
            result = orchestrator.handle(case.data["case_data"]["user_input"])
            
            # Atualiza status
            case_service.update_case_status(case_id, "completed", result)
            
            return CaseResponse(
                case_id=case_id,
                status="completed",
                message="Caso processado com sucesso após consentimento",
                data=result,
                next_steps=["Revisar mensagens geradas", "Enviar para empresa"],
                recommendations=["Manter cópias de todos os documentos"]
            )
        else:
            return CaseResponse(
                case_id=case_id,
                status="consent_required",
                message="Consentimento necessário para processar o caso",
                next_steps=["Fornecer consentimento para continuar"]
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao processar consentimento: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro interno: {str(e)}"
        )

@app.get("/cases/{case_id}", response_model=CaseResponse, tags=["cases"])
async def get_case(
    case_id: str,
    current_user: str = Depends(get_current_user)
):
    """Obtém um caso específico"""
    case = case_service.get_case(case_id, current_user)
    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Caso não encontrado"
        )
    return case

@app.get("/cases", response_model=List[CaseResponse], tags=["cases"])
async def list_cases(
    current_user: str = Depends(get_current_user),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """Lista casos do usuário"""
    return case_service.list_user_cases(current_user, limit, offset)

@app.get("/cases/{case_id}/status", response_model=CaseStatusResponse, tags=["cases"])
async def get_case_status(
    case_id: str,
    current_user: str = Depends(get_current_user)
):
    """Obtém status de um caso"""
    case = case_service.get_case(case_id, current_user)
    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Caso não encontrado"
        )
    
    return CaseStatusResponse(
        case_id=case_id,
        status=case.status,
        created_at=case.created_at,
        last_updated=case.updated_at,
        progress=case.data
    )

@app.get("/agents/status", response_model=AgentsStatusResponse, tags=["agents"])
async def get_agents_status(current_user: str = Depends(get_current_user)):
    """Obtém status dos agentes"""
    return AgentsStatusResponse(
        orchestrator="active" if orchestrator else "inactive",
        retriever="active" if retriever else "inactive",
        rag_system="active" if retriever else "inactive",
        timestamp=datetime.now(),
        performance={
            "uptime": (datetime.now() - startup_time).total_seconds() if startup_time else 0,
            "total_cases": case_service.get_case_statistics().get("total_cases", 0)
        }
    )

@app.get("/stats", tags=["agents"])
async def get_statistics(
    current_user: str = Depends(get_current_user),
    admin_user: Dict[str, Any] = Depends(require_admin)
):
    """Obtém estatísticas gerais (apenas admin)"""
    return case_service.get_case_statistics()

@app.get("/activity", tags=["agents"])
async def get_activity_log(
    case_id: Optional[str] = Query(None),
    current_user: str = Depends(get_current_user),
    admin_user: Dict[str, Any] = Depends(require_admin),
    limit: int = Query(100, ge=1, le=1000)
):
    """Obtém log de atividades (apenas admin)"""
    return case_service.get_activity_log(case_id, current_user, limit)

# Middleware de tratamento de erros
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
        "api:app",
        host=api_settings.host,
        port=api_settings.port,
        reload=api_settings.reload,
        log_level=api_settings.log_level
    )
