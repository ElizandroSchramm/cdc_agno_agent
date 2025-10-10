from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.models.google import Gemini
from agno.tools import Function
from typing import Dict, Any, List
import json
import sqlite3
from datetime import datetime
from src.core.settings import settings
from src.core.telemetry import telemetry
from src.core.utils import generate_case_id, validate_consent, extract_entities
import logging

logger = logging.getLogger(__name__)

class CaseDB(Function):
    """Ferramenta para persistir dados do caso"""
    
    def __init__(self, db_path: str):
        super().__init__(
            name="case_db_write",
            description="Persistir dossiê do caso no banco de dados"
        )
        # Usa __dict__ para definir atributos dinamicamente
        self.__dict__['db_path'] = db_path
        self._init_db()
    
    def _init_db(self):
        """Inicializa banco de dados SQLite"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS cases (
                    id TEXT PRIMARY KEY,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    user_input TEXT,
                    case_data TEXT,
                    status TEXT DEFAULT 'intake',
                    consent_given BOOLEAN DEFAULT FALSE
                )
            ''')
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Erro ao inicializar banco de dados: {str(e)}")
    
    def run(self, payload: Dict[str, Any]) -> str:
        """Salva dados do caso"""
        try:
            case_id = payload.get('case_id', generate_case_id())
            user_input = payload.get('user_input', '')
            case_data = json.dumps(payload.get('case_data', {}))
            consent_given = payload.get('consent_given', False)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO cases 
                (id, user_input, case_data, consent_given, updated_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (case_id, user_input, case_data, consent_given, datetime.now()))
            
            conn.commit()
            conn.close()
            
            return f"Caso {case_id} salvo com sucesso"
            
        except Exception as e:
            logger.error(f"Erro ao salvar caso: {str(e)}")
            return f"Erro ao salvar caso: {str(e)}"

class IntakeAgent:
    """Agente de coleta inicial de dados do usuário"""
    
    def __init__(self):
        # Configura modelo
        if settings.openai_key:
            self.model = OpenAIChat(id=settings.llm_model, api_key=settings.openai_key)
        elif settings.google_api_key:
            self.model = Gemini(id=settings.llm_model, api_key=settings.google_api_key)
        else:
            raise ValueError("Nenhuma API key configurada")
        
        # Cria ferramentas
        self.case_db = CaseDB(settings.case_db_path)
        
        # Prompt do sistema
        self.system_prompt = """
Você é o Intake Agent do ReclamAI. Objetivo: captar o relato do usuário e transformá-lo em um dossiê inicial do caso, pedindo consentimento claro para uso dos dados. Responda em pt-BR, linguagem simples, sem juriquês.

Regras:
- Sempre explique, em até 2 frases, como os dados serão usados: (i) para entender o caso, (ii) gerar textos e (iii) registrar histórico. Sem compartilhar com terceiros sem autorização.
- Colete: {tipo_problema?}, {empresas_env}, {datas_eventos}, {valores_env}, {provas_evidencias}, {tentativas_previas}, {preferencia_negociacao}, {aceita_negativacao?}, {contatos_empresa}, {consentimento}.
- Valide: peça confirmação final antes de salvar.
- Se identificar riscos ou urgência (fraude, corte de serviço essencial), oriente procurar autoridade competente e/ou advogado.

Formato de resposta esperado:
{
    "case_id": "string",
    "tipo_problema": "string",
    "empresas_env": ["string"],
    "datas_eventos": ["string"],
    "valores_env": ["string"],
    "provas_evidencias": ["string"],
    "tentativas_previas": ["string"],
    "preferencia_negociacao": "string",
    "aceita_negativacao": boolean,
    "contatos_empresa": ["string"],
    "consentimento": boolean,
    "resumo_caso": "string",
    "urgencia": "baixa|media|alta",
    "riscos_identificados": ["string"]
}
"""
        
        # Cria agente
        self.agent = Agent(
            model=self.model,
            system_message=self.system_prompt,
            tools=[self.case_db],
            markdown=True
        )
    
    def process(self, user_input: str) -> Dict[str, Any]:
        """Processa entrada do usuário"""
        try:
            start_time = telemetry.log_agent_start("intake_agent")
            
            # Gera ID do caso
            case_id = generate_case_id()
            
            # Processa com agente
            response = self.agent.run(
                f"Processe este relato do usuário e colete todas as informações necessárias:\n\n{user_input}\n\nCaso ID: {case_id}"
            )
            
            # Extrai entidades do texto
            entities = extract_entities(user_input)
            
            # Tenta parsear JSON da resposta
            try:
                case_data = json.loads(response)
            except:
                # Se não conseguir parsear, cria estrutura básica
                case_data = {
                    "case_id": case_id,
                    "tipo_problema": "outros",
                    "empresas_env": [],
                    "datas_eventos": [],
                    "valores_env": [],
                    "provas_evidencias": [],
                    "tentativas_previas": [],
                    "preferencia_negociacao": "email",
                    "aceita_negativacao": False,
                    "contatos_empresa": [],
                    "consentimento": validate_consent(user_input),
                    "resumo_caso": user_input[:200] + "...",
                    "urgencia": "media",
                    "riscos_identificados": []
                }
            
            # Adiciona entidades extraídas
            case_data.update(entities)
            
            # Salva no banco
            self.case_db.run({
                "case_id": case_id,
                "user_input": user_input,
                "case_data": case_data,
                "consent_given": case_data.get("consentimento", False)
            })
            
            telemetry.log_agent_end(
                "intake_agent", 
                start_time,
                metadata={"case_id": case_id, "consent_given": case_data.get("consentimento", False)}
            )
            
            return case_data
            
        except Exception as e:
            logger.error(f"Erro no Intake Agent: {str(e)}")
            telemetry.log_agent_end(
                "intake_agent", 
                start_time,
                success=False,
                error_message=str(e)
            )
            return {"error": str(e)}
    
    def get_response_message(self, case_data: Dict[str, Any]) -> str:
        """Gera mensagem de resposta para o usuário"""
        if case_data.get("consentimento"):
            return f"""
✅ **Caso registrado com sucesso!**

**ID do Caso:** {case_data.get('case_id', 'N/A')}

**Resumo:** {case_data.get('resumo_caso', 'Não disponível')}

**Próximos passos:** Seu caso será analisado e você receberá orientações personalizadas sobre seus direitos e estratégias de ação.

**Consentimento:** Confirmado para uso dos dados conforme explicado.

---
*Este é um serviço informativo. Para questões jurídicas específicas, consulte um advogado.*
"""
        else:
            return """
❌ **Consentimento necessário**

Para prosseguir com a análise do seu caso, precisamos do seu consentimento explícito para:

1. **Processar** suas informações para entender o problema
2. **Gerar** textos personalizados de negociação
3. **Registrar** histórico do caso para acompanhamento

**Seus dados não serão compartilhados com terceiros** sem sua autorização.

Por favor, confirme se aceita o uso dos seus dados digitando "aceito" ou "concordo".
"""

