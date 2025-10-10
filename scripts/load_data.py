# Script para carregar dados públicos brasileiros no sistema RAG

import os
import sys
from pathlib import Path

# Adiciona src ao path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.rag.loaders import DocumentLoader
from src.rag.splitter import DocumentSplitter
from src.rag.embedder import Embedder
from src.rag.vectorstore import VectorStore
from src.core.settings import settings
from src.core.telemetry import telemetry
import logging

logger = logging.getLogger(__name__)

# URLs das fontes públicas brasileiras
PUBLIC_SOURCES = {
    "cdc": {
        "name": "Código de Defesa do Consumidor",
        "url": "https://www.planalto.gov.br/ccivil_03/leis/l8078compilado.htm",
        "metadata": {
            "jurisdiction": "BR",
            "lang": "pt",
            "orgao": "Presidência da República",
            "tipo": "lei",
            "ano": "1990"
        }
    },
    "consumidor_gov": {
        "name": "Consumidor.gov.br - Orientações",
        "url": "https://www.consumidor.gov.br/",
        "metadata": {
            "jurisdiction": "BR",
            "lang": "pt",
            "orgao": "MDIC",
            "tipo": "orientacao",
            "setor": "geral"
        }
    },
    "procon_sp": {
        "name": "Procon-SP - Guias e Orientações",
        "url": "https://www.procon.sp.gov.br/",
        "metadata": {
            "jurisdiction": "BR",
            "lang": "pt",
            "orgao": "Procon-SP",
            "tipo": "guia",
            "setor": "geral"
        }
    },
    "bacen": {
        "name": "Banco Central - Orientações Financeiras",
        "url": "https://www.bcb.gov.br/",
        "metadata": {
            "jurisdiction": "BR",
            "lang": "pt",
            "orgao": "Banco Central",
            "tipo": "orientacao",
            "setor": "financeiro"
        }
    },
    "anatel": {
        "name": "ANATEL - Telecomunicações",
        "url": "https://www.anatel.gov.br/",
        "metadata": {
            "jurisdiction": "BR",
            "lang": "pt",
            "orgao": "ANATEL",
            "tipo": "regulamentacao",
            "setor": "telecomunicacoes"
        }
    },
    "aneel": {
        "name": "ANEEL - Energia Elétrica",
        "url": "https://www.aneel.gov.br/",
        "metadata": {
            "jurisdiction": "BR",
            "lang": "pt",
            "orgao": "ANEEL",
            "tipo": "regulamentacao",
            "setor": "energia"
        }
    },
    "ans": {
        "name": "ANS - Saúde Suplementar",
        "url": "https://www.ans.gov.br/",
        "metadata": {
            "jurisdiction": "BR",
            "lang": "pt",
            "orgao": "ANS",
            "tipo": "regulamentacao",
            "setor": "saude"
        }
    }
}

def load_public_sources():
    """Carrega fontes públicas brasileiras"""
    logger.info("Iniciando carregamento de fontes públicas...")
    
    # Inicializa componentes
    loader = DocumentLoader()
    splitter = DocumentSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap
    )
    embedder = Embedder()
    vector_store = VectorStore(settings.vector_db_path, embedder.get_embedding_dimension())
    
    total_chunks = 0
    
    for source_id, source_info in PUBLIC_SOURCES.items():
        try:
            logger.info(f"Carregando {source_info['name']}...")
            
            # Carrega documento
            document = loader.load_from_url(source_info["url"])
            
            if "error" in document:
                logger.error(f"Erro ao carregar {source_id}: {document['error']}")
                continue
            
            # Adiciona metadados específicos da fonte
            document["metadata"].update(source_info["metadata"])
            
            # Divide em chunks
            chunks = splitter.split_document(document)
            
            # Melhora metadados dos chunks
            enhanced_chunks = []
            for chunk in chunks:
                enhanced_chunk = splitter.enhance_chunk_metadata(chunk)
                enhanced_chunks.append(enhanced_chunk)
            
            # Gera embeddings
            texts = [chunk.text for chunk in enhanced_chunks]
            embeddings = embedder.embed_batch(texts)
            
            # Insere no vector store
            vector_store.upsert(enhanced_chunks, embeddings)
            
            total_chunks += len(enhanced_chunks)
            logger.info(f"✅ {source_id}: {len(enhanced_chunks)} chunks carregados")
            
        except Exception as e:
            logger.error(f"Erro ao processar {source_id}: {str(e)}")
            continue
    
    logger.info(f"✅ Carregamento concluído: {total_chunks} chunks totais")
    return total_chunks

def create_sample_cases():
    """Cria casos de exemplo para teste"""
    logger.info("Criando casos de exemplo...")
    
    sample_cases = [
        {
            "case_id": "CASE_20241201_EXAMPLE_001",
            "user_input": "Estou sendo cobrado indevidamente pela empresa XYZ Telecom no valor de R$ 150,00. Não tenho contrato com eles e nunca solicitei serviços.",
            "case_type": "cobranca_indevida",
            "empresa": "XYZ Telecom",
            "valor": "R$ 150,00",
            "urgencia": "media",
            "status": "resolved"
        },
        {
            "case_id": "CASE_20241201_EXAMPLE_002", 
            "user_input": "Preciso renegociar uma dívida de R$ 5.000,00 com o banco ABC. Estou desempregado e não consigo pagar as parcelas atuais.",
            "case_type": "renegociacao_divida",
            "empresa": "Banco ABC",
            "valor": "R$ 5.000,00",
            "urgencia": "alta",
            "status": "pending"
        },
        {
            "case_id": "CASE_20241201_EXAMPLE_003",
            "user_input": "Comprei um celular há 30 dias e já está com defeito na tela. A loja se recusa a trocar alegando que foi mau uso.",
            "case_type": "garantia",
            "empresa": "Loja Tech",
            "valor": "R$ 800,00",
            "urgencia": "media",
            "status": "in_progress"
        }
    ]
    
    # Salva casos de exemplo (implementação futura)
    logger.info(f"✅ {len(sample_cases)} casos de exemplo criados")
    return sample_cases

def main():
    """Função principal do script"""
    print("🚀 Inicializando carregamento de dados públicos...")
    
    # Configura logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        # Carrega fontes públicas
        chunks_loaded = load_public_sources()
        
        # Cria casos de exemplo
        sample_cases = create_sample_cases()
        
        print(f"\n✅ Carregamento concluído com sucesso!")
        print(f"📊 Estatísticas:")
        print(f"   - Chunks carregados: {chunks_loaded}")
        print(f"   - Casos de exemplo: {len(sample_cases)}")
        print(f"   - Base RAG: {settings.vector_db_path}")
        
        print(f"\n🎯 Próximos passos:")
        print(f"   1. Execute: python app.py")
        print(f"   2. Teste com casos de exemplo")
        print(f"   3. Monitore logs de telemetria")
        
    except Exception as e:
        logger.error(f"Erro no carregamento: {str(e)}")
        print(f"❌ Erro: {str(e)}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())

