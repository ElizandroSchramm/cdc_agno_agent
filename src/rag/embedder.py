from typing import List, Dict, Any, Optional
import numpy as np
from agno.models.openai import OpenAIChat
from agno.models.google import Gemini
from src.core.settings import settings
from src.core.telemetry import telemetry
import logging

logger = logging.getLogger(__name__)

class Embedder:
    """Gerador de embeddings para documentos"""
    
    def __init__(self, model_name: str = None):
        self.model_name = model_name or settings.embed_model
        
        # Inicializa modelo baseado na configuração
        if settings.openai_key:
            self.model = OpenAIChat(
                id=self.model_name,
                api_key=settings.openai_key
            )
        elif settings.google_api_key:
            self.model = Gemini(
                id=self.model_name,
                api_key=settings.google_api_key
            )
        else:
            raise ValueError("Nenhuma API key configurada para embeddings")
    
    def embed_text(self, text: str) -> List[float]:
        """Gera embedding para um texto"""
        try:
            start_time = telemetry.log_agent_start("embedder")
            
            # Usa o modelo do Agno para gerar embedding
            embedding = self.model.embed(text)
            
            telemetry.log_agent_end(
                "embedder", 
                start_time,
                metadata={"text_length": len(text), "model": self.model_name}
            )
            
            return embedding
            
        except Exception as e:
            logger.error(f"Erro ao gerar embedding: {str(e)}")
            telemetry.log_agent_end(
                "embedder", 
                start_time,
                success=False,
                error_message=str(e)
            )
            raise
    
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Gera embeddings para múltiplos textos"""
        embeddings = []
        
        for text in texts:
            try:
                embedding = self.embed_text(text)
                embeddings.append(embedding)
            except Exception as e:
                logger.error(f"Erro ao gerar embedding para texto: {str(e)}")
                # Adiciona embedding zero em caso de erro
                embeddings.append([0.0] * 1536)  # Tamanho padrão do OpenAI
        
        return embeddings
    
    def get_embedding_dimension(self) -> int:
        """Retorna dimensão dos embeddings"""
        # Dimensões padrão por modelo
        dimensions = {
            "text-embedding-3-small": 1536,
            "text-embedding-3-large": 3072,
            "text-embedding-ada-002": 1536,
            "text-multilingual-embedding-002": 768,
        }
        
        return dimensions.get(self.model_name, 1536)
    
    def normalize_embedding(self, embedding: List[float]) -> List[float]:
        """Normaliza embedding para busca por similaridade"""
        embedding_array = np.array(embedding)
        norm = np.linalg.norm(embedding_array)
        
        if norm == 0:
            return embedding
        
        return (embedding_array / norm).tolist()
    
    def calculate_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Calcula similaridade coseno entre dois embeddings"""
        try:
            emb1 = np.array(embedding1)
            emb2 = np.array(embedding2)
            
            # Normaliza os embeddings
            emb1_norm = emb1 / np.linalg.norm(emb1)
            emb2_norm = emb2 / np.linalg.norm(emb2)
            
            # Calcula similaridade coseno
            similarity = np.dot(emb1_norm, emb2_norm)
            
            return float(similarity)
            
        except Exception as e:
            logger.error(f"Erro ao calcular similaridade: {str(e)}")
            return 0.0
    
    def find_most_similar(self, query_embedding: List[float], 
                         document_embeddings: List[List[float]], 
                         top_k: int = 5) -> List[tuple]:
        """Encontra documentos mais similares à consulta"""
        similarities = []
        
        for i, doc_embedding in enumerate(document_embeddings):
            similarity = self.calculate_similarity(query_embedding, doc_embedding)
            similarities.append((i, similarity))
        
        # Ordena por similaridade (maior primeiro)
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return similarities[:top_k]
    
    def create_query_embedding(self, query: str, case_type: str = None, 
                             entities: Dict[str, Any] = None) -> List[float]:
        """Cria embedding otimizado para consulta baseado no contexto"""
        # Enriquece a consulta com contexto
        enriched_query = self._enrich_query(query, case_type, entities)
        
        return self.embed_text(enriched_query)
    
    def _enrich_query(self, query: str, case_type: str = None, 
                     entities: Dict[str, Any] = None) -> str:
        """ Enriquece consulta com contexto para melhor recuperação"""
        enriched_parts = [query]
        
        # Adiciona tipo de caso
        if case_type:
            case_context = {
                'cobranca_indevida': 'cobrança indevida direitos consumidor CDC',
                'renegociacao_divida': 'renegociação dívida parcelamento direitos',
                'atraso_entrega': 'atraso entrega prazo direitos consumidor',
                'garantia': 'garantia produto defeito troca devolução',
                'cancelamento': 'cancelamento contrato direitos consumidor',
                'servico_essencial': 'serviço essencial corte suspensão direitos',
                'outros': 'direitos consumidor CDC'
            }
            enriched_parts.append(case_context.get(case_type, ''))
        
        # Adiciona contexto de entidades
        if entities:
            if 'empresa' in entities:
                enriched_parts.append(f"empresa {entities['empresa']}")
            
            if 'setor' in entities:
                enriched_parts.append(f"setor {entities['setor']}")
        
        # Adiciona contexto geral de direitos do consumidor
        enriched_parts.append("direitos consumidor Brasil CDC legislação")
        
        return " ".join(filter(None, enriched_parts))

