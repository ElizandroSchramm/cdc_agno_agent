def render_notification_template(data: dict) -> str:
    """Renderiza template para notificação extrajudicial"""
    template = """
# Notificação Extrajudicial

**Notificante:** {NOME}, CPF {CPF}  
**Notificada:** {EMPRESA}  
**Caso:** {CASE_ID}  
**Data:** {DATAS}  

## Fatos

Identifico irregularidades no contrato {N_CONTRATO} no valor de {VALOR}, conforme documentado nas datas {DATAS}.

## Fundamentos (referências públicas)

Com base no Código de Defesa do Consumidor (Lei 8.078/90) e orientações dos órgãos competentes:

- **Art. 6º, II** - Direito à informação adequada e clara
- **Art. 6º, IV** - Proteção contra práticas abusivas  
- **Art. 25** - Direito à garantia contratual
- **Art. 46** - Direito à revisão contratual

## Requer

1. **Revisão imediata** da cobrança no valor de {VALOR}
2. **Esclarecimentos** sobre os procedimentos aplicados
3. **Correção** de eventuais irregularidades identificadas
4. **Compensação** por danos morais e materiais, se aplicável

## Prazo

Concede-se o prazo de **{PRAZO} dias corridos** para solução amigável, contados a partir do recebimento desta notificação.

## Consequências

Caso não haja solução satisfatória no prazo estabelecido, seguirei com os procedimentos legais cabíveis, incluindo:

- Registro de reclamação no Consumidor.gov.br
- Busca de solução via Procon
- Ajuizamento de ação judicial, se necessário

---

**Local e Data:** {DATAS}  
**Assinatura:** {NOME}  
**CPF:** {CPF}

---

*Esta notificação tem caráter extrajudicial e visa solução amigável da questão, conforme previsto no CDC.*
"""
    
    return template.format(**data)

def render_legal_notice_template(data: dict) -> str:
    """Renderiza template para notificação legal mais formal"""
    template = """
# NOTIFICAÇÃO EXTRAJUDICIAL

**NOTIFICANTE:** {NOME}, brasileiro(a), portador(a) do CPF {CPF}

**NOTIFICADA:** {EMPRESA}

**OBJETO:** Notificação extrajudicial para solução amigável

## I - DOS FATOS

1. O notificante possui contrato de prestação de serviços sob o número {N_CONTRATO};
2. Identificou-se cobrança irregular no valor de {VALOR};
3. Os fatos ocorreram nas datas {DATAS};
4. Protocolos anteriores: {PROTOCOLOS};

## II - DO DIREITO

Com fundamento no Código de Defesa do Consumidor (Lei 8.078/90):

- **Art. 6º, II** - Direito à informação adequada e clara sobre produtos e serviços;
- **Art. 6º, IV** - Proteção contra práticas abusivas;
- **Art. 25** - Direito à garantia contratual;
- **Art. 46** - Direito à revisão contratual;

## III - DO PEDIDO

Requer-se:

1. Revisão imediata da cobrança;
2. Esclarecimentos sobre procedimentos;
3. Correção de irregularidades;
4. Compensação por danos, se aplicável;

## IV - DO PRAZO

Concede-se o prazo de **{PRAZO} dias corridos** para solução amigável.

## V - DAS CONSEQUÊNCIAS

Não havendo solução, seguir-se-á com procedimentos legais cabíveis.

---

**Local e Data:** {DATAS}  
**Assinatura:** {NOME}
"""
    
    return template.format(**data)

