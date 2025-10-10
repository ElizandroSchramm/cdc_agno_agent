import re
from typing import List, Dict, Any
from dataclasses import dataclass

@dataclass
class Chunk:
    text: str
    metadata: Dict[str, Any]
    chunk_id: str
    start_pos: int
    end_pos: int

class DocumentSplitter:
    """Divisor de documentos em chunks para RAG"""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 150):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def split_document(self, document: Dict[str, Any]) -> List[Chunk]:
        """Divide documento em chunks"""
        content = document.get("content", "")
        metadata = document.get("metadata", {})
        source = document.get("source", "unknown")
        url = document.get("url", "")
        
        # Limpa o conteúdo HTML se necessário
        if document.get("type") == "html":
            content = self._clean_html(content)
        
        # Divide por parágrafos primeiro
        paragraphs = self._split_by_paragraphs(content)
        
        chunks = []
        chunk_id = 0
        
        for paragraph in paragraphs:
            if len(paragraph) <= self.chunk_size:
                # Parágrafo cabe em um chunk
                chunk = Chunk(
                    text=paragraph,
                    metadata={
                        **metadata,
                        "source": source,
                        "url": url,
                        "chunk_type": "paragraph"
                    },
                    chunk_id=f"{source}_{chunk_id}",
                    start_pos=0,
                    end_pos=len(paragraph)
                )
                chunks.append(chunk)
                chunk_id += 1
            else:
                # Parágrafo muito grande, divide em sentenças
                sentence_chunks = self._split_by_sentences(
                    paragraph, metadata, source, url, chunk_id
                )
                chunks.extend(sentence_chunks)
                chunk_id += len(sentence_chunks)
        
        return chunks
    
    def _clean_html(self, html_content: str) -> str:
        """Remove tags HTML e limpa conteúdo"""
        # Remove scripts e styles
        html_content = re.sub(r'<script.*?</script>', '', html_content, flags=re.DOTALL)
        html_content = re.sub(r'<style.*?</style>', '', html_content, flags=re.DOTALL)
        
        # Remove tags HTML
        html_content = re.sub(r'<[^>]+>', '', html_content)
        
        # Decodifica entidades HTML
        html_content = html_content.replace('&nbsp;', ' ')
        html_content = html_content.replace('&amp;', '&')
        html_content = html_content.replace('&lt;', '<')
        html_content = html_content.replace('&gt;', '>')
        html_content = html_content.replace('&quot;', '"')
        
        # Normaliza espaços
        html_content = re.sub(r'\s+', ' ', html_content)
        
        return html_content.strip()
    
    def _split_by_paragraphs(self, text: str) -> List[str]:
        """Divide texto por parágrafos"""
        # Divide por quebras de linha duplas ou tags de parágrafo
        paragraphs = re.split(r'\n\s*\n|</p>', text)
        
        # Filtra parágrafos vazios e muito pequenos
        paragraphs = [p.strip() for p in paragraphs if len(p.strip()) > 50]
        
        return paragraphs
    
    def _split_by_sentences(self, text: str, metadata: Dict, source: str, 
                           url: str, start_chunk_id: int) -> List[Chunk]:
        """Divide texto longo por sentenças"""
        # Padrão para sentenças em português
        sentence_pattern = r'[.!?]+(?:\s|$)'
        sentences = re.split(sentence_pattern, text)
        
        chunks = []
        current_chunk = ""
        chunk_id = start_chunk_id
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Se adicionar esta sentença exceder o tamanho do chunk
            if len(current_chunk) + len(sentence) > self.chunk_size:
                if current_chunk:
                    # Salva chunk atual
                    chunk = Chunk(
                        text=current_chunk.strip(),
                        metadata={
                            **metadata,
                            "source": source,
                            "url": url,
                            "chunk_type": "sentence_group"
                        },
                        chunk_id=f"{source}_{chunk_id}",
                        start_pos=0,
                        end_pos=len(current_chunk)
                    )
                    chunks.append(chunk)
                    chunk_id += 1
                
                # Inicia novo chunk com overlap
                overlap_text = self._get_overlap_text(current_chunk)
                current_chunk = overlap_text + sentence
            else:
                current_chunk += " " + sentence if current_chunk else sentence
        
        # Adiciona último chunk se não estiver vazio
        if current_chunk.strip():
            chunk = Chunk(
                text=current_chunk.strip(),
                metadata={
                    **metadata,
                    "source": source,
                    "url": url,
                    "chunk_type": "sentence_group"
                },
                chunk_id=f"{source}_{chunk_id}",
                start_pos=0,
                end_pos=len(current_chunk)
            )
            chunks.append(chunk)
        
        return chunks
    
    def _get_overlap_text(self, text: str) -> str:
        """Obtém texto de overlap do final do chunk anterior"""
        if len(text) <= self.chunk_overlap:
            return text
        
        # Pega as últimas palavras até o limite de overlap
        words = text.split()
        overlap_words = []
        current_length = 0
        
        for word in reversed(words):
            if current_length + len(word) + 1 <= self.chunk_overlap:
                overlap_words.insert(0, word)
                current_length += len(word) + 1
            else:
                break
        
        return " ".join(overlap_words) + " " if overlap_words else ""
    
    def extract_legal_references(self, text: str) -> List[str]:
        """Extrai referências legais do texto"""
        patterns = [
            r'Art\.?\s*\d+[º°]?',
            r'Lei\s+n[º°]?\s*\d+',
            r'Decreto\s+n[º°]?\s*\d+',
            r'Resolução\s+n[º°]?\s*\d+',
            r'Portaria\s+n[º°]?\s*\d+',
            r'CDC',
            r'Código\s+de\s+Defesa\s+do\s+Consumidor',
        ]
        
        references = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            references.extend(matches)
        
        return list(set(references))  # Remove duplicatas
    
    def enhance_chunk_metadata(self, chunk: Chunk) -> Chunk:
        """Melhora metadados do chunk"""
        # Extrai referências legais
        legal_refs = self.extract_legal_references(chunk.text)
        if legal_refs:
            chunk.metadata["legal_references"] = legal_refs
        
        # Identifica tipo de conteúdo
        content_type = self._identify_content_type(chunk.text)
        chunk.metadata["content_type"] = content_type
        
        # Conta palavras
        word_count = len(chunk.text.split())
        chunk.metadata["word_count"] = word_count
        
        return chunk
    
    def _identify_content_type(self, text: str) -> str:
        """Identifica tipo de conteúdo do chunk"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['artigo', 'art.', 'lei', 'decreto']):
            return "legal_text"
        elif any(word in text_lower for word in ['direito', 'dever', 'obrigação']):
            return "rights_text"
        elif any(word in text_lower for word in ['prazo', 'prazo', 'tempo', 'dias']):
            return "procedural_text"
        elif any(word in text_lower for word in ['penalidade', 'multa', 'sanção']):
            return "penalty_text"
        else:
            return "general_text"

