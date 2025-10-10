# Arquivo de inicialização para o pacote src

# Importa configurações principais
from .core.settings import settings
from .core.telemetry import telemetry
from .core.utils import *

# Importa agentes principais
from .agents.orchestrator import OrchestratorAgent
from .agents.intake import IntakeAgent
from .agents.classifier import ClassifierAgent
from .agents.rights import RightsAgent
from .agents.negotiator import NegotiatorAgent

# Importa sistema RAG
from .rag.retriever import Retriever
from .rag.vectorstore import VectorStore
from .rag.embedder import Embedder
from .rag.loaders import DocumentLoader
from .rag.splitter import DocumentSplitter

__version__ = "0.1.0"
__author__ = "ReclamAI Team"
__description__ = "Agente de Defesa do Consumidor usando Agno Framework"

__all__ = [
    "settings",
    "telemetry", 
    "OrchestratorAgent",
    "IntakeAgent",
    "ClassifierAgent", 
    "RightsAgent",
    "NegotiatorAgent",
    "Retriever",
    "VectorStore",
    "Embedder",
    "DocumentLoader",
    "DocumentSplitter"
]

