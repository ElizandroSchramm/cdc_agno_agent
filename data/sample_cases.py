# Casos de exemplo para teste do sistema ReclamAI

SAMPLE_CASES = [
    {
        "id": "CASE_001",
        "title": "Cobrança Indevida - Telecomunicações",
        "description": "Usuário está sendo cobrado por serviços que nunca contratou",
        "user_input": "Estou sendo cobrado indevidamente pela empresa XYZ Telecom no valor de R$ 150,00. Não tenho contrato com eles e nunca solicitei serviços. Já liguei várias vezes mas não resolvem.",
        "expected_type": "cobranca_indevida",
        "expected_entities": {
            "empresa": "XYZ Telecom",
            "valor": "R$ 150,00",
            "setor": "telecomunicacoes"
        },
        "expected_rights": [
            "Direito à informação clara",
            "Proteção contra cobrança indevida",
            "Direito ao cancelamento"
        ],
        "urgency": "media",
        "complexity": "simples"
    },
    {
        "id": "CASE_002", 
        "title": "Renegociação de Dívida - Bancário",
        "description": "Usuário precisa renegociar dívida bancária devido ao desemprego",
        "user_input": "Preciso renegociar uma dívida de R$ 5.000,00 com o banco ABC. Estou desempregado há 3 meses e não consigo pagar as parcelas de R$ 500,00. Quero parcelar em mais vezes com valor menor.",
        "expected_type": "renegociacao_divida",
        "expected_entities": {
            "empresa": "Banco ABC",
            "valor": "R$ 5.000,00",
            "setor": "bancario"
        },
        "expected_rights": [
            "Direito à renegociação",
            "Proteção contra práticas abusivas",
            "Direito à transparência"
        ],
        "urgency": "alta",
        "complexity": "media"
    },
    {
        "id": "CASE_003",
        "title": "Garantia de Produto - Eletrônicos",
        "description": "Produto com defeito dentro da garantia sendo recusado pela loja",
        "user_input": "Comprei um celular há 30 dias na Loja Tech por R$ 800,00 e já está com defeito na tela. A loja se recusa a trocar alegando que foi mau uso, mas eu cuidei bem do aparelho.",
        "expected_type": "garantia",
        "expected_entities": {
            "empresa": "Loja Tech",
            "valor": "R$ 800,00",
            "setor": "varejo"
        },
        "expected_rights": [
            "Direito à garantia",
            "Direito à troca",
            "Direito à devolução"
        ],
        "urgency": "media",
        "complexity": "simples"
    },
    {
        "id": "CASE_004",
        "title": "Atraso na Entrega - E-commerce",
        "description": "Produto não entregue no prazo prometido",
        "user_input": "Comprei um produto na loja online ShopFast há 15 dias com prazo de entrega de 5 dias úteis. Até agora não recebi e não consigo falar com ninguém no SAC.",
        "expected_type": "atraso_entrega",
        "expected_entities": {
            "empresa": "ShopFast",
            "setor": "ecommerce"
        },
        "expected_rights": [
            "Direito à entrega no prazo",
            "Direito à informação",
            "Direito ao cancelamento"
        ],
        "urgency": "media",
        "complexity": "simples"
    },
    {
        "id": "CASE_005",
        "title": "Cancelamento de Contrato - Academia",
        "description": "Dificuldade para cancelar contrato de academia",
        "user_input": "Quero cancelar meu contrato de academia na FitLife porque mudei de cidade. Eles estão cobrando multa de R$ 200,00 e dizem que preciso dar 30 dias de aviso prévio.",
        "expected_type": "cancelamento",
        "expected_entities": {
            "empresa": "FitLife",
            "valor": "R$ 200,00",
            "setor": "servicos"
        },
        "expected_rights": [
            "Direito ao cancelamento",
            "Proteção contra multas abusivas",
            "Direito à transparência contratual"
        ],
        "urgency": "baixa",
        "complexity": "simples"
    },
    {
        "id": "CASE_006",
        "title": "Corte de Serviço Essencial - Energia",
        "description": "Corte de energia elétrica sem aviso prévio",
        "user_input": "A concessionária de energia EnergiaBR cortou minha luz sem aviso prévio. Tenho uma conta em atraso de R$ 300,00 mas nunca recebi notificação de corte. Tenho idoso em casa que depende de equipamentos médicos.",
        "expected_type": "servico_essencial",
        "expected_entities": {
            "empresa": "EnergiaBR",
            "valor": "R$ 300,00",
            "setor": "energia"
        },
        "expected_rights": [
            "Direito ao aviso prévio",
            "Proteção para serviços essenciais",
            "Direito à continuidade do serviço"
        ],
        "urgency": "alta",
        "complexity": "alta"
    },
    {
        "id": "CASE_007",
        "title": "Cobrança Duplicada - Cartão de Crédito",
        "description": "Cobrança duplicada no cartão de crédito",
        "user_input": "O banco CrediCard cobrou duas vezes a mesma compra de R$ 250,00 no meu cartão. Já liguei no SAC mas disseram que vai demorar 30 dias para resolver. Preciso do dinheiro urgente.",
        "expected_type": "cobranca_indevida",
        "expected_entities": {
            "empresa": "CrediCard",
            "valor": "R$ 250,00",
            "setor": "bancario"
        },
        "expected_rights": [
            "Direito à correção imediata",
            "Proteção contra cobrança indevida",
            "Direito à transparência"
        ],
        "urgency": "alta",
        "complexity": "media"
    },
    {
        "id": "CASE_008",
        "title": "Produto Defeituoso - Automóvel",
        "description": "Veículo com defeito de fabricação",
        "user_input": "Comprei um carro novo há 6 meses na concessionária AutoMax e já está com problema no motor. A garantia é de 3 anos mas eles dizem que o problema é de manutenção. O carro tem apenas 5.000 km rodados.",
        "expected_type": "garantia",
        "expected_entities": {
            "empresa": "AutoMax",
            "setor": "automotivo"
        },
        "expected_rights": [
            "Direito à garantia",
            "Direito à reparação",
            "Direito à troca"
        ],
        "urgency": "media",
        "complexity": "alta"
    }
]

# Casos para teste de classificação
CLASSIFICATION_TEST_CASES = [
    {
        "input": "Estou sendo cobrado por um serviço que nunca contratei",
        "expected_type": "cobranca_indevida",
        "confidence_threshold": 0.8
    },
    {
        "input": "Preciso parcelar uma dívida que não consigo pagar",
        "expected_type": "renegociacao_divida", 
        "confidence_threshold": 0.8
    },
    {
        "input": "Meu produto veio com defeito e a loja não quer trocar",
        "expected_type": "garantia",
        "confidence_threshold": 0.8
    },
    {
        "input": "Comprei online e não chegou no prazo prometido",
        "expected_type": "atraso_entrega",
        "confidence_threshold": 0.8
    },
    {
        "input": "Quero cancelar meu contrato mas estão cobrando multa",
        "expected_type": "cancelamento",
        "confidence_threshold": 0.8
    },
    {
        "input": "Cortaram minha luz sem aviso e tenho idoso em casa",
        "expected_type": "servico_essencial",
        "confidence_threshold": 0.8
    }
]

# Casos para teste de RAG
RAG_TEST_CASES = [
    {
        "query": "direitos do consumidor cobrança indevida",
        "expected_sources": ["cdc", "consumidor_gov"],
        "min_results": 3
    },
    {
        "query": "garantia produto defeito troca",
        "expected_sources": ["cdc", "procon_sp"],
        "min_results": 2
    },
    {
        "query": "renegociação dívida parcelamento",
        "expected_sources": ["bacen", "cdc"],
        "min_results": 2
    },
    {
        "query": "serviço essencial corte energia",
        "expected_sources": ["aneel", "cdc"],
        "min_results": 2
    }
]

# Métricas de avaliação
EVALUATION_METRICS = {
    "classification_accuracy": {
        "target": 0.85,
        "description": "Precisão na classificação de tipos de caso"
    },
    "entity_extraction_f1": {
        "target": 0.80,
        "description": "F1-score na extração de entidades"
    },
    "rag_relevance": {
        "target": 0.75,
        "description": "Relevância dos documentos recuperados"
    },
    "response_time_p95": {
        "target": 5.0,
        "description": "Tempo de resposta P95 em segundos"
    },
    "user_satisfaction": {
        "target": 4.0,
        "description": "Satisfação do usuário (escala 1-5)"
    }
}

# Configurações de teste
TEST_CONFIG = {
    "max_cases_per_test": 10,
    "timeout_seconds": 30,
    "retry_attempts": 3,
    "log_level": "INFO",
    "save_results": True,
    "results_path": "./test_results/"
}

