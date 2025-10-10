from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.models.google import Gemini
from typing import Dict, Any, List, Optional
import json
import logging
from src.core.settings import settings
from src.core.telemetry import telemetry
from src.agents.intake import IntakeAgent
from src.agents.classifier import ClassifierAgent
from src.agents.rights import RightsAgent
from src.agents.negotiator import NegotiatorAgent
from src.rag.retriever import Retriever
from src.api.conversational_models import ConversationStatus

logger = logging.getLogger(__name__)

class ConversationalOrchestrator:
    """Orquestrador conversacional que mantém contexto e estado"""
    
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
        
        # Estados possíveis da conversa
        self.conversation_states = {
            "collecting_info": "Coletando informações básicas",
            "classifying": "Classificando o caso",
            "analyzing_rights": "Analisando direitos aplicáveis", 
            "generating_messages": "Gerando mensagens personalizadas",
            "completed": "Caso concluído"
        }
        
        # Prompt do sistema conversacional
        self.system_prompt = """
Você é o Orchestrator conversacional do ReclamAI. Seu papel é conduzir uma conversa natural com o usuário para coletar todas as informações necessárias para resolver seu caso de defesa do consumidor.

IMPORTANTE: Você deve ser conversacional, amigável e fazer perguntas específicas uma de cada vez. Não processe tudo de uma vez.

Estados da conversa:
1. collecting_info - Coletando dados básicos (nome, empresa, problema, documentos)
2. classifying - Classificando tipo de caso e extraindo entidades
3. analyzing_rights - Analisando direitos aplicáveis
4. generating_messages - Gerando mensagens personalizadas
5. completed - Caso concluído

Sempre responda de forma natural e humana. Faça uma pergunta por vez e aguarde a resposta do usuário.

Formato de resposta:
{
    "message": "Sua resposta conversacional",
    "status": "collecting_info|classifying|analyzing_rights|generating_messages|completed",
    "needs_input": true|false,
    "next_steps": ["próximo passo"],
    "case_data": {dados coletados},
    "recommendations": ["recomendações"]
}
"""
        
        # Cria agente
        self.agent = Agent(
            model=self.model,
            system_message=self.system_prompt,
            markdown=True
        )
    
    def process_message(self, message: str, session_data: Dict[str, Any], conversation_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Processa mensagem do usuário de forma conversacional"""
        try:
            start_time = telemetry.log_agent_start("conversational_orchestrator")
            
            # Determina estado atual da conversa
            current_state = session_data.get("current_state", "collecting_info")
            case_data = session_data.get("case_data", {})
            
            logger.info(f"Processando mensagem no estado: {current_state}")
            
            # Processa baseado no estado atual
            if current_state == "collecting_info":
                result = self._handle_info_collection(message, case_data, conversation_history)
            elif current_state == "classifying":
                result = self._handle_classification(message, case_data, conversation_history)
            elif current_state == "analyzing_rights":
                result = self._handle_rights_analysis(message, case_data, conversation_history)
            elif current_state == "generating_messages":
                result = self._handle_message_generation(message, case_data, conversation_history)
            else:
                result = self._handle_completed_state(message, case_data, conversation_history)
            
            telemetry.log_agent_end(
                "conversational_orchestrator", 
                start_time,
                metadata={
                    "current_state": current_state,
                    "session_id": session_data.get("session_id")
                }
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Erro no processamento conversacional: {str(e)}")
            telemetry.log_agent_end(
                "conversational_orchestrator", 
                start_time,
                success=False,
                error_message=str(e)
            )
            return self._create_error_response(str(e))
    
    def _handle_info_collection(self, message: str, case_data: Dict[str, Any], history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Gerencia coleta de informações básicas"""
        try:
            # Usa o intake agent para processar a mensagem
            intake_result = self.intake_agent.process(message)
            
            if "error" in intake_result:
                return self._create_error_response(f"Erro na coleta: {intake_result['error']}")
            
            # Atualiza dados do caso
            case_data.update(intake_result)
            
            # Verifica se tem informações suficientes
            required_fields = ["nome", "empresa", "problema"]
            missing_fields = [field for field in required_fields if not case_data.get(field)]
            
            if missing_fields:
                # Ainda precisa de mais informações
                next_field = missing_fields[0]
                response_message = self._get_next_question(next_field, case_data)
                
                return {
                    "message": response_message,
                    "status": "collecting_info",
                    "needs_input": True,
                    "next_steps": [f"Informar {next_field}"],
                    "case_data": case_data,
                    "recommendations": self._get_collection_recommendations(next_field)
                }
            else:
                # Tem informações suficientes, pode prosseguir
                return {
                    "message": "Perfeito! Agora vou analisar seu caso e identificar os direitos aplicáveis. Um momento...",
                    "status": "classifying", 
                    "needs_input": False,
                    "next_steps": ["Analisando tipo de caso", "Identificando direitos"],
                    "case_data": case_data,
                    "recommendations": ["Aguarde a análise"]
                }
                
        except Exception as e:
            logger.error(f"Erro na coleta de informações: {str(e)}")
            return self._create_error_response(f"Erro ao processar informações: {str(e)}")
    
    def _handle_classification(self, message: str, case_data: Dict[str, Any], history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Gerencia classificação do caso"""
        try:
            # Executa classificação
            classification_result = self.classifier_agent.classify(case_data)
            
            if "error" in classification_result:
                return self._create_error_response(f"Erro na classificação: {classification_result['error']}")
            
            # Atualiza dados do caso
            case_data.update(classification_result)
            
            # Prossegue para análise de direitos
            return {
                "message": f"Identifiquei que seu caso é sobre {classification_result.get('case_type', 'problema de consumidor')}. Agora vou analisar seus direitos...",
                "status": "analyzing_rights",
                "needs_input": False,
                "next_steps": ["Analisando direitos aplicáveis", "Definindo estratégia"],
                "case_data": case_data,
                "recommendations": ["Aguarde a análise de direitos"]
            }
            
        except Exception as e:
            logger.error(f"Erro na classificação: {str(e)}")
            return self._create_error_response(f"Erro na classificação: {str(e)}")
    
    def _handle_rights_analysis(self, message: str, case_data: Dict[str, Any], history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Gerencia análise de direitos"""
        try:
            # Executa análise de direitos
            rights_result = self.rights_agent.analyze_rights(case_data, case_data)
            
            if "error" in rights_result:
                return self._create_error_response(f"Erro na análise de direitos: {rights_result['error']}")
            
            # Atualiza dados do caso
            case_data.update(rights_result)
            
            # Prossegue para geração de mensagens
            return {
                "message": "Excelente! Identifiquei seus direitos e a melhor estratégia. Agora vou gerar mensagens personalizadas para você...",
                "status": "generating_messages",
                "needs_input": False,
                "next_steps": ["Gerando mensagens personalizadas", "Preparando documentos"],
                "case_data": case_data,
                "recommendations": ["Aguarde a geração das mensagens"]
            }
            
        except Exception as e:
            logger.error(f"Erro na análise de direitos: {str(e)}")
            return self._create_error_response(f"Erro na análise de direitos: {str(e)}")
    
    def _handle_message_generation(self, message: str, case_data: Dict[str, Any], history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Gerencia geração de mensagens"""
        try:
            # Executa geração de mensagens
            messages_result = self.negotiator_agent.generate_messages(case_data, case_data, case_data)
            
            if "error" in messages_result:
                return self._create_error_response(f"Erro na geração de mensagens: {messages_result['error']}")
            
            # Atualiza dados do caso
            case_data.update(messages_result)
            
            # Caso concluído
            return {
                "message": "🎉 Pronto! Seu caso foi analisado completamente. Aqui estão suas mensagens personalizadas e próximos passos:",
                "status": "completed",
                "needs_input": False,
                "next_steps": [
                    "Revisar mensagens geradas",
                    "Escolher canal de comunicação",
                    "Enviar primeira mensagem (SAC)",
                    "Aguardar resposta da empresa"
                ],
                "case_data": case_data,
                "recommendations": [
                    "Mantenha cópias de todos os documentos",
                    "Registre datas de comunicações",
                    "Seja persistente mas educado"
                ]
            }
            
        except Exception as e:
            logger.error(f"Erro na geração de mensagens: {str(e)}")
            return self._create_error_response(f"Erro na geração de mensagens: {str(e)}")
    
    def _handle_completed_state(self, message: str, case_data: Dict[str, Any], history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Gerencia estado de caso concluído"""
        return {
            "message": "Seu caso já foi concluído! Você pode iniciar uma nova conversa para outro problema ou revisar as informações do caso atual.",
            "status": "completed",
            "needs_input": True,
            "next_steps": ["Iniciar novo caso", "Revisar caso atual"],
            "case_data": case_data,
            "recommendations": ["Digite 'novo caso' para começar outro problema"]
        }
    
    def _get_next_question(self, field: str, case_data: Dict[str, Any]) -> str:
        """Gera pergunta específica para o próximo campo"""
        questions = {
            "nome": "Qual é o seu nome completo?",
            "empresa": "Qual empresa está causando o problema?",
            "problema": "Pode me contar mais detalhes sobre o problema que você está enfrentando?",
            "cpf": "Qual é o seu CPF? (opcional, mas ajuda na identificação)",
            "valor": "Qual é o valor envolvido no problema? (se aplicável)",
            "documentos": "Você tem algum documento relacionado ao problema? (contratos, notas fiscais, etc.)"
        }
        
        return questions.get(field, f"Preciso saber sobre {field}")
    
    def _get_collection_recommendations(self, field: str) -> List[str]:
        """Gera recomendações baseadas no campo sendo coletado"""
        recommendations = {
            "nome": ["Use seu nome completo como consta nos documentos"],
            "empresa": ["Use o nome oficial da empresa", "Verifique se está correto"],
            "problema": ["Seja específico sobre o que aconteceu", "Inclua datas se possível"],
            "cpf": ["CPF é opcional mas ajuda na identificação"],
            "valor": ["Inclua moeda (R$) se aplicável"],
            "documentos": ["Tenha os documentos em mãos", "Fotos são aceitas"]
        }
        
        return recommendations.get(field, ["Seja o mais específico possível"])
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Cria resposta de erro"""
        return {
            "message": f"Desculpe, ocorreu um erro: {error_message}. Vamos tentar novamente?",
            "status": "collecting_info",
            "needs_input": True,
            "next_steps": ["Tentar novamente"],
            "case_data": {},
            "recommendations": ["Reformule sua resposta", "Tente ser mais específico"]
        }
    
    def get_conversation_summary(self, case_data: Dict[str, Any]) -> str:
        """Gera resumo da conversa"""
        nome = case_data.get("nome", "Usuário")
        empresa = case_data.get("empresa", "empresa")
        case_type = case_data.get("case_type", "problema de consumidor")
        
        return f"""
📋 **Resumo do Caso**

**Cliente:** {nome}
**Empresa:** {empresa}
**Tipo:** {case_type.replace('_', ' ').title()}
**Status:** Análise completa

✅ **Informações coletadas**
✅ **Caso classificado** 
✅ **Direitos analisados**
✅ **Mensagens geradas**

**Próximo passo:** Revisar e enviar mensagens
"""
    
    def should_continue_conversation(self, case_data: Dict[str, Any]) -> bool:
        """Determina se a conversa deve continuar"""
        required_fields = ["nome", "empresa", "problema"]
        return not all(case_data.get(field) for field in required_fields)
