# ReclamAI - Documentação Técnica

## Arquitetura do Sistema

### Visão Geral
O ReclamAI é um sistema de agentes especializados para defesa do consumidor brasileiro, construído com o framework Agno. O sistema processa casos de consumidores através de um pipeline de agentes especializados, cada um com responsabilidades específicas.

### Componentes Principais

#### 1. Core (`src/core/`)
- **settings.py**: Configurações centralizadas do sistema
- **telemetry.py**: Sistema de telemetria e logging
- **utils.py**: Utilitários e funções auxiliares

#### 2. Sistema RAG (`src/rag/`)
- **loaders.py**: Carregamento de documentos de fontes públicas
- **splitter.py**: Divisão de documentos em chunks
- **embedder.py**: Geração de embeddings
- **vectorstore.py**: Armazenamento vetorial com FAISS
- **retriever.py**: Sistema de recuperação de documentos

#### 3. Agentes (`src/agents/`)
- **intake.py**: Coleta inicial de dados do usuário
- **classifier.py**: Classificação de casos e extração de entidades
- **rights.py**: Análise de direitos aplicáveis
- **negotiator.py**: Geração de mensagens personalizadas
- **orchestrator.py**: Coordenação do fluxo completo

#### 4. Templates (`src/templates/`)
- **msg_negociacao.py**: Templates para mensagens SAC
- **not_extrajudicial.py**: Templates para notificações extrajudiciais
- **sac_followup.py**: Templates para follow-up

## Fluxo de Processamento

### 1. Intake Agent
- Coleta dados do usuário
- Solicita consentimento LGPD
- Identifica urgência e riscos
- Gera ID único do caso

### 2. Classifier Agent
- Classifica tipo de caso (cobrança indevida, garantia, etc.)
- Extrai entidades (empresa, valor, datas)
- Determina complexidade e urgência
- Valida confiança da classificação

### 3. Rights Agent
- Consulta base RAG para documentos relevantes
- Identifica direitos aplicáveis ao caso
- Define estratégia de ação em 3 níveis
- Calcula probabilidade de sucesso

### 4. Negotiator Agent
- Gera mensagens personalizadas
- Aplica templates específicos por canal
- Define estratégia de comunicação
- Cria variantes para diferentes situações

### 5. Orchestrator Agent
- Coordena todo o fluxo
- Gerencia estados e transições
- Trata erros e fallbacks
- Agrega resultados finais

## Sistema RAG

### Fontes de Dados
- Código de Defesa do Consumidor (CDC)
- Consumidor.gov.br
- Procon-SP
- Banco Central
- ANATEL, ANEEL, ANS

### Processamento
1. **Carregamento**: Documentos HTML/PDF de fontes públicas
2. **Divisão**: Chunks de 1000 tokens com overlap de 150
3. **Embedding**: text-embedding-3-large (OpenAI) ou equivalente
4. **Armazenamento**: FAISS IndexFlatIP para busca por similaridade
5. **Recuperação**: Busca híbrida com filtros e reranking

### Filtros Aplicados
- Jurisdição: BR
- Idioma: pt
- Setor: específico por tipo de caso
- Tipo de conteúdo: legal_text, rights_text, procedural_text

## Configuração

### Variáveis de Ambiente
```bash
# API Keys (pelo menos uma)
OPENAI_API_KEY=sk-...
GOOGLE_API_KEY=...

# Modelos
LLM_MODEL=gpt-4o-mini
EMBEDDINGS_MODEL=text-embedding-3-large

# Banco de dados
VECTOR_DB_PATH=./data/index/reclamai.faiss
CASE_DB_PATH=./data/processed/cases.sqlite

# RAG
CHUNK_SIZE=1000
CHUNK_OVERLAP=150
TOP_K=6
SIMILARITY_THRESHOLD=0.7
```

### Instalação
```bash
# 1. Clonar repositório
git clone <repo-url>
cd reclamai-agno

# 2. Configurar ambiente
python setup.py

# 3. Configurar .env
cp .env.example .env
# Editar com suas chaves de API

# 4. Carregar dados públicos
python scripts/load_data.py

# 5. Executar aplicação
python app.py
```

## Telemetria

### Métricas Coletadas
- Latência por agente
- Tokens utilizados
- Taxa de sucesso/erro
- Qualidade das respostas
- Uso de RAG

### Logs
- Eventos de início/fim de agentes
- Erros e exceções
- Consultas RAG
- Decisões do orquestrador

## Segurança e LGPD

### Proteções Implementadas
- Consentimento explícito para uso de dados
- Não armazenamento de dados sensíveis
- Aviso sobre natureza informativa
- Redirecionamento para autoridades em casos de risco

### Limitações
- Não é aconselhamento jurídico
- Orientação geral baseada em fontes públicas
- Casos complexos podem requerer advogado
- Resultados dependem de cada situação específica

## Testes

### Casos de Teste
- 8 casos de exemplo cobrindo diferentes tipos
- Testes de classificação automática
- Testes de sistema RAG
- Testes de pipeline completo

### Execução
```bash
# Testes básicos
python scripts/test_system.py

# Testes específicos
python -m pytest tests/
```

### Métricas de Avaliação
- Precisão de classificação: >85%
- F1-score extração de entidades: >80%
- Relevância RAG: >75%
- Tempo de resposta P95: <5s
- Satisfação do usuário: >4.0/5.0

## Monitoramento

### Health Checks
- Disponibilidade de APIs
- Integridade da base RAG
- Performance dos agentes
- Qualidade das respostas

### Alertas
- Falhas de API
- Degradação de performance
- Erros críticos
- Baixa qualidade de respostas

## Desenvolvimento

### Estrutura de Código
- Separação clara de responsabilidades
- Padrões consistentes
- Documentação inline
- Testes automatizados

### Extensibilidade
- Novos agentes facilmente adicionáveis
- Templates customizáveis
- Fontes RAG extensíveis
- Métricas configuráveis

### Contribuição
1. Fork do repositório
2. Branch para feature
3. Implementação com testes
4. Pull request com documentação

## Troubleshooting

### Problemas Comuns
1. **Erro de API Key**: Verificar configuração no .env
2. **Base RAG vazia**: Executar scripts/load_data.py
3. **Performance lenta**: Verificar configurações de chunk
4. **Classificação incorreta**: Ajustar prompts dos agentes

### Logs Úteis
- `logs/reclamai_telemetry.log`: Telemetria geral
- `logs/agent_*.log`: Logs específicos por agente
- `logs/rag_*.log`: Logs do sistema RAG

### Suporte
- Documentação: README.md
- Issues: GitHub Issues
- Discussões: GitHub Discussions
- Email: suporte@reclamai.com

---

**Versão**: 0.1.0  
**Última atualização**: Outubro 2025  
**Licença**: MIT

