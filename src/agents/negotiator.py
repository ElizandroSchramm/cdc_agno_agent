from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.models.google import Gemini
from typing import Dict, Any, List
import json
import logging
from src.core.settings import settings
from src.core.telemetry import telemetry
from src.core.utils import calculate_deadline, format_currency, sanitize_text
from src.templates.msg_negociacao import render_sac_template
from src.templates.not_extrajudicial import render_notification_template
from src.templates.sac_followup import render_followup_template

logger = logging.getLogger(__name__)

class NegotiatorAgent:
    """Agente de geração de mensagens e peças de negociação"""
    
    def __init__(self):
        # Configura modelo
        if settings.openai_key:
            self.model = OpenAIChat(id=settings.llm_model, api_key=settings.openai_key)
        elif settings.google_api_key:
            self.model = Gemini(id=settings.llm_model, api_key=settings.google_api_key)
        else:
            raise ValueError("Nenhuma API key configurada")
        
        # Prompt do sistema
        self.system_prompt = """
Você é o Negotiator Agent do ReclamAI. Gere mensagens personalizadas e firmes, com tom cordial, citando trechos da base como "referência pública" (sem transcrever artigos inteiros). 

Produza variantes:
- "SAC inicial" (até 800 caracteres)
- "Ouvidoria/Consumidor.gov.br" (até 1200 caracteres)  
- "Notificação extrajudicial" (markdown, com campos variáveis)

Inclua placeholders: {NOME}, {CPF}, {N_CONTRATO}, {VALOR}, {DATAS}, {PROTOCOLOS}, {PRAZO} (padrão 10 dias corridos).

Formato de resposta esperado:
{
    "sac_inicial": {
        "assunto": "string",
        "mensagem": "string",
        "canal": "email|telefone|whatsapp",
        "tom": "cordial|firme|urgente"
    },
    "ouvidoria": {
        "assunto": "string", 
        "mensagem": "string",
        "categoria": "string",
        "urgencia": "baixa|media|alta"
    },
    "notificacao_extrajudicial": {
        "titulo": "string",
        "conteudo": "string",
        "prazo": "string",
        "fundamentos": ["string"]
    },
    "templates_personalizados": {
        "whatsapp": "string",
        "email_formal": "string",
        "sms": "string"
    },
    "estrategia_comunicacao": {
        "sequencia": ["string"],
        "timing": "string",
        "escalacao": "string"
    }
}
"""
        
        # Cria agente
        self.agent = Agent(
            model=self.model,
            system_message=self.system_prompt,
            markdown=True
        )
    
    def generate_messages(self, case_data: Dict[str, Any], 
                         classification: Dict[str, Any],
                         rights_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Gera mensagens personalizadas para o caso"""
        try:
            start_time = telemetry.log_agent_start("negotiator_agent")
            
            # Prepara contexto para geração
            context = self._prepare_negotiation_context(
                case_data, classification, rights_analysis
            )
            
            # Processa com agente
            response = self.agent.run(
                f"Gere mensagens personalizadas para este caso:\n\n{context}"
            )
            
            # Tenta parsear JSON da resposta
            messages = self._parse_response(response)
            
            # Aplica templates se disponíveis
            messages = self._apply_templates(messages, case_data, classification)
            
            # Adiciona metadados
            messages["case_id"] = case_data.get("case_id")
            messages["generated_at"] = telemetry.log_agent_start("negotiator_agent")
            
            telemetry.log_agent_end(
                "negotiator_agent", 
                start_time,
                metadata={
                    "case_type": classification.get("case_type"),
                    "messages_generated": len(messages.get("templates_personalizados", {}))
                }
            )
            
            return messages
            
        except Exception as e:
            logger.error(f"Erro no Negotiator Agent: {str(e)}")
            telemetry.log_agent_end(
                "negotiator_agent", 
                start_time,
                success=False,
                error_message=str(e)
            )
            return self._fallback_messages(case_data, classification)
    
    def _prepare_negotiation_context(self, case_data: Dict[str, Any], 
                                    classification: Dict[str, Any],
                                    rights_analysis: Dict[str, Any]) -> str:
        """Prepara contexto para geração de mensagens"""
        context_parts = []
        
        # Informações do caso
        context_parts.append("**INFORMAÇÕES DO CASO:**")
        context_parts.append(f"- Empresa: {classification.get('entities', {}).get('empresa', 'Não identificada')}")
        context_parts.append(f"- Tipo: {classification.get('case_type', 'outros')}")
        context_parts.append(f"- Valor: {classification.get('entities', {}).get('valor', 'Não informado')}")
        context_parts.append(f"- Urgência: {classification.get('urgency', 'média')}")
        
        # Resumo do caso
        resumo = case_data.get("resumo_caso", "")
        if resumo:
            context_parts.append(f"- Resumo: {resumo}")
        
        # Direitos aplicáveis
        direitos = rights_analysis.get("direitos_aplicaveis", [])
        if direitos:
            context_parts.append("\n**DIREITOS APLICÁVEIS:**")
            for direito in direitos[:3]:  # Limita a 3 direitos principais
                context_parts.append(f"- {direito.get('direito', '')} ({direito.get('fonte', '')})")
        
        # Plano de ação
        plano = rights_analysis.get("plano_acao", {})
        if plano:
            context_parts.append("\n**ESTRATÉGIA SUGERIDA:**")
            for nivel, info in plano.items():
                if isinstance(info, dict) and info.get("nome"):
                    context_parts.append(f"- {info['nome']}: {info.get('descricao', '')}")
        
        # Preferências do usuário
        preferencia = case_data.get("preferencia_negociacao", "email")
        context_parts.append(f"\n**CANAL PREFERIDO:** {preferencia}")
        
        return "\n".join(context_parts)
    
    def _parse_response(self, response: str) -> Dict[str, Any]:
        """Parseia resposta do agente"""
        try:
            # Tenta extrair JSON da resposta
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            else:
                return self._create_fallback_messages()
        except json.JSONDecodeError:
            return self._create_fallback_messages()
    
    def _apply_templates(self, messages: Dict[str, Any], 
                        case_data: Dict[str, Any],
                        classification: Dict[str, Any]) -> Dict[str, Any]:
        """Aplica templates personalizados"""
        try:
            # Dados para substituição
            template_data = self._prepare_template_data(case_data, classification)
            
            # Aplica template SAC se não existir
            if "sac_inicial" not in messages or not messages["sac_inicial"].get("mensagem"):
                messages["sac_inicial"] = {
                    "assunto": "Solicitação de revisão - Caso {case_id}".format(**template_data),
                    "mensagem": render_sac_template(template_data),
                    "canal": "email",
                    "tom": "cordial"
                }
            
            # Aplica template notificação extrajudicial se não existir
            if "notificacao_extrajudicial" not in messages or not messages["notificacao_extrajudicial"].get("conteudo"):
                messages["notificacao_extrajudicial"] = {
                    "titulo": "Notificação Extrajudicial",
                    "conteudo": render_notification_template(template_data),
                    "prazo": template_data["PRAZO"],
                    "fundamentos": ["CDC - Código de Defesa do Consumidor"]
                }
            
            # Aplica template follow-up se não existir
            if "templates_personalizados" not in messages:
                messages["templates_personalizados"] = {}
            
            if "whatsapp" not in messages["templates_personalizados"]:
                messages["templates_personalizados"]["whatsapp"] = render_followup_template(template_data)
            
            return messages
            
        except Exception as e:
            logger.error(f"Erro ao aplicar templates: {str(e)}")
            return messages
    
    def _prepare_template_data(self, case_data: Dict[str, Any], 
                              classification: Dict[str, Any]) -> Dict[str, str]:
        """Prepara dados para templates"""
        entities = classification.get("entities", {})
        
        return {
            "NOME": "Consumidor",  # Placeholder - seria coletado no intake
            "CPF": "***.***.***-**",  # Placeholder - seria coletado no intake
            "N_CONTRATO": entities.get("contrato_id", "Não informado"),
            "VALOR": format_currency(entities.get("valor", "0")),
            "DATAS": ", ".join(entities.get("datas", [])),
            "PROTOCOLOS": "Não informado",
            "PRAZO": calculate_deadline(settings.default_prazo_dias),
            "EMPRESA": entities.get("empresa", "Empresa"),
            "CASE_ID": case_data.get("case_id", "N/A"),
            "TIPO_CASO": classification.get("case_type", "outros")
        }
    
    def _create_fallback_messages(self) -> Dict[str, Any]:
        """Cria mensagens de fallback"""
        return {
            "sac_inicial": {
                "assunto": "Solicitação de revisão - Caso {CASE_ID}",
                "mensagem": "Prezados,\n\nVenho por meio desta solicitar revisão do caso mencionado, com base nos direitos do consumidor previstos no CDC.\n\nAguardo retorno em até {PRAZO}.\n\nAtenciosamente,\n{NOME}",
                "canal": "email",
                "tom": "cordial"
            },
            "ouvidoria": {
                "assunto": "Reclamação - Caso {CASE_ID}",
                "mensagem": "Registro reclamação sobre o caso mencionado, solicitando análise e solução conforme direitos do consumidor.",
                "categoria": "outros",
                "urgencia": "media"
            },
            "notificacao_extrajudicial": {
                "titulo": "Notificação Extrajudicial",
                "conteudo": "Notifico sobre o caso mencionado, solicitando solução amigável em até {PRAZO} dias.",
                "prazo": "{PRAZO}",
                "fundamentos": ["CDC - Código de Defesa do Consumidor"]
            },
            "templates_personalizados": {
                "whatsapp": "Olá! Preciso de ajuda com um caso de direitos do consumidor. Podem me ajudar?",
                "email_formal": "Prezados,\n\nSolicito análise do caso mencionado.\n\nAtenciosamente,\n{NOME}",
                "sms": "Caso {CASE_ID} - Solicito retorno urgente."
            },
            "estrategia_comunicacao": {
                "sequencia": ["SAC", "Ouvidoria", "Procon"],
                "timing": "5-10 dias entre tentativas",
                "escalacao": "Após 3 tentativas sem resposta"
            }
        }
    
    def _fallback_messages(self, case_data: Dict[str, Any], 
                          classification: Dict[str, Any]) -> Dict[str, Any]:
        """Mensagens de fallback quando há erro"""
        return self._create_fallback_messages()
    
    def get_message_summary(self, messages: Dict[str, Any]) -> str:
        """Gera resumo das mensagens criadas"""
        summary_parts = []
        
        # SAC inicial
        sac = messages.get("sac_inicial", {})
        if sac.get("mensagem"):
            summary_parts.append("**📧 Mensagem SAC:**")
            summary_parts.append(f"Assunto: {sac.get('assunto', 'N/A')}")
            summary_parts.append(f"Canal: {sac.get('canal', 'N/A')}")
            summary_parts.append(f"Tom: {sac.get('tom', 'N/A')}")
        
        # Ouvidoria
        ouvidoria = messages.get("ouvidoria", {})
        if ouvidoria.get("mensagem"):
            summary_parts.append("\n**📋 Reclamação Ouvidoria:**")
            summary_parts.append(f"Categoria: {ouvidoria.get('categoria', 'N/A')}")
            summary_parts.append(f"Urgência: {ouvidoria.get('urgencia', 'N/A')}")
        
        # Notificação extrajudicial
        notificacao = messages.get("notificacao_extrajudicial", {})
        if notificacao.get("conteudo"):
            summary_parts.append("\n**⚖️ Notificação Extrajudicial:**")
            summary_parts.append(f"Prazo: {notificacao.get('prazo', 'N/A')}")
        
        return "\n".join(summary_parts)

