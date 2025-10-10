def render_followup_template(data: dict) -> str:
    """Renderiza template para follow-up via WhatsApp"""
    template = """
Olá! 👋

Sobre o caso {CASE_ID}, gostaria de acompanhar o status da solicitação enviada em {DATAS}.

Podem me informar sobre o andamento?

Obrigado!
{NOME}
"""
    
    return template.format(**data)

def render_whatsapp_initial_template(data: dict) -> str:
    """Renderiza template inicial para WhatsApp"""
    template = """
Olá! 👋

Preciso de ajuda com um caso de direitos do consumidor.

**Caso:** {CASE_ID}
**Empresa:** {EMPRESA}
**Valor:** {VALOR}
**Data:** {DATAS}

Podem me ajudar a resolver isso?

Obrigado!
{NOME}
"""
    
    return template.format(**data)

def render_whatsapp_escalation_template(data: dict) -> str:
    """Renderiza template de escalação para WhatsApp"""
    template = """
Olá! 

Como não obtive retorno sobre o caso {CASE_ID}, preciso escalar a questão.

**Situação:** {TIPO_CASO}
**Valor:** {VALOR}
**Prazo:** {PRAZO}

Podem me passar com um supervisor?

Obrigado!
{NOME}
"""
    
    return template.format(**data)

def render_sms_template(data: dict) -> str:
    """Renderiza template para SMS"""
    template = """
Caso {CASE_ID} - {EMPRESA} - Valor: {VALOR}. Aguardo retorno em {PRAZO}. {NOME}
"""
    
    return template.format(**data)

def render_email_formal_template(data: dict) -> str:
    """Renderiza template para email formal"""
    template = """
Assunto: Caso {CASE_ID} - Solicitação de Revisão

Prezados,

Venho por meio desta solicitar revisão do caso {CASE_ID} relacionado ao contrato {N_CONTRATO}.

**Detalhes:**
- Empresa: {EMPRESA}
- Valor: {VALOR}
- Data: {DATAS}
- Protocolos: {PROTOCOLOS}

Solicito retorno em até {PRAZO} dias.

Atenciosamente,
{NOME}
"""
    
    return template.format(**data)

def render_ouvidoria_template(data: dict) -> str:
    """Renderiza template para reclamação em ouvidoria"""
    template = """
**Categoria:** {TIPO_CASO}
**Urgência:** Média

**Relato:**

Identifico irregularidade no contrato {N_CONTRATO} da empresa {EMPRESA} no valor de {VALOR}, ocorrida em {DATAS}.

**Solicitação:**

1. Revisão da cobrança
2. Esclarecimentos sobre procedimentos
3. Correção de irregularidades
4. Compensação por danos, se aplicável

**Protocolos anteriores:** {PROTOCOLOS}

**Prazo para resposta:** {PRAZO} dias

Atenciosamente,
{NOME}
"""
    
    return template.format(**data)

