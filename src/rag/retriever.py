from typing import List, Dict, Any, Optional
import logging
from src.rag.vectorstore import VectorStore, SearchResult
from src.rag.embedder import Embedder
from src.core.settings import settings
from src.core.telemetry import telemetry

logger = logging.getLogger(__name__)

class Retriever:
    """Sistema de recuperação de documentos com RAG"""
    
    def __init__(self, vector_store: VectorStore, embedder: Embedder):
        self.vector_store = vector_store
        self.embedder = embedder
    
    def retrieve(self, query: str, case_type: str = None, 
                 entities: Dict[str, Any] = None, 
                 k: int = None, 
                 filters: Dict[str, Any] = None) -> List[SearchResult]:
        """Recupera documentos relevantes para a consulta"""
        try:
            start_time = telemetry.log_agent_start("retriever")
            
            k = k or settings.top_k
            
            # Cria embedding da consulta
            query_embedding = self.embedder.create_query_embedding(
                query, case_type, entities
            )
            
            # Define filtros padrão
            default_filters = {
                "jurisdiction": "BR",
                "lang": "pt"
            }
            
            # Adiciona filtros específicos do caso
            if case_type:
                case_filters = self._get_case_filters(case_type)
                default_filters.update(case_filters)
            
            # Adiciona filtros fornecidos
            if filters:
                default_filters.update(filters)
            
            # Busca no vector store
            results = self.vector_store.search(
                query_embedding, 
                k=k, 
                filters=default_filters
            )
            
            # Aplica threshold de similaridade
            threshold = settings.similarity_threshold
            filtered_results = [
                result for result in results 
                if result.score >= threshold
            ]
            
            # Log da consulta RAG
            telemetry.log_rag_query(
                query, 
                len(filtered_results),
                [r.score for r in filtered_results]
            )
            
            telemetry.log_agent_end(
                "retriever", 
                start_time,
                metadata={
                    "query_length": len(query),
                    "case_type": case_type,
                    "results_count": len(filtered_results),
                    "avg_score": sum(r.score for r in filtered_results) / len(filtered_results) if filtered_results else 0
                }
            )
            
            return filtered_results
            
        except Exception as e:
            logger.error(f"Erro na recuperação: {str(e)}")
            telemetry.log_agent_end(
                "retriever", 
                start_time,
                success=False,
                error_message=str(e)
            )
            return []
    
    def retrieve_by_case_type(self, case_type: str, entities: Dict[str, Any] = None) -> List[SearchResult]:
        """Recupera documentos específicos para tipo de caso"""
        case_queries = {
            'cobranca_indevida': 'cobrança indevida direitos consumidor CDC',
            'renegociacao_divida': 'renegociação dívida parcelamento direitos',
            'atraso_entrega': 'atraso entrega prazo direitos consumidor',
            'garantia': 'garantia produto defeito troca devolução',
            'cancelamento': 'cancelamento contrato direitos consumidor',
            'servico_essencial': 'serviço essencial corte suspensão direitos',
            'outros': 'direitos consumidor CDC legislação'
        }
        
        query = case_queries.get(case_type, 'direitos consumidor')
        return self.retrieve(query, case_type, entities)
    
    def retrieve_rights(self, case_type: str, entities: Dict[str, Any] = None) -> List[SearchResult]:
        """Recupera especificamente direitos aplicáveis"""
        rights_queries = {
            'cobranca_indevida': 'direitos consumidor cobrança indevida CDC artigo',
            'renegociacao_divida': 'direitos renegociação dívida parcelamento CDC',
            'atraso_entrega': 'direitos atraso entrega prazo CDC',
            'garantia': 'direitos garantia produto defeito CDC',
            'cancelamento': 'direitos cancelamento contrato CDC',
            'servico_essencial': 'direitos serviço essencial corte CDC',
            'outros': 'direitos fundamentais consumidor CDC'
        }
        
        query = rights_queries.get(case_type, 'direitos consumidor CDC')
        
        # Filtros específicos para direitos
        filters = {
            "content_type": "rights_text"
        }
        
        return self.retrieve(query, case_type, entities, filters=filters)
    
    def retrieve_procedures(self, case_type: str, entities: Dict[str, Any] = None) -> List[SearchResult]:
        """Recupera procedimentos e prazos"""
        procedure_queries = {
            'cobranca_indevida': 'procedimento cobrança indevida prazo CDC',
            'renegociacao_divida': 'procedimento renegociação dívida prazo',
            'atraso_entrega': 'procedimento atraso entrega prazo CDC',
            'garantia': 'procedimento garantia produto prazo CDC',
            'cancelamento': 'procedimento cancelamento contrato prazo',
            'servico_essencial': 'procedimento serviço essencial prazo',
            'outros': 'procedimento direitos consumidor prazo'
        }
        
        query = procedure_queries.get(case_type, 'procedimento direitos consumidor')
        
        # Filtros específicos para procedimentos
        filters = {
            "content_type": "procedural_text"
        }
        
        return self.retrieve(query, case_type, entities, filters=filters)
    
    def retrieve_penalties(self, case_type: str, entities: Dict[str, Any] = None) -> List[SearchResult]:
        """Recupera informações sobre penalidades e sanções"""
        penalty_queries = {
            'cobranca_indevida': 'penalidade cobrança indevida multa CDC',
            'renegociacao_divida': 'penalidade renegociação dívida multa',
            'atraso_entrega': 'penalidade atraso entrega multa CDC',
            'garantia': 'penalidade garantia produto multa CDC',
            'cancelamento': 'penalidade cancelamento contrato multa',
            'servico_essencial': 'penalidade serviço essencial multa',
            'outros': 'penalidade direitos consumidor multa'
        }
        
        query = penalty_queries.get(case_type, 'penalidade direitos consumidor')
        
        # Filtros específicos para penalidades
        filters = {
            "content_type": "penalty_text"
        }
        
        return self.retrieve(query, case_type, entities, filters=filters)
    
    def _get_case_filters(self, case_type: str) -> Dict[str, Any]:
        """Retorna filtros específicos para tipo de caso"""
        filters = {}
        
        # Filtros por setor baseado no tipo de caso
        sector_filters = {
            'servico_essencial': {
                'setor': ['telecomunicacoes', 'energia', 'agua', 'gas']
            }
        }
        
        if case_type in sector_filters:
            filters.update(sector_filters[case_type])
        
        return filters
    
    def get_relevant_sources(self, results: List[SearchResult]) -> List[str]:
        """Extrai fontes relevantes dos resultados"""
        sources = set()
        
        for result in results:
            source = result.metadata.get('source', 'unknown')
            sources.add(source)
        
        return list(sources)
    
    def format_results_for_agent(self, results: List[SearchResult]) -> str:
        """Formata resultados para uso pelos agentes"""
        if not results:
            return "Nenhum documento relevante encontrado."
        
        formatted = []
        
        for i, result in enumerate(results, 1):
            source = result.metadata.get('source', 'Fonte desconhecida')
            url = result.metadata.get('url', '')
            score = result.score
            
            formatted.append(
                f"[{i}] {result.text[:200]}...\n"
                f"    Fonte: {source}\n"
                f"    URL: {url}\n"
                f"    Relevância: {score:.3f}\n"
            )
        
        return "\n".join(formatted)
    
    def get_legal_references(self, results: List[SearchResult]) -> List[str]:
        """Extrai referências legais dos resultados"""
        references = set()
        
        for result in results:
            legal_refs = result.metadata.get('legal_references', [])
            references.update(legal_refs)
        
        return list(references)

