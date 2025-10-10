import faiss
import pickle
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
import os
import logging
from dataclasses import dataclass
from src.rag.splitter import Chunk
from src.core.telemetry import telemetry

logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    text: str
    metadata: Dict[str, Any]
    score: float
    chunk_id: str

class VectorStore:
    """Armazenamento vetorial usando FAISS"""
    
    def __init__(self, path: str, dimension: int = 1536):
        self.path = path
        self.dimension = dimension
        self.index = None
        self.metadata_store = {}
        self.chunk_store = {}
        
        # Cria diretório se não existir
        os.makedirs(os.path.dirname(path), exist_ok=True)
        
        # Carrega índice existente ou cria novo
        self._load_or_create_index()
    
    def _load_or_create_index(self):
        """Carrega índice existente ou cria novo"""
        try:
            if os.path.exists(self.path):
                self.index = faiss.read_index(self.path)
                self._load_metadata()
                logger.info(f"Índice carregado de {self.path}")
            else:
                # Cria novo índice FAISS
                self.index = faiss.IndexFlatIP(self.dimension)  # Inner Product (similaridade coseno)
                logger.info(f"Novo índice criado em {self.path}")
        except Exception as e:
            logger.error(f"Erro ao carregar índice: {str(e)}")
            # Cria índice vazio em caso de erro
            self.index = faiss.IndexFlatIP(self.dimension)
    
    def _load_metadata(self):
        """Carrega metadados do arquivo"""
        metadata_path = self.path.replace('.faiss', '_metadata.pkl')
        chunks_path = self.path.replace('.faiss', '_chunks.pkl')
        
        try:
            if os.path.exists(metadata_path):
                with open(metadata_path, 'rb') as f:
                    self.metadata_store = pickle.load(f)
            
            if os.path.exists(chunks_path):
                with open(chunks_path, 'rb') as f:
                    self.chunk_store = pickle.load(f)
                    
        except Exception as e:
            logger.error(f"Erro ao carregar metadados: {str(e)}")
            self.metadata_store = {}
            self.chunk_store = {}
    
    def _save_metadata(self):
        """Salva metadados em arquivo"""
        metadata_path = self.path.replace('.faiss', '_metadata.pkl')
        chunks_path = self.path.replace('.faiss', '_chunks.pkl')
        
        try:
            with open(metadata_path, 'wb') as f:
                pickle.dump(self.metadata_store, f)
            
            with open(chunks_path, 'wb') as f:
                pickle.dump(self.chunk_store, f)
                
        except Exception as e:
            logger.error(f"Erro ao salvar metadados: {str(e)}")
    
    def upsert(self, chunks: List[Chunk], embeddings: List[List[float]]):
        """Insere ou atualiza chunks com embeddings"""
        try:
            start_time = telemetry.log_agent_start("vectorstore_upsert")
            
            if len(chunks) != len(embeddings):
                raise ValueError("Número de chunks e embeddings deve ser igual")
            
            # Normaliza embeddings
            normalized_embeddings = []
            for embedding in embeddings:
                embedding_array = np.array(embedding)
                norm = np.linalg.norm(embedding_array)
                if norm > 0:
                    normalized_embeddings.append((embedding_array / norm).astype('float32'))
                else:
                    normalized_embeddings.append(embedding_array.astype('float32'))
            
            # Converte para array numpy
            embeddings_array = np.vstack(normalized_embeddings)
            
            # Adiciona ao índice FAISS
            self.index.add(embeddings_array)
            
            # Armazena metadados e chunks
            start_id = self.index.ntotal - len(chunks)
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                chunk_id = f"{start_id + i}"
                
                self.metadata_store[chunk_id] = {
                    **chunk.metadata,
                    "chunk_id": chunk.chunk_id,
                    "start_pos": chunk.start_pos,
                    "end_pos": chunk.end_pos
                }
                
                self.chunk_store[chunk_id] = chunk.text
            
            # Salva metadados
            self._save_metadata()
            
            # Salva índice
            faiss.write_index(self.index, self.path)
            
            telemetry.log_agent_end(
                "vectorstore_upsert", 
                start_time,
                metadata={"chunks_added": len(chunks)}
            )
            
            logger.info(f"Adicionados {len(chunks)} chunks ao índice")
            
        except Exception as e:
            logger.error(f"Erro ao inserir chunks: {str(e)}")
            telemetry.log_agent_end(
                "vectorstore_upsert", 
                start_time,
                success=False,
                error_message=str(e)
            )
            raise
    
    def search(self, query_embedding: List[float], k: int = 6, 
               filters: Dict[str, Any] = None) -> List[SearchResult]:
        """Busca documentos similares"""
        try:
            start_time = telemetry.log_agent_start("vectorstore_search")
            
            # Normaliza embedding da consulta
            query_array = np.array(query_embedding).astype('float32')
            norm = np.linalg.norm(query_array)
            if norm > 0:
                query_array = query_array / norm
            
            # Busca no índice FAISS
            query_array = query_array.reshape(1, -1)
            scores, indices = self.index.search(query_array, k)
            
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx == -1:  # Índice inválido
                    continue
                
                chunk_id = str(idx)
                
                # Aplica filtros se fornecidos
                if filters and not self._matches_filters(chunk_id, filters):
                    continue
                
                if chunk_id in self.metadata_store and chunk_id in self.chunk_store:
                    result = SearchResult(
                        text=self.chunk_store[chunk_id],
                        metadata=self.metadata_store[chunk_id],
                        score=float(score),
                        chunk_id=chunk_id
                    )
                    results.append(result)
            
            telemetry.log_agent_end(
                "vectorstore_search", 
                start_time,
                metadata={"results_count": len(results), "k": k}
            )
            
            return results
            
        except Exception as e:
            logger.error(f"Erro na busca: {str(e)}")
            telemetry.log_agent_end(
                "vectorstore_search", 
                start_time,
                success=False,
                error_message=str(e)
            )
            return []
    
    def _matches_filters(self, chunk_id: str, filters: Dict[str, Any]) -> bool:
        """Verifica se chunk atende aos filtros"""
        if chunk_id not in self.metadata_store:
            return False
        
        metadata = self.metadata_store[chunk_id]
        
        for key, value in filters.items():
            if key not in metadata:
                return False
            
            if isinstance(value, list):
                if metadata[key] not in value:
                    return False
            else:
                if metadata[key] != value:
                    return False
        
        return True
    
    def get_stats(self) -> Dict[str, Any]:
        """Retorna estatísticas do índice"""
        return {
            "total_chunks": self.index.ntotal,
            "dimension": self.dimension,
            "index_type": "FAISS_IndexFlatIP",
            "metadata_count": len(self.metadata_store),
            "chunk_count": len(self.chunk_store)
        }
    
    def clear(self):
        """Limpa todo o índice"""
        self.index = faiss.IndexFlatIP(self.dimension)
        self.metadata_store = {}
        self.chunk_store = {}
        
        # Remove arquivos
        if os.path.exists(self.path):
            os.remove(self.path)
        
        metadata_path = self.path.replace('.faiss', '_metadata.pkl')
        chunks_path = self.path.replace('.faiss', '_chunks.pkl')
        
        if os.path.exists(metadata_path):
            os.remove(metadata_path)
        
        if os.path.exists(chunks_path):
            os.remove(chunks_path)
        
        logger.info("Índice limpo com sucesso")
    
    def rebuild_index(self):
        """Reconstrói índice do zero"""
        logger.info("Reconstruindo índice...")
        
        # Salva dados atuais
        old_metadata = self.metadata_store.copy()
        old_chunks = self.chunk_store.copy()
        
        # Limpa índice
        self.clear()
        
        # Reconstrói
        self._load_or_create_index()
        
        logger.info("Índice reconstruído")
        
        return old_metadata, old_chunks

