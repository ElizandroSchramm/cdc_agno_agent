# Script de teste para o sistema ReclamAI

import os
import sys
import json
import time
from pathlib import Path

# Adiciona src ao path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.agents.orchestrator import OrchestratorAgent
from src.rag.retriever import Retriever
from src.rag.vectorstore import VectorStore
from src.rag.embedder import Embedder
from src.core.settings import settings
from src.core.telemetry import telemetry
from data.sample_cases import SAMPLE_CASES, CLASSIFICATION_TEST_CASES, RAG_TEST_CASES
import logging

logger = logging.getLogger(__name__)

class ReclamAITester:
    """Classe para testar o sistema ReclamAI"""
    
    def __init__(self):
        self.orchestrator = None
        self.retriever = None
        self.test_results = []
        
    def setup(self):
        """Configura sistema para testes"""
        try:
            logger.info("Configurando sistema para testes...")
            
            # Inicializa RAG se disponível
            try:
                embedder = Embedder()
                vector_store = VectorStore(settings.vector_db_path, embedder.get_embedding_dimension())
                self.retriever = Retriever(vector_store, embedder)
                logger.info("Sistema RAG inicializado")
            except Exception as e:
                logger.warning(f"Sistema RAG não disponível: {str(e)}")
                self.retriever = None
            
            # Inicializa orquestrador
            self.orchestrator = OrchestratorAgent(self.retriever)
            logger.info("Sistema configurado para testes")
            
        except Exception as e:
            logger.error(f"Erro na configuração: {str(e)}")
            raise
    
    def test_classification(self):
        """Testa classificação de casos"""
        logger.info("Iniciando testes de classificação...")
        
        results = []
        for test_case in CLASSIFICATION_TEST_CASES:
            try:
                start_time = time.time()
                
                # Simula entrada do usuário
                mock_intake = {
                    "case_id": f"TEST_{int(time.time())}",
                    "user_input": test_case["input"],
                    "consentimento": True,
                    "resumo_caso": test_case["input"]
                }
                
                # Testa classificação
                from src.agents.classifier import ClassifierAgent
                classifier = ClassifierAgent()
                classification = classifier.classify(mock_intake)
                
                duration = time.time() - start_time
                
                # Avalia resultado
                predicted_type = classification.get("case_type", "unknown")
                expected_type = test_case["expected_type"]
                confidence = classification.get("confidence", 0.0)
                
                is_correct = predicted_type == expected_type
                meets_confidence = confidence >= test_case["confidence_threshold"]
                
                result = {
                    "test_case": test_case["input"],
                    "expected_type": expected_type,
                    "predicted_type": predicted_type,
                    "confidence": confidence,
                    "is_correct": is_correct,
                    "meets_confidence": meets_confidence,
                    "duration": duration,
                    "success": is_correct and meets_confidence
                }
                
                results.append(result)
                logger.info(f"Teste: {test_case['input'][:50]}... -> {predicted_type} ({confidence:.2f})")
                
            except Exception as e:
                logger.error(f"Erro no teste de classificação: {str(e)}")
                results.append({
                    "test_case": test_case["input"],
                    "error": str(e),
                    "success": False
                })
        
        return results
    
    def test_rag_system(self):
        """Testa sistema RAG"""
        if not self.retriever:
            logger.warning("Sistema RAG não disponível, pulando testes")
            return []
        
        logger.info("Iniciando testes de RAG...")
        
        results = []
        for test_case in RAG_TEST_CASES:
            try:
                start_time = time.time()
                
                # Executa busca
                search_results = self.retriever.retrieve(
                    test_case["query"],
                    k=test_case["min_results"]
                )
                
                duration = time.time() - start_time
                
                # Avalia resultado
                results_count = len(search_results)
                meets_min_results = results_count >= test_case["min_results"]
                
                # Verifica fontes esperadas
                sources = [r.metadata.get("source", "") for r in search_results]
                expected_sources = test_case["expected_sources"]
                has_expected_sources = any(
                    expected_source in source for source in sources 
                    for expected_source in expected_sources
                )
                
                result = {
                    "query": test_case["query"],
                    "results_count": results_count,
                    "min_required": test_case["min_results"],
                    "sources": sources,
                    "expected_sources": expected_sources,
                    "meets_min_results": meets_min_results,
                    "has_expected_sources": has_expected_sources,
                    "duration": duration,
                    "success": meets_min_results and has_expected_sources
                }
                
                results.append(result)
                logger.info(f"Query: {test_case['query']} -> {results_count} resultados")
                
            except Exception as e:
                logger.error(f"Erro no teste de RAG: {str(e)}")
                results.append({
                    "query": test_case["query"],
                    "error": str(e),
                    "success": False
                })
        
        return results
    
    def test_full_pipeline(self, max_cases=3):
        """Testa pipeline completo"""
        logger.info(f"Iniciando testes de pipeline completo (máximo {max_cases} casos)...")
        
        results = []
        test_cases = SAMPLE_CASES[:max_cases]
        
        for test_case in test_cases:
            try:
                start_time = time.time()
                
                # Executa pipeline completo
                result = self.orchestrator.handle(test_case["user_input"])
                
                duration = time.time() - start_time
                
                # Avalia resultado
                status = result.get("status", "unknown")
                is_success = status == "success"
                
                # Verifica se obteve resultados esperados
                has_classification = "classification" in result.get("results", {})
                has_rights = "rights" in result.get("results", {})
                has_messages = "messages" in result.get("results", {})
                
                result_summary = {
                    "case_id": test_case["id"],
                    "title": test_case["title"],
                    "status": status,
                    "duration": duration,
                    "has_classification": has_classification,
                    "has_rights": has_rights,
                    "has_messages": has_messages,
                    "success": is_success and has_classification and has_rights and has_messages,
                    "case_type": result.get("results", {}).get("classification", {}).get("case_type", "unknown")
                }
                
                results.append(result_summary)
                logger.info(f"Caso {test_case['id']}: {status} em {duration:.2f}s")
                
            except Exception as e:
                logger.error(f"Erro no teste de pipeline: {str(e)}")
                results.append({
                    "case_id": test_case["id"],
                    "title": test_case["title"],
                    "error": str(e),
                    "success": False
                })
        
        return results
    
    def run_all_tests(self):
        """Executa todos os testes"""
        logger.info("Iniciando bateria completa de testes...")
        
        all_results = {}
        
        # Teste de classificação
        try:
            classification_results = self.test_classification()
            all_results["classification"] = classification_results
            
            # Calcula métricas
            total_tests = len(classification_results)
            successful_tests = sum(1 for r in classification_results if r.get("success", False))
            accuracy = successful_tests / total_tests if total_tests > 0 else 0
            
            logger.info(f"Testes de classificação: {successful_tests}/{total_tests} ({accuracy:.2%})")
            
        except Exception as e:
            logger.error(f"Erro nos testes de classificação: {str(e)}")
            all_results["classification"] = {"error": str(e)}
        
        # Teste de RAG
        try:
            rag_results = self.test_rag_system()
            all_results["rag"] = rag_results
            
            if rag_results:
                total_tests = len(rag_results)
                successful_tests = sum(1 for r in rag_results if r.get("success", False))
                success_rate = successful_tests / total_tests if total_tests > 0 else 0
                
                logger.info(f"Testes de RAG: {successful_tests}/{total_tests} ({success_rate:.2%})")
            
        except Exception as e:
            logger.error(f"Erro nos testes de RAG: {str(e)}")
            all_results["rag"] = {"error": str(e)}
        
        # Teste de pipeline completo
        try:
            pipeline_results = self.test_full_pipeline()
            all_results["pipeline"] = pipeline_results
            
            total_tests = len(pipeline_results)
            successful_tests = sum(1 for r in pipeline_results if r.get("success", False))
            success_rate = successful_tests / total_tests if total_tests > 0 else 0
            
            logger.info(f"Testes de pipeline: {successful_tests}/{total_tests} ({success_rate:.2%})")
            
        except Exception as e:
            logger.error(f"Erro nos testes de pipeline: {str(e)}")
            all_results["pipeline"] = {"error": str(e)}
        
        return all_results
    
    def save_results(self, results, filename="test_results.json"):
        """Salva resultados dos testes"""
        try:
            results_path = Path(filename)
            results_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(results_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Resultados salvos em {results_path}")
            
        except Exception as e:
            logger.error(f"Erro ao salvar resultados: {str(e)}")

def main():
    """Função principal do script de teste"""
    print("🧪 Iniciando testes do ReclamAI...")
    
    # Configura logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        # Cria testador
        tester = ReclamAITester()
        
        # Configura sistema
        tester.setup()
        
        # Executa testes
        results = tester.run_all_tests()
        
        # Salva resultados
        tester.save_results(results)
        
        # Exibe resumo
        print("\n" + "="*50)
        print("📊 RESUMO DOS TESTES")
        print("="*50)
        
        for test_type, test_results in results.items():
            if isinstance(test_results, list):
                total = len(test_results)
                successful = sum(1 for r in test_results if r.get("success", False))
                success_rate = successful / total if total > 0 else 0
                print(f"{test_type.title()}: {successful}/{total} ({success_rate:.1%})")
            else:
                print(f"{test_type.title()}: Erro - {test_results.get('error', 'Desconhecido')}")
        
        print("\n✅ Testes concluídos!")
        print("📁 Resultados detalhados salvos em test_results.json")
        
    except Exception as e:
        logger.error(f"Erro geral nos testes: {str(e)}")
        print(f"❌ Erro: {str(e)}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())

