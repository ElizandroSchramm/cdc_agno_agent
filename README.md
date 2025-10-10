# ReclamAI - Agente de Defesa do Consumidor

## Instalação

### 1. Criar ambiente virtual
```bash
python3 -m venv .venv
```

### 2. Ativar ambiente virtual
```bash
# Linux/Mac
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

### 3. Instalar dependências
```bash
pip install -r src/requirements.txt
```

### 4. Configurar variáveis de ambiente
```bash
cp .env.example .env
# Edite o arquivo .env com suas chaves de API
```

### 5. Executar aplicação
```bash
python app.py
```

## Configuração

### Chaves de API
Configure pelo menos uma das seguintes chaves no arquivo `.env`:

- `OPENAI_API_KEY`: Para usar modelos OpenAI (GPT-4, embeddings)
- `GOOGLE_API_KEY`: Para usar modelos Google (Gemini)

### Fontes de Dados
O sistema carrega automaticamente fontes públicas brasileiras:
- Código de Defesa do Consumidor (CDC)
- Consumidor.gov.br
- Procon-SP
- Banco Central
- ANATEL, ANEEL, ANS

## Uso

### Interface CLI
```bash
python app.py
```

### Exemplo de uso
```
ReclamAI pronto. Descreva seu caso:
> Estou sendo cobrado indevidamente pela empresa XYZ no valor de R$ 500,00
```

### Fluxo do Sistema
1. **Intake**: Coleta dados do usuário e pede consentimento
2. **Classifier**: Classifica tipo de caso e extrai entidades
3. **RAG**: Busca documentos relevantes na base jurídica
4. **Rights**: Identifica direitos aplicáveis e estratégia
5. **Negotiator**: Gera mensagens personalizadas
6. **Orchestrator**: Coordena todo o fluxo

## Estrutura do Projeto

```
reclamai-agno/
├── app.py                 # Aplicação principal
├── .env.example          # Exemplo de configuração
├── src/
│   ├── core/             # Configurações e utilitários
│   ├── rag/              # Sistema RAG
│   ├── agents/           # Agentes especializados
│   ├── templates/        # Templates de mensagens
│   └── tools/           # Ferramentas auxiliares
└── data/                 # Dados e índices
```

## Agentes

### Intake Agent
- Coleta dados do usuário
- Solicita consentimento LGPD
- Identifica urgência e riscos

### Classifier Agent
- Classifica tipo de caso
- Extrai entidades (empresa, valor, datas)
- Determina complexidade

### Rights Agent
- Analisa direitos aplicáveis
- Define estratégia de ação
- Identifica procedimentos

### Negotiator Agent
- Gera mensagens personalizadas
- Cria templates para diferentes canais
- Define estratégia de comunicação

### Orchestrator Agent
- Coordena todo o fluxo
- Gerencia estados e transições
- Trata erros e fallbacks

## Templates

### Mensagens SAC
- Email inicial
- Follow-up
- Escalação

### Notificações Extrajudiciais
- Notificação formal
- Notificação legal

### Canais de Comunicação
- WhatsApp
- SMS
- Email formal
- Ouvidoria

## Segurança e LGPD

- Consentimento explícito para uso de dados
- Não armazenamento de dados sensíveis
- Aviso sobre natureza informativa
- Redirecionamento para autoridades em casos de risco

## Limitações

- **Não é aconselhamento jurídico**
- Orientação geral baseada em fontes públicas
- Casos complexos podem requerer advogado
- Resultados dependem de cada situação específica

## Desenvolvimento

### Executar testes
```bash
python -m pytest tests/
```

### Executar com debug
```bash
DEBUG=true python app.py
```

### Reindexar base RAG
```bash
python scripts/reindex.py
```

## Suporte

Para dúvidas ou problemas:
1. Verifique a documentação
2. Consulte os logs de telemetria
3. Entre em contato com o suporte técnico

---

**Importante**: Este sistema oferece orientação geral sobre direitos do consumidor. Para questões jurídicas específicas, consulte um advogado especializado.