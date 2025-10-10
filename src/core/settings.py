from dataclasses import dataclass
import os
from typing import Optional
from dotenv import load_dotenv

# Carrega variáveis do arquivo .env
load_dotenv()

@dataclass
class Settings:
    # API Keys
    openai_key: str = os.getenv("OPENAI_API_KEY", "")
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "")
    
    # Modelos
    llm_model: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    embed_model: str = os.getenv("EMBEDDINGS_MODEL", "text-embedding-3-large")
    
    # Banco de dados
    vector_db_path: str = os.getenv("VECTOR_DB_PATH", "./data/index/reclamai.faiss")
    case_db_path: str = os.getenv("CASE_DB_PATH", "./data/processed/cases.sqlite")
    
    # Configurações do Agno
    agno_log_level: str = os.getenv("AGNO_LOG_LEVEL", "INFO")
    
    # Configurações RAG
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "1000"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "150"))
    top_k: int = int(os.getenv("TOP_K", "6"))
    similarity_threshold: float = float(os.getenv("SIMILARITY_THRESHOLD", "0.7"))
    
    # Configurações de negociação
    default_prazo_dias: int = int(os.getenv("DEFAULT_PRAZO_DIAS", "10"))
    
    def validate(self) -> bool:
        """Valida se as configurações essenciais estão presentes"""
        if not self.openai_key and not self.google_api_key:
            raise ValueError("Pelo menos uma API key (OpenAI ou Google) deve ser configurada")
        return True

settings = Settings()

