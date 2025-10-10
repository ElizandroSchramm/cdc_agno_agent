#!/usr/bin/env python3
"""
Cliente Python para a API Conversacional ReclamAI
Exemplo de integração com frontend conversacional
"""

import requests
import json
from typing import Dict, Any, Optional
from datetime import datetime

class ReclamAIClient:
    """Cliente para a API Conversacional ReclamAI"""
    
    def __init__(self, base_url: str = "http://localhost:8000", api_token: str = None):
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self.session_id = None
        self.conversation_history = []
    
    def authenticate(self, user_id: str, password: str = None) -> bool:
        """
        Autentica usuário na API
        
        Args:
            user_id: ID do usuário
            password: Senha (opcional para desenvolvimento)
        
        Returns:
            bool: True se autenticado com sucesso
        """
        try:
            # Em produção, isso seria uma chamada real de autenticação
            # Por enquanto, simula autenticação
            self.api_token = f"token_{user_id}_{datetime.now().timestamp()}"
            print(f"✅ Autenticado como: {user_id}")
            return True
            
        except Exception as e:
            print(f"❌ Erro na autenticação: {e}")
            return False
    
    def send_message(self, message: str) -> Dict[str, Any]:
        """
        Envia mensagem para o sistema conversacional
        
        Args:
            message: Mensagem do usuário
        
        Returns:
            Dict com resposta da API
        """
        if not self.api_token:
            raise ValueError("Usuário não autenticado. Chame authenticate() primeiro.")
        
        try:
            headers = {
                "Authorization": f"Bearer {self.api_token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "message": message,
                "session_id": self.session_id,
                "user_id": "user_from_token"  # Em produção, extrair do token
            }
            
            response = requests.post(
                f"{self.base_url}/message",
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Atualiza session_id se for nova sessão
                if not self.session_id:
                    self.session_id = data.get("session_id")
                
                # Adiciona ao histórico
                self.conversation_history.append({
                    "role": "user",
                    "message": message,
                    "timestamp": datetime.now().isoformat()
                })
                
                self.conversation_history.append({
                    "role": "assistant", 
                    "message": data.get("message"),
                    "timestamp": datetime.now().isoformat(),
                    "status": data.get("status"),
                    "needs_input": data.get("needs_input")
                })
                
                return data
            else:
                error_msg = f"HTTP {response.status_code}: {response.text}"
                print(f"❌ Erro: {error_msg}")
                return {"error": error_msg}
                
        except requests.exceptions.RequestException as e:
            error_msg = f"Erro de conexão: {e}"
            print(f"❌ {error_msg}")
            return {"error": error_msg}
    
    def get_session_info(self) -> Optional[Dict[str, Any]]:
        """Obtém informações da sessão atual"""
        if not self.session_id:
            return None
        
        try:
            headers = {
                "Authorization": f"Bearer {self.api_token}",
                "Content-Type": "application/json"
            }
            
            response = requests.get(
                f"{self.base_url}/sessions/{self.session_id}",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"❌ Erro ao obter sessão: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ Erro: {e}")
            return None
    
    def list_sessions(self) -> List[Dict[str, Any]]:
        """Lista sessões do usuário"""
        try:
            headers = {
                "Authorization": f"Bearer {self.api_token}",
                "Content-Type": "application/json"
            }
            
            response = requests.get(
                f"{self.base_url}/sessions",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get("sessions", [])
            else:
                print(f"❌ Erro ao listar sessões: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Erro: {e}")
            return []
    
    def get_conversation_summary(self) -> str:
        """Gera resumo da conversa atual"""
        if not self.conversation_history:
            return "Nenhuma conversa iniciada"
        
        user_messages = [msg for msg in self.conversation_history if msg["role"] == "user"]
        assistant_messages = [msg for msg in self.conversation_history if msg["role"] == "assistant"]
        
        summary = f"""
📋 **Resumo da Conversa**

**Sessão:** {self.session_id or 'Nova'}
**Mensagens trocadas:** {len(self.conversation_history)}
**Mensagens do usuário:** {len(user_messages)}
**Respostas do assistente:** {len(assistant_messages)}

**Última mensagem do assistente:**
{assistant_messages[-1]['message'] if assistant_messages else 'N/A'}
"""
        return summary

# Exemplo de uso
def example_usage():
    """Exemplo de como usar o cliente"""
    print("🚀 Exemplo de uso do Cliente ReclamAI")
    print("=" * 50)
    
    # Cria cliente
    client = ReclamAIClient()
    
    # Autentica
    if not client.authenticate("usuario_teste"):
        return
    
    # Simula conversa
    messages = [
        "Olá, preciso de ajuda com um problema",
        "Tenho uma cobrança indevida da empresa XYZ",
        "Meu nome é Maria Silva",
        "O valor é R$ 200,00"
    ]
    
    for message in messages:
        print(f"\n👤 Usuário: {message}")
        
        response = client.send_message(message)
        
        if "error" in response:
            print(f"❌ Erro: {response['error']}")
            break
        
        print(f"🤖 Assistente: {response['message']}")
        print(f"📊 Status: {response['status']}")
        
        if response.get('needs_input'):
            print("⏳ Aguardando mais informações...")
        else:
            print("✅ Processando...")
    
    # Mostra resumo
    print("\n" + client.get_conversation_summary())
    
    # Mostra informações da sessão
    session_info = client.get_session_info()
    if session_info:
        print(f"\n📊 Dados do caso: {len(session_info.get('case_data', {}))} campos")

if __name__ == "__main__":
    example_usage()
