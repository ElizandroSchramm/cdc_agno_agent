def render_sac_template(data: dict) -> str:
    """Renderiza template para mensagem SAC inicial"""
    template = """
Assunto: Solicitação de revisão/renegociação – {N_CONTRATO}

Prezados(as),

Identifiquei uma situação que requer atenção em relação ao contrato {N_CONTRATO}. Com base em referências públicas (ex.: CDC e orientações de órgãos de defesa do consumidor), solicito:

1) Revisão da cobrança no valor de {VALOR}
2) Análise das datas mencionadas: {DATAS}
3) Esclarecimentos sobre os procedimentos aplicados

Proponho uma solução amigável e aguardo retorno em até {PRAZO} dias corridos. 

Seguem dados para identificação:
- Protocolos anteriores: {PROTOCOLOS}
- Caso: {CASE_ID}

Atenciosamente,
{NOME}
"""
    
    return template.format(**data)

def render_followup_template(data: dict) -> str:
    """Renderiza template para follow-up"""
    template = """
Olá! 👋

Sobre o caso {CASE_ID}, gostaria de acompanhar o status da solicitação enviada em {DATAS}.

Podem me informar sobre o andamento?

Obrigado!
{NOME}
"""
    
    return template.format(**data)

def render_escalation_template(data: dict) -> str:
    """Renderiza template para escalação"""
    template = """
Assunto: Escalação - Caso {CASE_ID}

Prezados,

Como não obtive retorno satisfatório sobre o caso {CASE_ID} (valor: {VALOR}), venho por meio desta escalar a questão para análise superior.

Solicito:
- Resposta definitiva em até {PRAZO} dias
- Justificativa técnica para a decisão
- Contato direto com supervisor/gerente

Caso não haja solução, seguirei com os procedimentos legais cabíveis.

Atenciosamente,
{NOME}
"""
    
    return template.format(**data)

