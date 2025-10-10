import os
import requests
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse
import logging

logger = logging.getLogger(__name__)

class DocumentLoader:
    """Carregador de documentos para fontes públicas brasileiras"""
    
    def __init__(self):
        self.supported_sources = {
            'planalto.gov.br': self._load_from_planalto,
            'consumidor.gov.br': self._load_from_consumidor,
            'procon.sp.gov.br': self._load_from_procon,
            'bacen.gov.br': self._load_from_bacen,
            'anatel.gov.br': self._load_from_anatel,
            'aneel.gov.br': self._load_from_aneel,
            'ans.gov.br': self._load_from_ans,
        }
    
    def load_from_url(self, url: str) -> Dict[str, Any]:
        """Carrega documento de URL"""
        try:
            domain = urlparse(url).netloc.lower()
            
            for source_domain, loader_func in self.supported_sources.items():
                if source_domain in domain:
                    return loader_func(url)
            
            # Fallback para carregamento genérico
            return self._load_generic(url)
            
        except Exception as e:
            logger.error(f"Erro ao carregar documento de {url}: {str(e)}")
            return {"error": str(e), "url": url}
    
    def _load_from_planalto(self, url: str) -> Dict[str, Any]:
        """Carrega documentos do Planalto (CDC, etc.)"""
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            return {
                "content": response.text,
                "source": "planalto.gov.br",
                "url": url,
                "type": "html",
                "metadata": {
                    "jurisdiction": "BR",
                    "lang": "pt",
                    "orgao": "Presidência da República"
                }
            }
        except Exception as e:
            return {"error": str(e), "url": url}
    
    def _load_from_consumidor(self, url: str) -> Dict[str, Any]:
        """Carrega documentos do Consumidor.gov.br"""
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            return {
                "content": response.text,
                "source": "consumidor.gov.br",
                "url": url,
                "type": "html",
                "metadata": {
                    "jurisdiction": "BR",
                    "lang": "pt",
                    "orgao": "MDIC"
                }
            }
        except Exception as e:
            return {"error": str(e), "url": url}
    
    def _load_from_procon(self, url: str) -> Dict[str, Any]:
        """Carrega documentos do Procon"""
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            return {
                "content": response.text,
                "source": "procon.sp.gov.br",
                "url": url,
                "type": "html",
                "metadata": {
                    "jurisdiction": "BR",
                    "lang": "pt",
                    "orgao": "Procon-SP"
                }
            }
        except Exception as e:
            return {"error": str(e), "url": url}
    
    def _load_from_bacen(self, url: str) -> Dict[str, Any]:
        """Carrega documentos do Banco Central"""
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            return {
                "content": response.text,
                "source": "bacen.gov.br",
                "url": url,
                "type": "html",
                "metadata": {
                    "jurisdiction": "BR",
                    "lang": "pt",
                    "orgao": "Banco Central"
                }
            }
        except Exception as e:
            return {"error": str(e), "url": url}
    
    def _load_from_anatel(self, url: str) -> Dict[str, Any]:
        """Carrega documentos da ANATEL"""
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            return {
                "content": response.text,
                "source": "anatel.gov.br",
                "url": url,
                "type": "html",
                "metadata": {
                    "jurisdiction": "BR",
                    "lang": "pt",
                    "orgao": "ANATEL",
                    "setor": "telecomunicacoes"
                }
            }
        except Exception as e:
            return {"error": str(e), "url": url}
    
    def _load_from_aneel(self, url: str) -> Dict[str, Any]:
        """Carrega documentos da ANEEL"""
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            return {
                "content": response.text,
                "source": "aneel.gov.br",
                "url": url,
                "type": "html",
                "metadata": {
                    "jurisdiction": "BR",
                    "lang": "pt",
                    "orgao": "ANEEL",
                    "setor": "energia"
                }
            }
        except Exception as e:
            return {"error": str(e), "url": url}
    
    def _load_from_ans(self, url: str) -> Dict[str, Any]:
        """Carrega documentos da ANS"""
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            return {
                "content": response.text,
                "source": "ans.gov.br",
                "url": url,
                "type": "html",
                "metadata": {
                    "jurisdiction": "BR",
                    "lang": "pt",
                    "orgao": "ANS",
                    "setor": "saude"
                }
            }
        except Exception as e:
            return {"error": str(e), "url": url}
    
    def _load_generic(self, url: str) -> Dict[str, Any]:
        """Carregamento genérico para outras fontes"""
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            return {
                "content": response.text,
                "source": urlparse(url).netloc,
                "url": url,
                "type": "html",
                "metadata": {
                    "jurisdiction": "BR",
                    "lang": "pt"
                }
            }
        except Exception as e:
            return {"error": str(e), "url": url}
    
    def load_from_file(self, file_path: str) -> Dict[str, Any]:
        """Carrega documento de arquivo local"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            return {
                "content": content,
                "source": "local_file",
                "url": file_path,
                "type": "text",
                "metadata": {
                    "jurisdiction": "BR",
                    "lang": "pt"
                }
            }
        except Exception as e:
            return {"error": str(e), "file_path": file_path}

