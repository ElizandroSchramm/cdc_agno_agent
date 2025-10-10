import re
import json
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import uuid

def extract_entities(text: str) -> Dict[str, Any]:
    """Extrai entidades básicas do texto usando regex"""
    entities = {}
    
    # CPF
    cpf_pattern = r'\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b'
    cpfs = re.findall(cpf_pattern, text)
    if cpfs:
        entities['cpf'] = cpfs[0].replace('.', '').replace('-', '')
    
    # Valores monetários
    valor_pattern = r'R\$\s*[\d.,]+|\d+[\d.,]*\s*reais?'
    valores = re.findall(valor_pattern, text, re.IGNORECASE)
    if valores:
        entities['valores'] = valores
    
    # Datas
    data_pattern = r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b'
    datas = re.findall(data_pattern, text)
    if datas:
        entities['datas'] = datas
    
    # Números de contrato/protocolo
    contrato_pattern = r'\b\d{6,}\b|\b[A-Z]{2,}\d{4,}\b'
    contratos = re.findall(contrato_pattern, text)
    if contratos:
        entities['contratos'] = contratos
    
    return entities

def validate_json_response(response: str) -> Dict[str, Any]:
    """Valida e limpa resposta JSON"""
    try:
        # Tenta extrair JSON da resposta
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
        else:
            return {"error": "Resposta não contém JSON válido"}
    except json.JSONDecodeError as e:
        return {"error": f"Erro ao decodificar JSON: {str(e)}"}

def format_currency(value: str) -> str:
    """Formata valor monetário"""
    # Remove caracteres não numéricos exceto vírgula e ponto
    clean_value = re.sub(r'[^\d.,]', '', value)
    
    # Se tem vírgula, assume formato brasileiro (1.000,00)
    if ',' in clean_value:
        return f"R$ {clean_value}"
    
    # Se só tem números, assume centavos
    if '.' in clean_value:
        return f"R$ {clean_value}"
    
    # Se só números, assume reais
    return f"R$ {clean_value},00"

def calculate_deadline(days: int = 10) -> str:
    """Calcula prazo em dias corridos"""
    deadline = datetime.now() + timedelta(days=days)
    return deadline.strftime("%d/%m/%Y")

def generate_case_id() -> str:
    """Gera ID único para caso"""
    return f"CASE_{datetime.now().strftime('%Y%m%d')}_{str(uuid.uuid4())[:8].upper()}"

def sanitize_text(text: str) -> str:
    """Remove caracteres problemáticos do texto"""
    # Remove caracteres de controle
    text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
    # Normaliza espaços
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def extract_company_name(text: str) -> Optional[str]:
    """Extrai nome de empresa do texto"""
    # Padrões comuns de empresas brasileiras
    patterns = [
        r'([A-Z][a-záàâãéèêíìîóòôõúùûç\s]+)\s+(LTDA|S\.A\.|S/A|LTDA\.|EIRELI)',
        r'([A-Z][a-záàâãéèêíìîóòôõúùûç\s]+)\s+(BANCO|CORRETORA|FINANCEIRA)',
        r'([A-Z][a-záàâãéèêíìîóòôõúùûç\s]+)\s+(TELECOM|ENERGIA|DISTRIBUIDORA)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    
    return None

def classify_case_type(text: str) -> str:
    """Classifica tipo de caso baseado em palavras-chave"""
    text_lower = text.lower()
    
    keywords = {
        'cobranca_indevida': ['cobrança indevida', 'cobrança incorreta', 'cobrança sem contrato', 'cobrança sem autorização'],
        'renegociacao_divida': ['renegociar', 'renegociação', 'parcelar', 'parcelamento', 'dívida'],
        'atraso_entrega': ['atraso', 'entrega', 'prazo', 'demora', 'produto'],
        'garantia': ['garantia', 'defeito', 'produto defeituoso', 'troca', 'devolução'],
        'cancelamento': ['cancelar', 'cancelamento', 'rescindir', 'desistir'],
        'servico_essencial': ['corte', 'suspensão', 'energia', 'água', 'gás', 'telefone'],
        'outros': []
    }
    
    for case_type, words in keywords.items():
        if any(word in text_lower for word in words):
            return case_type
    
    return 'outros'

def validate_consent(text: str) -> bool:
    """Valida se há consentimento explícito"""
    consent_words = ['aceito', 'concordo', 'autorizo', 'permito', 'sim', 'ok']
    text_lower = text.lower()
    
    return any(word in text_lower for word in consent_words)

def format_phone_number(phone: str) -> str:
    """Formata número de telefone"""
    # Remove caracteres não numéricos
    clean_phone = re.sub(r'[^\d]', '', phone)
    
    # Se tem 11 dígitos, assume celular
    if len(clean_phone) == 11:
        return f"({clean_phone[:2]}) {clean_phone[2:7]}-{clean_phone[7:]}"
    
    # Se tem 10 dígitos, assume fixo
    if len(clean_phone) == 10:
        return f"({clean_phone[:2]}) {clean_phone[2:6]}-{clean_phone[6:]}"
    
    return phone

