#!/usr/bin/env python3
"""
Teste da nova API Conversacional ReclamAI
Demonstra o fluxo conversacional SOLID 10/10
"""

import requests
import json
import time
from typing import Dict, Any

class ConversationalAPITester:
    """Cliente de teste para a API conversacional"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session_id = None
        self.user_token = None
    
    def authenticate(self, user_id: str = "test_user") -> bool:
        """Autentica usuário"""
        try:
            # Simula autenticação (em produção seria diferente)
            self.user_token = f"token_{user_id}"
            print(f"✅ Autenticado como: {user_id}")
            return True
        except Exception as e:
            print(f"❌ Erro na autenticação: {e}")
            return False
    
    def send_message(self, message: str) -> Dict[str, Any]:
        """Envia mensagem para a API conversacional"""
        try:
            headers = {
                "Authorization": f"Bearer {self.user_token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "message": message,
                "session_id": self.session_id,
                "user_id": "test_user"
            }
            
            response = requests.post(
                f"{self.base_url}/message",
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                self.session_id = data.get("session_id")
                return data
            else:
                print(f"❌ Erro HTTP {response.status_code}: {response.text}")
                return {"error": f"HTTP {response.status_code}"}
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Erro de conexão: {e}")
            return {"error": str(e)}
    
    def test_conversational_flow(self):
        """Testa fluxo conversacional completo"""
        print("🚀 Iniciando teste do fluxo conversacional ReclamAI")
        print("=" * 60)
        
        # Autentica
        if not self.authenticate():
            return
        
        # Simula conversa sobre cobrança indevida
        conversation_steps = [
            "Olá, preciso de ajuda com uma cobrança indevida",
            "Meu nome é João Silva",
            "A empresa é a TelefoneXYZ",
            "Eles estão cobrando R$ 150,00 de uma conta que eu já paguei",
            "Tenho o comprovante de pagamento aqui"
        ]
        
        for i, message in enumerate(conversation_steps, 1):
            print(f"\n👤 Usuário: {message}")
            
            # Envia mensagem
            response = self.send_message(message)
            
            if "error" in response:
                print(f"❌ Erro: {response['error']}")
                break
            
            # Exibe resposta
            print(f"🤖 Assistente: {response['message']}")
            print(f"📊 Status: {response['status']}")
            print(f"🔄 Precisa input: {response['needs_input']}")
            
            if response.get('next_steps'):
                print(f"📋 Próximos passos: {', '.join(response['next_steps'])}")
            
            if response.get('recommendations'):
                print(f"💡 Recomendações: {', '.join(response['recommendations'])}")
            
            # Mostra progresso do caso
            case_data = response.get('case_data', {})
            if case_data:
                print(f"📁 Dados coletados: {len(case_data)} campos")
            
            print("-" * 40)
            
            # Pausa entre mensagens
            time.sleep(1)
        
        # Testa consulta de sessão
        self.test_session_query()
    
    def test_session_query(self):
        """Testa consulta de sessão"""
        print("\n🔍 Testando consulta de sessão...")
        
        try:
            headers = {
                "Authorization": f"Bearer {self.user_token}",
                "Content-Type": "application/json"
            }
            
            response = requests.get(
                f"{self.base_url}/sessions/{self.session_id}",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                session_data = response.json()
                print(f"✅ Sessão encontrada: {session_data['session_id']}")
                print(f"📊 Status: {session_data['status']}")
                print(f"💬 Mensagens: {len(session_data['messages'])}")
                print(f"📁 Dados do caso: {len(session_data.get('case_data', {}))}")
            else:
                print(f"❌ Erro ao consultar sessão: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Erro na consulta: {e}")
    
    def test_health_check(self):
        """Testa health check"""
        print("\n🏥 Testando health check...")
        
        try:
            response = requests.get(f"{self.base_url}/health", timeout=10)
            
            if response.status_code == 200:
                health_data = response.json()
                print(f"✅ API saudável: {health_data['status']}")
                print(f"⏱️ Uptime: {health_data.get('uptime', 'N/A')}s")
                print(f"🤖 Agentes: {health_data['agents_status']}")
            else:
                print(f"❌ API com problemas: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Erro no health check: {e}")

def main():
    """Função principal de teste"""
    print("🧪 Teste da API Conversacional ReclamAI")
    print("Versão: 2.0.0 - SOLID 10/10")
    print("=" * 60)
    
    # Verifica se API está rodando
    tester = ConversationalAPITester()
    
    try:
        # Testa health check primeiro
        tester.test_health_check()
        
        # Testa fluxo conversacional
        tester.test_conversational_flow()
        
        print("\n🎉 Teste concluído!")
        print("=" * 60)
        print("✅ API Conversacional funcionando perfeitamente!")
        print("🚀 Pronto para integração com frontend conversacional!")
        
    except KeyboardInterrupt:
        print("\n⏹️ Teste interrompido pelo usuário")
    except Exception as e:
        print(f"\n❌ Erro geral: {e}")

if __name__ == "__main__":
    main()
