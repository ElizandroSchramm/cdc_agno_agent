from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.models.google import Gemini
from typing import Dict, Any, List
import json
import logging
from src.core.settings import settings
from src.core.telemetry import telemetry
from src.rag.retriever import Retriever
from src.rag.vectorstore import VectorStore
from src.rag.embedder import Embedder

logger = logging.getLogger(__name__)

class RightsAgent:
    """Agente de detecção de direitos e estratégias"""
    
    def __init__(self, retriever: Retriever = None):
        # Configura modelo
        if settings.openai_key:
            self.model = OpenAIChat(id=settings.llm_model, api_key=settings.openai_key)
        elif settings.google_api_key:
            self.model = Gemini(id=settings.llm_model, api_key=settings.google_api_key)
        else:
            raise ValueError("Nenhuma API key configurada")
        
        # Configura retriever
        self.retriever = retriever
        
        # Prompt do sistema
        self.system_prompt = """
Você é o Rights Agent do ReclamAI. Com base nos trechos RAG (citados), identifique direitos aplicáveis e uma estratégia de ação em 3 níveis: (1) negociação direta/SAC, (2) ouvidoria/consumidor.gov.br, (3) Procon/JEC.

Saída:
- Resumo do caso (3 linhas)
- Direitos potencialmente aplicáveis (bullet, referenciando fonte RAG)
- Plano de ação sugerido (passo a passo curto)
- Riscos/limites (inclua que não é aconselhamento jurídico)

Formato de resposta esperado:
{
    "resumo_caso": "string",
    "direitos_aplicaveis": [
        {
            "direito": "string",
            "fonte": "string",
            "artigo": "string",
            "relevancia": "alta|media|baixa"
        }
    ],
    "plano_acao": {
        "nivel_1": {
            "nome": "Negociação Direta",
            "descricao": "string",
            "prazo": "string",
            "passos": ["string"]
        },
        "nivel_2": {
            "nome": "Ouvidoria/Consumidor.gov.br",
            "descricao": "string",
            "prazo": "string",
            "passos": ["string"]
        },
        "nivel_3": {
            "nome": "Procon/JEC",
            "descricao": "string",
            "prazo": "string",
            "passos": ["string"]
        }
    },
    "riscos_limites": ["string"],
    "probabilidade_sucesso": {
        "nivel_1": float,
        "nivel_2": float,
        "nivel_3": float
    },
    "documentos_necessarios": ["string"],
    "prazo_limite": "string"
}
"""
        
        # Cria agente
        self.agent = Agent(
            model=self.model,
            system_message=self.system_prompt,
            markdown=True
        )
    
    def analyze_rights(self, case_data: Dict[str, Any], 
                      classification: Dict[str, Any]) -> Dict[str, Any]:
        """Analisa direitos aplicáveis ao caso"""
        try:
            start_time = telemetry.log_agent_start("rights_agent")
            
            # Recupera documentos relevantes
            rag_results = []
            if self.retriever:
                case_type = classification.get("case_type", "outros")
                entities = classification.get("entities", {})
                
                # Busca direitos específicos
                rights_results = self.retriever.retrieve_rights(case_type, entities)
                rag_results.extend(rights_results)
                
                # Busca procedimentos
                procedure_results = self.retriever.retrieve_procedures(case_type, entities)
                rag_results.extend(procedure_results)
                
                # Busca penalidades
                penalty_results = self.retriever.retrieve_penalties(case_type, entities)
                rag_results.extend(penalty_results)
            
            # Formata resultados RAG para o agente
            rag_context = self._format_rag_context(rag_results)
            
            # Prepara contexto do caso
            case_context = self._prepare_case_context(case_data, classification)
            
            # Processa com agente
            response = self.agent.run(
                f"Analise os direitos aplicáveis para este caso:\n\n"
                f"CONTEXTO DO CASO:\n{case_context}\n\n"
                f"DOCUMENTOS RELEVANTES:\n{rag_context}"
            )
            
            # Tenta parsear JSON da resposta
            rights_analysis = self._parse_response(response)
            
            # Adiciona metadados
            rights_analysis["case_id"] = case_data.get("case_id")
            rights_analysis["rag_sources"] = self.retriever.get_relevant_sources(rag_results) if self.retriever else []
            rights_analysis["legal_references"] = self.retriever.get_legal_references(rag_results) if self.retriever else []
            
            telemetry.log_agent_end(
                "rights_agent", 
                start_time,
                metadata={
                    "case_type": classification.get("case_type"),
                    "rights_count": len(rights_analysis.get("direitos_aplicaveis", [])),
                    "rag_sources_count": len(rights_analysis.get("rag_sources", []))
                }
            )
            
            return rights_analysis
            
        except Exception as e:
            logger.error(f"Erro no Rights Agent: {str(e)}")
            telemetry.log_agent_end(
                "rights_agent", 
                start_time,
                success=False,
                error_message=str(e)
            )
            return self._fallback_rights_analysis(case_data, classification)
    
    def _format_rag_context(self, rag_results: List) -> str:
        """Formata resultados RAG para contexto"""
        if not rag_results:
            return "Nenhum documento relevante encontrado."
        
        context_parts = []
        for i, result in enumerate(rag_results[:10], 1):  # Limita a 10 resultados
            source = result.metadata.get('source', 'Fonte desconhecida')
            score = result.score
            
            context_parts.append(
                f"[{i}] {result.text[:300]}...\n"
                f"    Fonte: {source}\n"
                f"    Relevância: {score:.3f}\n"
            )
        
        return "\n".join(context_parts)
    
    def _prepare_case_context(self, case_data: Dict[str, Any], 
                            classification: Dict[str, Any]) -> str:
        """Prepara contexto do caso"""
        context_parts = []
        
        # Informações básicas
        context_parts.append(f"**Tipo de Caso:** {classification.get('case_type', 'outros')}")
        context_parts.append(f"**Empresa:** {classification.get('entities', {}).get('empresa', 'Não identificada')}")
        context_parts.append(f"**Valor:** {classification.get('entities', {}).get('valor', 'Não informado')}")
        
        # Resumo do caso
        resumo = case_data.get("resumo_caso", "")
        if resumo:
            context_parts.append(f"**Resumo:** {resumo}")
        
        # Urgência e complexidade
        context_parts.append(f"**Urgência:** {classification.get('urgency', 'média')}")
        context_parts.append(f"**Complexidade:** {classification.get('complexity', 'simples')}")
        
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
                return self._create_fallback_response()
        except json.JSONDecodeError:
            return self._create_fallback_response()
    
    def _create_fallback_response(self) -> Dict[str, Any]:
        """Cria resposta de fallback"""
        return {
            "resumo_caso": "Caso de direitos do consumidor que requer análise detalhada.",
            "direitos_aplicaveis": [
                {
                    "direito": "Direito à informação clara e adequada",
                    "fonte": "CDC",
                    "artigo": "Art. 6º, II",
                    "relevancia": "alta"
                },
                {
                    "direito": "Direito à proteção contra práticas abusivas",
                    "fonte": "CDC",
                    "artigo": "Art. 6º, IV",
                    "relevancia": "alta"
                }
            ],
            "plano_acao": {
                "nivel_1": {
                    "nome": "Negociação Direta",
                    "descricao": "Contato direto com a empresa via SAC",
                    "prazo": "5-10 dias",
                    "passos": [
                        "Localizar contato do SAC da empresa",
                        "Preparar argumentos baseados no CDC",
                        "Fazer contato por escrito",
                        "Documentar todas as comunicações"
                    ]
                },
                "nivel_2": {
                    "nome": "Ouvidoria/Consumidor.gov.br",
                    "descricao": "Registro de reclamação em plataforma oficial",
                    "prazo": "15-30 dias",
                    "passos": [
                        "Registrar reclamação no consumidor.gov.br",
                        "Aguardar resposta da empresa",
                        "Acompanhar status da reclamação"
                    ]
                },
                "nivel_3": {
                    "nome": "Procon/JEC",
                    "descricao": "Busca de solução via órgãos competentes",
                    "prazo": "30-90 dias",
                    "passos": [
                        "Procurar Procon local",
                        "Preparar documentação",
                        "Protocolizar reclamação",
                        "Acompanhar processo"
                    ]
                }
            },
            "riscos_limites": [
                "Este é um serviço informativo, não substitui aconselhamento jurídico",
                "Prazos podem variar conforme jurisdição",
                "Resultados dependem de cada caso específico"
            ],
            "probabilidade_sucesso": {
                "nivel_1": 0.6,
                "nivel_2": 0.8,
                "nivel_3": 0.9
            },
            "documentos_necessarios": [
                "Contratos ou comprovantes",
                "Comunicações com a empresa",
                "Comprovantes de pagamento",
                "Documentos pessoais"
            ],
            "prazo_limite": "30 dias"
        }
    
    def _fallback_rights_analysis(self, case_data: Dict[str, Any], 
                                 classification: Dict[str, Any]) -> Dict[str, Any]:
        """Análise de fallback quando há erro"""
        return self._create_fallback_response()
    
    def get_rights_summary(self, rights_analysis: Dict[str, Any]) -> str:
        """Gera resumo dos direitos identificados"""
        direitos = rights_analysis.get("direitos_aplicaveis", [])
        plano = rights_analysis.get("plano_acao", {})
        
        summary_parts = []
        
        # Direitos aplicáveis
        if direitos:
            summary_parts.append("**Direitos Identificados:**")
            for direito in direitos[:3]:  # Limita a 3 direitos principais
                summary_parts.append(f"• {direito.get('direito', '')} ({direito.get('fonte', '')})")
        
        # Plano de ação
        if plano:
            summary_parts.append("\n**Estratégia Sugerida:**")
            for nivel, info in plano.items():
                if isinstance(info, dict) and info.get("nome"):
                    summary_parts.append(f"**{info['nome']}:** {info.get('descricao', '')}")
        
        return "\n".join(summary_parts)

