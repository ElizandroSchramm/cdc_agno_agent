from src.agents.orchestrator import OrchestratorAgent
from src.rag.retriever import Retriever
from src.rag.vectorstore import VectorStore
from src.rag.embedder import Embedder
from src.core.settings import settings
from src.core.telemetry import telemetry
import logging
import os

# Configura logging
logging.basicConfig(
    level=getattr(logging, settings.agno_log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def initialize_rag_system():
    """Inicializa sistema RAG"""
    try:
        logger.info("Inicializando sistema RAG...")
        
        # Cria embedder
        embedder = Embedder()
        
        # Cria vector store
        vector_store = VectorStore(settings.vector_db_path, embedder.get_embedding_dimension())
        
        # Cria retriever
        retriever = Retriever(vector_store, embedder)
        
        logger.info("Sistema RAG inicializado com sucesso")
        return retriever
        
    except Exception as e:
        logger.error(f"Erro ao inicializar sistema RAG: {str(e)}")
        return None

def main():
    """Função principal da aplicação"""
    print("🚀 Inicializando ReclamAI...")
    
    # Valida configurações
    try:
        settings.validate()
        logger.info("Configurações validadas com sucesso")
    except ValueError as e:
        print(f"❌ Erro de configuração: {str(e)}")
        print("Verifique o arquivo .env e configure pelo menos uma API key")
        return
    
    # Inicializa sistema RAG
    retriever = initialize_rag_system()
    
    # Cria orquestrador
    orchestrator = OrchestratorAgent(retriever)
    
    print("✅ ReclamAI pronto!")
    print("\n📋 Instruções:")
    print("- Descreva seu problema de forma clara")
    print("- Digite 'sair' para encerrar")
    print("- Digite 'status' para ver estatísticas")
    print("\n" + "="*50)
    
    # Loop principal
    while True:
        try:
            user_input = input("\n👤 Você: ").strip()
            
            if user_input.lower() in ['sair', 'exit', 'quit']:
                print("👋 Até logo!")
                break
            
            if user_input.lower() == 'status':
                show_status()
                continue
            
            if not user_input:
                print("❓ Por favor, descreva seu problema")
                continue
            
            # Processa entrada do usuário
            print("\n🔄 Processando seu caso...")
            result = orchestrator.handle(user_input)
            
            # Exibe resultado
            display_result(result)
            
        except KeyboardInterrupt:
            print("\n\n👋 Encerrando aplicação...")
            break
        except Exception as e:
            logger.error(f"Erro na aplicação principal: {str(e)}")
            print(f"❌ Erro interno: {str(e)}")
            print("Tente novamente ou entre em contato com o suporte")

def display_result(result: dict):
    """Exibe resultado do processamento"""
    status = result.get("status", "unknown")
    
    if status == "consent_required":
        print("\n" + "="*50)
        print("📋 CONSENTIMENTO NECESSÁRIO")
        print("="*50)
        print(result.get("consent_message", ""))
        return
    
    if status == "error":
        print("\n" + "="*50)
        print("❌ ERRO NO PROCESSAMENTO")
        print("="*50)
        print(f"Erro: {result.get('summary', 'Erro desconhecido')}")
        
        errors = result.get("errors", [])
        if errors:
            print("\nDetalhes dos erros:")
            for error in errors:
                print(f"- {error}")
        
        recommendations = result.get("recommendations", [])
        if recommendations:
            print("\nRecomendações:")
            for rec in recommendations:
                print(f"- {rec}")
        return
    
    if status == "success":
        print("\n" + "="*50)
        print("✅ CASO PROCESSADO COM SUCESSO")
        print("="*50)
        
        # Resumo geral
        print(result.get("summary", ""))
        
        # Classificação
        summaries = result.get("summaries", {})
        if "classification" in summaries:
            print("\n📊 CLASSIFICAÇÃO:")
            print(summaries["classification"])
        
        # Direitos
        if "rights" in summaries:
            print("\n⚖️ DIREITOS IDENTIFICADOS:")
            print(summaries["rights"])
        
        # Mensagens
        if "messages" in summaries:
            print("\n📝 MENSAGENS GERADAS:")
            print(summaries["messages"])
        
        # Próximos passos
        next_steps = result.get("next_steps", [])
        if next_steps:
            print("\n🎯 PRÓXIMOS PASSOS:")
            for i, step in enumerate(next_steps, 1):
                print(f"{i}. {step}")
        
        # Recomendações
        recommendations = result.get("recommendations", [])
        if recommendations:
            print("\n💡 RECOMENDAÇÕES:")
            for rec in recommendations:
                print(f"- {rec}")
        
        # Informações do caso
        case_id = result.get("case_id")
        if case_id:
            print(f"\n🆔 ID do Caso: {case_id}")
            print("Guarde este ID para acompanhamento futuro")
    
    else:
        print(f"\n❓ Status desconhecido: {status}")

def show_status():
    """Exibe status do sistema"""
    print("\n" + "="*50)
    print("📊 STATUS DO SISTEMA")
    print("="*50)
    
    # Configurações
    print(f"Modelo LLM: {settings.llm_model}")
    print(f"Modelo Embeddings: {settings.embed_model}")
    print(f"Nível de Log: {settings.agno_log_level}")
    
    # Banco de dados
    if os.path.exists(settings.case_db_path):
        print(f"Banco de Casos: ✅ {settings.case_db_path}")
    else:
        print(f"Banco de Casos: ❌ {settings.case_db_path}")
    
    if os.path.exists(settings.vector_db_path):
        print(f"Base RAG: ✅ {settings.vector_db_path}")
    else:
        print(f"Base RAG: ❌ {settings.vector_db_path}")
    
    # API Keys
    if settings.openai_key:
        print("OpenAI API: ✅ Configurada")
    else:
        print("OpenAI API: ❌ Não configurada")
    
    if settings.google_api_key:
        print("Google API: ✅ Configurada")
    else:
        print("Google API: ❌ Não configurada")

if __name__ == "__main__":
    main()

