from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.models.google import Gemini
from typing import Dict, Any, List
import json
import logging
from src.core.settings import settings
from src.core.telemetry import telemetry
from src.agents.intake import IntakeAgent
from src.agents.classifier import ClassifierAgent
from src.agents.rights import RightsAgent
from src.agents.negotiator import NegotiatorAgent
from src.rag.retriever import Retriever
from src.rag.vectorstore import VectorStore
from src.rag.embedder import Embedder

logger = logging.getLogger(__name__)

class OrchestratorAgent:
    """Agente orquestrador que coordena todo o fluxo"""
    
    def __init__(self, retriever: Retriever = None):
        # Configura modelo
        if settings.openai_key:
            self.model = OpenAIChat(id=settings.llm_model, api_key=settings.openai_key)
        elif settings.google_api_key:
            self.model = Gemini(id=settings.llm_model, api_key=settings.google_api_key)
        else:
            raise ValueError("Nenhuma API key configurada")
        
        # Inicializa agentes
        self.intake_agent = IntakeAgent()
        self.classifier_agent = ClassifierAgent()
        self.rights_agent = RightsAgent(retriever)
        self.negotiator_agent = NegotiatorAgent()
        
        # Prompt do sistema
        self.system_prompt = """
Você é o Orchestrator do ReclamAI. Decide o próximo passo com base nos estados: intake_ok, class_ok, rag_ok, rights_ok, msg_ok. 

Chame os agentes adequados, agregue respostas e mantenha logs. Em erro, retorne fallback claro ao usuário.

Estados possíveis:
- intake_ok: Dados coletados e consentimento dado
- class_ok: Caso classificado e entidades extraídas  
- rag_ok: Documentos relevantes recuperados
- rights_ok: Direitos identificados e estratégia definida
- msg_ok: Mensagens personalizadas geradas

Formato de resposta esperado:
{
    "status": "success|error|partial",
    "current_state": "string",
    "next_steps": ["string"],
    "summary": "string",
    "errors": ["string"],
    "recommendations": ["string"]
}
"""
        
        # Cria agente
        self.agent = Agent(
            model=self.model,
            system_message=self.system_prompt,
            markdown=True
        )
    
    def handle(self, user_input: str) -> Dict[str, Any]:
        """Processa entrada do usuário através de todo o pipeline"""
        try:
            start_time = telemetry.log_agent_start("orchestrator")
            
            # Estado inicial
            current_state = "intake"
            errors = []
            results = {}
            
            # 1) Intake - Coleta dados iniciais
            try:
                logger.info("Executando Intake Agent...")
                intake_result = self.intake_agent.process(user_input)
                
                if "error" in intake_result:
                    errors.append(f"Erro no Intake: {intake_result['error']}")
                    return self._create_error_response("Erro na coleta de dados", errors)
                
                # Verifica consentimento
                if not intake_result.get("consentimento", False):
                    return self._create_consent_response(intake_result)
                
                results["intake"] = intake_result
                current_state = "intake_ok"
                
            except Exception as e:
                error_msg = f"Erro no Intake Agent: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
                return self._create_error_response("Erro na coleta de dados", errors)
            
            # 2) Classifier - Classifica caso e extrai entidades
            try:
                logger.info("Executando Classifier Agent...")
                classification_result = self.classifier_agent.classify(intake_result)
                
                if "error" in classification_result:
                    errors.append(f"Erro no Classifier: {classification_result['error']}")
                    return self._create_error_response("Erro na classificação", errors)
                
                results["classification"] = classification_result
                current_state = "class_ok"
                
            except Exception as e:
                error_msg = f"Erro no Classifier Agent: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
                return self._create_error_response("Erro na classificação", errors)
            
            # 3) Rights - Analisa direitos aplicáveis
            try:
                logger.info("Executando Rights Agent...")
                rights_result = self.rights_agent.analyze_rights(
                    intake_result, classification_result
                )
                
                if "error" in rights_result:
                    errors.append(f"Erro no Rights: {rights_result['error']}")
                    return self._create_error_response("Erro na análise de direitos", errors)
                
                results["rights"] = rights_result
                current_state = "rights_ok"
                
            except Exception as e:
                error_msg = f"Erro no Rights Agent: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
                return self._create_error_response("Erro na análise de direitos", errors)
            
            # 4) Negotiator - Gera mensagens personalizadas
            try:
                logger.info("Executando Negotiator Agent...")
                messages_result = self.negotiator_agent.generate_messages(
                    intake_result, classification_result, rights_result
                )
                
                if "error" in messages_result:
                    errors.append(f"Erro no Negotiator: {messages_result['error']}")
                    return self._create_error_response("Erro na geração de mensagens", errors)
                
                results["messages"] = messages_result
                current_state = "msg_ok"
                
            except Exception as e:
                error_msg = f"Erro no Negotiator Agent: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
                return self._create_error_response("Erro na geração de mensagens", errors)
            
            # 5) Agrega resultados finais
            final_result = self._aggregate_results(results, current_state, errors)
            
            telemetry.log_agent_end(
                "orchestrator", 
                start_time,
                metadata={
                    "final_state": current_state,
                    "errors_count": len(errors),
                    "case_id": intake_result.get("case_id")
                }
            )
            
            return final_result
            
        except Exception as e:
            logger.error(f"Erro geral no Orchestrator: {str(e)}")
            telemetry.log_agent_end(
                "orchestrator", 
                start_time,
                success=False,
                error_message=str(e)
            )
            return self._create_error_response("Erro interno do sistema", [str(e)])
    
    def _create_consent_response(self, intake_result: Dict[str, Any]) -> Dict[str, Any]:
        """Cria resposta solicitando consentimento"""
        return {
            "status": "consent_required",
            "current_state": "intake_pending",
            "next_steps": ["Aguardando consentimento do usuário"],
            "summary": "Dados coletados, aguardando consentimento para prosseguir",
            "errors": [],
            "recommendations": [
                "Confirme o uso dos seus dados digitando 'aceito' ou 'concordo'",
                "Seus dados serão usados apenas para análise do caso e geração de orientações"
            ],
            "intake": intake_result,
            "consent_message": self.intake_agent.get_response_message(intake_result)
        }
    
    def _create_error_response(self, error_type: str, errors: List[str]) -> Dict[str, Any]:
        """Cria resposta de erro"""
        return {
            "status": "error",
            "current_state": "error",
            "next_steps": ["Corrigir erro e tentar novamente"],
            "summary": f"Erro: {error_type}",
            "errors": errors,
            "recommendations": [
                "Verifique se todas as informações foram fornecidas corretamente",
                "Tente reformular sua solicitação",
                "Em caso de persistência, entre em contato com o suporte"
            ]
        }
    
    def _aggregate_results(self, results: Dict[str, Any], 
                          current_state: str, errors: List[str]) -> Dict[str, Any]:
        """Agrega resultados de todos os agentes"""
        # Gera resumos
        summaries = {}
        
        if "classification" in results:
            summaries["classification"] = self.classifier_agent.get_classification_summary(
                results["classification"]
            )
        
        if "rights" in results:
            summaries["rights"] = self.rights_agent.get_rights_summary(
                results["rights"]
            )
        
        if "messages" in results:
            summaries["messages"] = self.negotiator_agent.get_message_summary(
                results["messages"]
            )
        
        # Determina próximos passos
        next_steps = self._determine_next_steps(current_state, results)
        
        # Gera recomendações
        recommendations = self._generate_recommendations(results)
        
        return {
            "status": "success",
            "current_state": current_state,
            "next_steps": next_steps,
            "summary": self._create_final_summary(results),
            "errors": errors,
            "recommendations": recommendations,
            "results": results,
            "summaries": summaries,
            "case_id": results.get("intake", {}).get("case_id")
        }
    
    def _determine_next_steps(self, current_state: str, results: Dict[str, Any]) -> List[str]:
        """Determina próximos passos baseado no estado atual"""
        steps = []
        
        if current_state == "msg_ok":
            steps.extend([
                "Revisar mensagens geradas",
                "Escolher canal de comunicação preferido",
                "Enviar primeira mensagem (SAC)",
                "Aguardar resposta da empresa (5-10 dias)",
                "Escalar para ouvidoria se necessário"
            ])
        elif current_state == "rights_ok":
            steps.extend([
                "Gerar mensagens personalizadas",
                "Preparar documentos necessários",
                "Iniciar processo de negociação"
            ])
        elif current_state == "class_ok":
            steps.extend([
                "Analisar direitos aplicáveis",
                "Definir estratégia de ação",
                "Preparar argumentos legais"
            ])
        
        return steps
    
    def _generate_recommendations(self, results: Dict[str, Any]) -> List[str]:
        """Gera recomendações baseadas nos resultados"""
        recommendations = []
        
        # Recomendações baseadas no tipo de caso
        classification = results.get("classification", {})
        case_type = classification.get("case_type", "outros")
        
        if case_type == "cobranca_indevida":
            recommendations.extend([
                "Documente todas as comunicações com a empresa",
                "Mantenha comprovantes de pagamento",
                "Considere bloquear cobrança no cartão se aplicável"
            ])
        elif case_type == "renegociacao_divida":
            recommendations.extend([
                "Negocie condições antes de aceitar qualquer proposta",
                "Peça por escrito todas as condições acordadas",
                "Considere consultar um advogado para valores altos"
            ])
        elif case_type == "servico_essencial":
            recommendations.extend([
                "Priorize contato imediato com a empresa",
                "Documente interrupção do serviço",
                "Considere contato com órgão regulador"
            ])
        
        # Recomendações gerais
        recommendations.extend([
            "Mantenha cópia de todos os documentos",
            "Registre datas e horários de comunicações",
            "Seja persistente mas sempre educado"
        ])
        
        return recommendations
    
    def _create_final_summary(self, results: Dict[str, Any]) -> str:
        """Cria resumo final do processamento"""
        case_id = results.get("intake", {}).get("case_id", "N/A")
        case_type = results.get("classification", {}).get("case_type", "outros")
        empresa = results.get("classification", {}).get("entities", {}).get("empresa", "Não identificada")
        
        return f"""
✅ **Caso processado com sucesso!**

**ID do Caso:** {case_id}
**Tipo:** {case_type.replace('_', ' ').title()}
**Empresa:** {empresa}

**Status:** Análise completa - Mensagens personalizadas geradas
**Próximo passo:** Revisar e enviar primeira mensagem
"""
    
    def get_case_status(self, case_id: str) -> Dict[str, Any]:
        """Retorna status de um caso específico"""
        # Implementação futura para consultar banco de dados
        return {
            "case_id": case_id,
            "status": "unknown",
            "message": "Funcionalidade em desenvolvimento"
        }
    
    def update_case_status(self, case_id: str, status: str, notes: str = "") -> bool:
        """Atualiza status de um caso"""
        # Implementação futura para atualizar banco de dados
        logger.info(f"Atualizando caso {case_id} para status {status}")
        return True

