# 🚀 ReclamAI Conversational API v2.0

## ⭐ SOLID 10/10 - Arquitetura Conversacional Completa

Sistema de agentes de defesa do consumidor brasileiro com interface conversacional moderna e inteligente.

## 🎯 Principais Características

### ✅ API Conversacional
- **POST /message** - Endpoint principal conversacional
- Gerenciamento automático de sessões
- Contexto persistente entre mensagens
- Fluxo iterativo de coleta de informações

### ✅ Orquestração Inteligente
- Agentes especializados trabalhando em conjunto
- Estados conversacionais bem definidos
- Processamento progressivo de casos
- Respostas naturais e humanas

### ✅ Gerenciamento de Sessões
- Cada conversa tem ID único
- Histórico completo preservado
- Estado do caso mantido
- Múltiplas conversas simultâneas

## 🏗️ Arquitetura

```
Frontend Conversacional
        ↓
POST /message (API Principal)
        ↓
ConversationalOrchestrator
        ↓
┌─────────────────────────────────┐
│  Agentes Especializados         │
├─────────────────────────────────┤
│ • IntakeAgent (coleta dados)    │
│ • ClassifierAgent (classifica)  │
│ • RightsAgent (analisa direitos)│
│ • NegotiatorAgent (gera msgs)   │
└─────────────────────────────────┘
        ↓
ConversationService (persistência)
        ↓
SQLite Database
```

## 🚀 Como Usar

### 1. Iniciar a API

```bash
# Instalar dependências
pip install -r src/requirements.txt

# Configurar variáveis de ambiente
cp config.env.example .env
# Editar .env com suas API keys

# Iniciar API conversacional
python conversational_api.py
```

### 2. Testar a API

```bash
# Teste automatizado
python test_conversational_api.py

# Cliente Python de exemplo
python examples/conversational_client.py
```

### 3. Integração Frontend

```python
import requests

# Enviar mensagem
response = requests.post("http://localhost:8000/message", json={
    "message": "Preciso de ajuda com cobrança indevida",
    "session_id": None,  # Nova conversa
    "user_id": "usuario123"
})

# Resposta
{
    "session_id": "sess_abc123",
    "message": "Entendi que você tem um problema com cobrança indevida...",
    "status": "waiting_input",
    "needs_input": true,
    "next_steps": ["Informar nome da empresa"],
    "case_data": {...},
    "recommendations": [...]
}
```

## 📡 Endpoints da API

### 🎯 Principal
- **POST /message** - Envia mensagem conversacional

### 📊 Sessões
- **GET /sessions** - Lista sessões do usuário
- **GET /sessions/{id}** - Detalhes da sessão
- **DELETE /sessions/{id}** - Remove sessão

### 🔐 Autenticação
- **POST /auth/token** - Autentica usuário

### 🏥 Monitoramento
- **GET /health** - Status da API
- **GET /stats** - Estatísticas (admin)

## 🔄 Fluxo Conversacional

### Estado 1: Coletando Informações
```
Usuário: "Preciso de ajuda com cobrança indevida"
Assistente: "Entendi! Qual empresa está cobrando?"
Usuário: "TelefoneXYZ"
Assistente: "Qual é o valor da cobrança?"
```

### Estado 2: Classificando Caso
```
Assistente: "Analisando seu caso... Identifiquei como cobrança indevida."
```

### Estado 3: Analisando Direitos
```
Assistente: "Com base no CDC, você tem direito a não ser cobrado indevidamente..."
```

### Estado 4: Gerando Mensagens
```
Assistente: "Aqui estão suas mensagens personalizadas para enviar à empresa..."
```

### Estado 5: Concluído
```
Assistente: "Caso concluído! Aqui estão seus próximos passos..."
```

## 🛠️ Desenvolvimento

### Estrutura do Projeto

```
src/
├── agents/
│   ├── conversational_orchestrator.py  # Orquestrador conversacional
│   ├── intake.py                       # Coleta de dados
│   ├── classifier.py                   # Classificação
│   ├── rights.py                       # Análise de direitos
│   └── negotiator.py                   # Geração de mensagens
├── api/
│   ├── conversational_models.py        # Modelos da API
│   ├── conversation_service.py          # Serviço de conversas
│   └── auth.py                         # Autenticação
└── core/
    ├── settings.py                      # Configurações
    └── telemetry.py                    # Telemetria
```

### Adicionando Novos Agentes

1. Crie o agente em `src/agents/`
2. Adicione ao `ConversationalOrchestrator`
3. Defina novo estado conversacional
4. Implemente lógica de transição

### Customizando Fluxo

1. Modifique estados em `conversational_orchestrator.py`
2. Ajuste perguntas em `_get_next_question()`
3. Personalize recomendações em `_get_collection_recommendations()`

## 🔧 Configuração

### Variáveis de Ambiente

```bash
# API Keys
OPENAI_API_KEY=sk-...
GOOGLE_API_KEY=...

# Modelo LLM
LLM_MODEL=gpt-4

# Banco de dados
CASE_DB_PATH=data/processed/conversations.sqlite
VECTOR_DB_PATH=data/processed/vectorstore.sqlite

# API
API_HOST=0.0.0.0
API_PORT=8000
```

## 📊 Monitoramento

### Health Check
```bash
curl http://localhost:8000/health
```

### Estatísticas
```bash
curl http://localhost:8000/stats
```

### Logs
```bash
tail -f logs/conversational_api.log
```

## 🧪 Testes

### Teste Automatizado
```bash
python test_conversational_api.py
```

### Teste Manual
```bash
# Nova conversa
curl -X POST http://localhost:8000/message \
  -H "Content-Type: application/json" \
  -d '{"message": "Preciso de ajuda"}'

# Continuar conversa
curl -X POST http://localhost:8000/message \
  -H "Content-Type: application/json" \
  -d '{"message": "Meu nome é João", "session_id": "sess_abc123"}'
```

## 🚀 Deploy

### Docker
```dockerfile
FROM python:3.11-slim
COPY . /app
WORKDIR /app
RUN pip install -r src/requirements.txt
CMD ["python", "conversational_api.py"]
```

### Produção
```bash
# Usar gunicorn para produção
gunicorn conversational_api:app -w 4 -k uvicorn.workers.UvicornWorker
```

## 📈 Próximos Passos

- [ ] Integração com WhatsApp/SMS
- [ ] Dashboard de monitoramento
- [ ] Análise de sentimento
- [ ] Multi-idioma
- [ ] Integração com Procon

## 🤝 Contribuição

1. Fork o projeto
2. Crie uma branch (`git checkout -b feature/nova-feature`)
3. Commit suas mudanças (`git commit -am 'Adiciona nova feature'`)
4. Push para a branch (`git push origin feature/nova-feature`)
5. Abra um Pull Request

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo `LICENSE` para mais detalhes.

---

**ReclamAI Conversational API v2.0** - Transformando a defesa do consumidor através de conversas inteligentes! 🚀
