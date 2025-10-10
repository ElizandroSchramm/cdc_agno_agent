#!/usr/bin/env python3
"""
Cliente Python simples para consumir a ReclamAI API
Exemplo de como integrar com a API REST
"""

import asyncio
import httpx
import json
from typing import Dict, Any, Optional

class ReclamAIClient:
    """Cliente Python para a ReclamAI API"""
    
    def __init__(self, base_url: str = "http://localhost:8000", username: str = "user", password: str = "user123"):
        self.base_url = base_url.rstrip('/')
        self.username = username
        self.password = password
        self.token: Optional[str] = None
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def authenticate(self) -> bool:
        """Autentica na API e obtém token"""
        try:
            response = await self.client.post(
                f"{self.base_url}/auth/token",
                json={
                    "username": self.username,
                    "password": self.password
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                self.token = data["access_token"]
                print(f"✅ Autenticado como {self.username}")
                return True
            else:
                print(f"❌ Erro na autenticação: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Erro ao autenticar: {e}")
            return False
    
    def _get_headers(self) -> Dict[str, str]:
        """Retorna headers com token de autenticação"""
        if not self.token:
            raise ValueError("Token não encontrado. Faça login primeiro.")
        return {"Authorization": f"Bearer {self.token}"}
    
    async def process_case(self, user_input: str, user_id: str = "demo_user", consent_given: bool = False) -> Dict[str, Any]:
        """Processa um caso de consumidor"""
        if not self.token:
            await self.authenticate()
        
        try:
            response = await self.client.post(
                f"{self.base_url}/cases/process",
                headers=self._get_headers(),
                json={
                    "user_input": user_input,
                    "user_id": user_id,
                    "consent_given": consent_given
                }
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"❌ Erro ao processar caso: {response.status_code}")
                return {"error": f"Erro {response.status_code}"}
                
        except Exception as e:
            print(f"❌ Erro ao processar caso: {e}")
            return {"error": str(e)}
    
    async def give_consent(self, case_id: str, consent: bool) -> Dict[str, Any]:
        """Confirma consentimento para um caso"""
        if not self.token:
            await self.authenticate()
        
        try:
            response = await self.client.post(
                f"{self.base_url}/cases/{case_id}/consent",
                headers=self._get_headers(),
                json={
                    "case_id": case_id,
                    "consent": consent
                }
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"❌ Erro ao confirmar consentimento: {response.status_code}")
                return {"error": f"Erro {response.status_code}"}
                
        except Exception as e:
            print(f"❌ Erro ao confirmar consentimento: {e}")
            return {"error": str(e)}
    
    async def get_case(self, case_id: str) -> Dict[str, Any]:
        """Obtém um caso específico"""
        if not self.token:
            await self.authenticate()
        
        try:
            response = await self.client.get(
                f"{self.base_url}/cases/{case_id}",
                headers=self._get_headers()
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"❌ Erro ao obter caso: {response.status_code}")
                return {"error": f"Erro {response.status_code}"}
                
        except Exception as e:
            print(f"❌ Erro ao obter caso: {e}")
            return {"error": str(e)}
    
    async def list_cases(self, limit: int = 10, offset: int = 0) -> Dict[str, Any]:
        """Lista casos do usuário"""
        if not self.token:
            await self.authenticate()
        
        try:
            response = await self.client.get(
                f"{self.base_url}/cases",
                headers=self._get_headers(),
                params={"limit": limit, "offset": offset}
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"❌ Erro ao listar casos: {response.status_code}")
                return {"error": f"Erro {response.status_code}"}
                
        except Exception as e:
            print(f"❌ Erro ao listar casos: {e}")
            return {"error": str(e)}
    
    async def get_health(self) -> Dict[str, Any]:
        """Obtém status de saúde da API"""
        try:
            response = await self.client.get(f"{self.base_url}/health")
            
            if response.status_code == 200:
                return response.json()
            else:
                return {"error": f"Erro {response.status_code}"}
                
        except Exception as e:
            return {"error": str(e)}
    
    async def close(self):
        """Fecha o cliente"""
        await self.client.aclose()

async def demo():
    """Demonstração do uso do cliente"""
    print("🚀 Demonstração do Cliente ReclamAI API")
    print("=" * 50)
    
    # Cria cliente
    client = ReclamAIClient()
    
    try:
        # 1. Verifica saúde da API
        print("\n1️⃣ Verificando saúde da API...")
        health = await client.get_health()
        if "error" not in health:
            print(f"✅ API Status: {health['status']}")
            print(f"📊 Agentes ativos: {sum(1 for v in health['agents_status'].values() if v == 'active')}")
        else:
            print(f"❌ API indisponível: {health['error']}")
            return
        
        # 2. Autentica
        print("\n2️⃣ Autenticando...")
        if not await client.authenticate():
            print("❌ Falha na autenticação")
            return
        
        # 3. Processa caso sem consentimento
        print("\n3️⃣ Processando caso (sem consentimento)...")
        case_input = """
        Olá, estou com um problema com a empresa XYZ Telecom. 
        Eles estão cobrando uma taxa de R$ 50,00 que não foi contratada.
        O problema começou em janeiro de 2024 e já tentei resolver pelo SAC sem sucesso.
        Tenho os comprovantes de pagamento e contrato.
        """
        
        result = await client.process_case(case_input, "demo_user", False)
        
        if "error" not in result:
            print(f"✅ Caso criado: {result['case_id']}")
            print(f"📝 Status: {result['status']}")
            print(f"💬 Mensagem: {result['message']}")
            
            case_id = result['case_id']
            
            # 4. Confirma consentimento
            print("\n4️⃣ Confirmando consentimento...")
            consent_result = await client.give_consent(case_id, True)
            
            if "error" not in consent_result:
                print(f"✅ Consentimento confirmado")
                print(f"📊 Status final: {consent_result['status']}")
                print(f"💬 Resultado: {consent_result['message']}")
                
                # Mostra próximos passos
                if "next_steps" in consent_result:
                    print("\n📋 Próximos passos:")
                    for step in consent_result["next_steps"]:
                        print(f"  • {step}")
                
                # Mostra recomendações
                if "recommendations" in consent_result:
                    print("\n💡 Recomendações:")
                    for rec in consent_result["recommendations"]:
                        print(f"  • {rec}")
                
                # Mostra mensagens geradas se disponível
                if "data" in consent_result and "mensagens_geradas" in consent_result["data"]:
                    print("\n📨 Mensagens geradas:")
                    messages = consent_result["data"]["mensagens_geradas"]
                    for msg_type, content in messages.items():
                        print(f"\n{msg_type.replace('_', ' ').title()}:")
                        print(f"  {content[:200]}..." if len(content) > 200 else f"  {content}")
            
            else:
                print(f"❌ Erro ao confirmar consentimento: {consent_result['error']}")
        
        else:
            print(f"❌ Erro ao processar caso: {result['error']}")
        
        # 5. Lista casos
        print("\n5️⃣ Listando casos...")
        cases = await client.list_cases(limit=5)
        
        if "error" not in cases:
            print(f"📋 Total de casos: {len(cases)}")
            for case in cases[:3]:  # Mostra apenas os 3 primeiros
                print(f"  • {case['case_id']} - {case['status']}")
        else:
            print(f"❌ Erro ao listar casos: {cases['error']}")
    
    except Exception as e:
        print(f"❌ Erro na demonstração: {e}")
    
    finally:
        await client.close()
        print("\n✅ Demonstração concluída!")

async def interactive_demo():
    """Demonstração interativa"""
    print("🎮 Modo Interativo - ReclamAI API")
    print("=" * 40)
    
    client = ReclamAIClient()
    
    try:
        # Verifica API
        health = await client.get_health()
        if "error" in health:
            print(f"❌ API indisponível: {health['error']}")
            return
        
        # Autentica
        if not await client.authenticate():
            print("❌ Falha na autenticação")
            return
        
        print("\n✅ Conectado à API!")
        print("Digite 'sair' para encerrar\n")
        
        while True:
            # Solicita input do usuário
            user_input = input("📝 Descreva seu problema de consumo: ").strip()
            
            if user_input.lower() in ['sair', 'exit', 'quit']:
                break
            
            if len(user_input) < 10:
                print("❌ Por favor, descreva com mais detalhes (mínimo 10 caracteres)")
                continue
            
            # Processa caso
            print("🔄 Processando...")
            result = await client.process_case(user_input, "interactive_user", False)
            
            if "error" not in result:
                print(f"\n✅ Caso: {result['case_id']}")
                print(f"📊 Status: {result['status']}")
                print(f"💬 {result['message']}")
                
                # Pergunta sobre consentimento
                consent = input("\n🔒 Autoriza o processamento dos seus dados? (s/n): ").strip().lower()
                
                if consent in ['s', 'sim', 'y', 'yes']:
                    print("🔄 Processando com consentimento...")
                    final_result = await client.give_consent(result['case_id'], True)
                    
                    if "error" not in final_result:
                        print(f"\n✅ Processamento concluído!")
                        print(f"📊 Status: {final_result['status']}")
                        
                        if "next_steps" in final_result:
                            print("\n📋 Próximos passos:")
                            for step in final_result["next_steps"]:
                                print(f"  • {step}")
                    else:
                        print(f"❌ Erro: {final_result['error']}")
                else:
                    print("❌ Consentimento recusado. Caso não processado.")
            else:
                print(f"❌ Erro: {result['error']}")
            
            print("\n" + "-" * 40)
    
    except KeyboardInterrupt:
        print("\n\n👋 Encerrando...")
    except Exception as e:
        print(f"❌ Erro: {e}")
    finally:
        await client.close()

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "interactive":
        asyncio.run(interactive_demo())
    else:
        asyncio.run(demo())
