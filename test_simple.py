#!/usr/bin/env python3
"""
Script de teste simples do ReclamAI
Testa o sistema sem interação do usuário
"""

import os
import sys
from pathlib import Path

# Adiciona src ao path
sys.path.append(str(Path(__file__).parent / "src"))

from src.agents.orchestrator import OrchestratorAgent
from src.rag.retriever import Retriever
from src.rag.vectorstore import VectorStore
from src.rag.embedder import Embedder
from src.core.settings import settings
from src.core.telemetry import telemetry
import logging

# Configura logging
logging.basicConfig(
    level=getattr(logging, settings.agno_log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def test_system():
    """Testa o sistema com um caso de exemplo"""
    print("🧪 Testando ReclamAI...")
    
    try:
        # Valida configurações
        settings.validate()
        print("✅ Configurações validadas")
        
        # Inicializa sistema RAG
        print("🔄 Inicializando sistema RAG...")
        embedder = Embedder()
        vector_store = VectorStore(settings.vector_db_path, embedder.get_embedding_dimension())
        retriever = Retriever(vector_store, embedder)
        print("✅ Sistema RAG inicializado")
        
        # Cria orquestrador
        print("🔄 Inicializando orquestrador...")
        orchestrator = OrchestratorAgent(retriever)
        print("✅ Orquestrador inicializado")
        
        # Testa com caso de exemplo
        print("\n📋 Testando com caso de exemplo...")
        test_case = "Estou sendo cobrado indevidamente pela empresa XYZ Telecom no valor de R$ 150,00. Não tenho contrato com eles e nunca solicitei serviços."
        
        print(f"Caso: {test_case}")
        print("\n🔄 Processando...")
        
        # Processa caso
        result = orchestrator.handle(test_case)
        
        # Exibe resultado
        print("\n" + "="*50)
        print("📊 RESULTADO DO TESTE")
        print("="*50)
        
        status = result.get("status", "unknown")
        print(f"Status: {status}")
        
        if status == "success":
            print("✅ Caso processado com sucesso!")
            
            # Mostra resumo
            summary = result.get("summary", "")
            if summary:
                print(f"\nResumo: {summary}")
            
            # Mostra próximos passos
            next_steps = result.get("next_steps", [])
            if next_steps:
                print("\n🎯 Próximos passos:")
                for i, step in enumerate(next_steps[:3], 1):  # Limita a 3 passos
                    print(f"{i}. {step}")
            
            # Mostra recomendações
            recommendations = result.get("recommendations", [])
            if recommendations:
                print("\n💡 Recomendações:")
                for rec in recommendations[:3]:  # Limita a 3 recomendações
                    print(f"- {rec}")
            
            case_id = result.get("case_id")
            if case_id:
                print(f"\n🆔 ID do Caso: {case_id}")
        
        elif status == "consent_required":
            print("📋 Consentimento necessário")
            consent_msg = result.get("consent_message", "")
            if consent_msg:
                print(f"Mensagem: {consent_msg}")
        
        else:
            print(f"❌ Status: {status}")
            errors = result.get("errors", [])
            if errors:
                print("Erros:")
                for error in errors:
                    print(f"- {error}")
        
        print("\n✅ Teste concluído com sucesso!")
        return True
        
    except Exception as e:
        logger.error(f"Erro no teste: {str(e)}")
        print(f"❌ Erro no teste: {str(e)}")
        return False

def main():
    """Função principal"""
    print("🚀 Iniciando teste do ReclamAI...")
    
    success = test_system()
    
    if success:
        print("\n🎉 Sistema funcionando corretamente!")
        print("\n📋 Para usar o sistema completo:")
        print("1. Execute: python app.py")
        print("2. Digite seu caso quando solicitado")
        print("3. Digite 'sair' para encerrar")
    else:
        print("\n❌ Sistema com problemas")
        print("Verifique as configurações e tente novamente")

if __name__ == "__main__":
    main()
