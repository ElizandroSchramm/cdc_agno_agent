from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.models.google import Gemini
from typing import Dict, Any
import json
import logging
from src.core.settings import settings
from src.core.telemetry import telemetry
from src.core.utils import classify_case_type, extract_company_name, validate_json_response

logger = logging.getLogger(__name__)

class ClassifierAgent:
    """Agente de classificação de casos e extração de entidades"""
    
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
Você é o Classifier Agent do ReclamAI. Classifique o caso em uma das categorias: [cobranca_indevida, renegociacao_divida, atraso_entrega, garantia, cancelamento, servico_essencial, outros].
Extraia entidades: empresa, contrato_id (se houver), valor, datas relevantes, canal preferido. Gere um JSON válido.

Se houver baixa confiança, retorne {"needs_clarification": true, "questions": [...]}.

Formato de resposta esperado:
{
    "case_type": "string",
    "confidence": float,
    "entities": {
        "empresa": "string",
        "contrato_id": "string",
        "valor": "string",
        "datas": ["string"],
        "canal_preferido": "string",
        "setor": "string"
    },
    "needs_clarification": boolean,
    "questions": ["string"],
    "urgency": "baixa|media|alta",
    "complexity": "simples|media|alta"
}
"""
        
        # Cria agente
        self.agent = Agent(
            model=self.model,
            system_message=self.system_prompt,
            markdown=True
        )
    
    def classify(self, case_data: Dict[str, Any]) -> Dict[str, Any]:
        """Classifica caso e extrai entidades"""
        try:
            start_time = telemetry.log_agent_start("classifier_agent")
            
            # Prepara dados para classificação
            user_input = case_data.get("user_input", "")
            resumo = case_data.get("resumo_caso", "")
            
            # Combina informações para classificação
            input_text = f"Relato: {user_input}\nResumo: {resumo}"
            
            # Processa com agente
            response = self.agent.run(
                f"Classifique este caso e extraia entidades:\n\n{input_text}"
            )
            
            # Tenta parsear JSON da resposta
            classification = validate_json_response(response)
            
            # Se não conseguir parsear, usa classificação básica
            if "error" in classification:
                classification = self._fallback_classification(case_data)
            
            # Valida campos obrigatórios
            classification = self._validate_classification(classification)
            
            # Adiciona metadados
            classification["case_id"] = case_data.get("case_id")
            classification["processed_at"] = telemetry.log_agent_start("classifier_agent")
            
            telemetry.log_agent_end(
                "classifier_agent", 
                start_time,
                metadata={
                    "case_type": classification.get("case_type"),
                    "confidence": classification.get("confidence"),
                    "needs_clarification": classification.get("needs_clarification", False)
                }
            )
            
            return classification
            
        except Exception as e:
            logger.error(f"Erro no Classifier Agent: {str(e)}")
            telemetry.log_agent_end(
                "classifier_agent", 
                start_time,
                success=False,
                error_message=str(e)
            )
            return self._fallback_classification(case_data)
    
    def _fallback_classification(self, case_data: Dict[str, Any]) -> Dict[str, Any]:
        """Classificação de fallback usando regex"""
        user_input = case_data.get("user_input", "")
        
        # Classifica tipo de caso
        case_type = classify_case_type(user_input)
        
        # Extrai empresa
        empresa = extract_company_name(user_input)
        
        # Extrai entidades básicas
        entities = case_data.get("entities", {})
        
        return {
            "case_type": case_type,
            "confidence": 0.6,  # Confiança baixa para fallback
            "entities": {
                "empresa": empresa or "Não identificada",
                "contrato_id": entities.get("contratos", [""])[0] if entities.get("contratos") else "",
                "valor": entities.get("valores", [""])[0] if entities.get("valores") else "",
                "datas": entities.get("datas", []),
                "canal_preferido": "email",
                "setor": self._infer_sector(case_type, empresa)
            },
            "needs_clarification": True,
            "questions": [
                "Qual empresa está envolvida?",
                "Qual o valor em questão?",
                "Quando ocorreu o problema?"
            ],
            "urgency": "media",
            "complexity": "simples"
        }
    
    def _validate_classification(self, classification: Dict[str, Any]) -> Dict[str, Any]:
        """Valida e completa classificação"""
        # Campos obrigatórios
        required_fields = {
            "case_type": "outros",
            "confidence": 0.5,
            "entities": {},
            "needs_clarification": False,
            "questions": [],
            "urgency": "media",
            "complexity": "simples"
        }
        
        # Completa campos faltantes
        for field, default_value in required_fields.items():
            if field not in classification:
                classification[field] = default_value
        
        # Valida entidades
        if not isinstance(classification["entities"], dict):
            classification["entities"] = {}
        
        # Campos obrigatórios das entidades
        entity_fields = {
            "empresa": "Não identificada",
            "contrato_id": "",
            "valor": "",
            "datas": [],
            "canal_preferido": "email",
            "setor": "geral"
        }
        
        for field, default_value in entity_fields.items():
            if field not in classification["entities"]:
                classification["entities"][field] = default_value
        
        return classification
    
    def _infer_sector(self, case_type: str, empresa: str) -> str:
        """Infere setor baseado no tipo de caso e empresa"""
        if not empresa:
            return "geral"
        
        empresa_lower = empresa.lower()
        
        # Setores por palavras-chave
        sectors = {
            "bancario": ["banco", "financeira", "credito", "cartão"],
            "telecomunicacoes": ["telefone", "internet", "celular", "operadora"],
            "energia": ["energia", "elétrica", "luz", "distribuidora"],
            "agua": ["água", "saneamento", "concessionária"],
            "gas": ["gás", "gás natural"],
            "saude": ["plano", "saúde", "médico", "hospital"],
            "transporte": ["ônibus", "metrô", "trem", "transporte"],
            "varejo": ["loja", "supermercado", "varejo", "comércio"]
        }
        
        for sector, keywords in sectors.items():
            if any(keyword in empresa_lower for keyword in keywords):
                return sector
        
        return "geral"
    
    def get_classification_summary(self, classification: Dict[str, Any]) -> str:
        """Gera resumo da classificação"""
        case_type = classification.get("case_type", "outros")
        confidence = classification.get("confidence", 0.0)
        empresa = classification.get("entities", {}).get("empresa", "Não identificada")
        
        case_type_names = {
            "cobranca_indevida": "Cobrança Indevida",
            "renegociacao_divida": "Renegociação de Dívida",
            "atraso_entrega": "Atraso na Entrega",
            "garantia": "Garantia de Produto",
            "cancelamento": "Cancelamento de Contrato",
            "servico_essencial": "Serviço Essencial",
            "outros": "Outros"
        }
        
        type_name = case_type_names.get(case_type, case_type)
        
        return f"""
**Classificação do Caso:**
- **Tipo:** {type_name}
- **Confiança:** {confidence:.1%}
- **Empresa:** {empresa}
- **Urgência:** {classification.get('urgency', 'média').title()}
"""

