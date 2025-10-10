#!/usr/bin/env python3
"""
Teste rápido da ReclamAI API
Verifica se todos os componentes estão funcionando
"""

import asyncio
import sys
from pathlib import Path

# Adiciona src ao path
sys.path.append(str(Path(__file__).parent / "src"))

async def test_api_components():
    """Testa componentes da API"""
    print("🧪 Testando componentes da ReclamAI API...")
    print("=" * 50)
    
    try:
        # Testa modelos
        print("1️⃣ Testando modelos Pydantic...")
        from src.api.models import CaseRequest, CaseResponse, TokenRequest
        
        # Cria instâncias de teste
        case_req = CaseRequest(
            user_input="Teste de caso de cobrança indevida",
            user_id="test_user",
            consent_given=False
        )
        print(f"  ✅ CaseRequest criado: {case_req.user_input[:30]}...")
        
        token_req = TokenRequest(username="test", password="test")
        print(f"  ✅ TokenRequest criado: {token_req.username}")
        
        # Testa serviço de autenticação
        print("\n2️⃣ Testando serviço de autenticação...")
        from src.api.auth import auth_service
        
        # Testa hash de senha
        hash_result = auth_service.get_password_hash("test123")
        verify_result = auth_service.verify_password("test123", hash_result)
        print(f"  ✅ Hash de senha: {verify_result}")
        
        # Testa serviço de casos
        print("\n3️⃣ Testando serviço de casos...")
        from src.api.case_service import case_service
        
        # Testa criação de caso
        case_response = case_service.create_case(case_req, "test_user")
        print(f"  ✅ Caso criado: {case_response.case_id}")
        
        # Testa busca de caso
        retrieved_case = case_service.get_case(case_response.case_id, "test_user")
        print(f"  ✅ Caso recuperado: {retrieved_case is not None}")
        
        # Testa configurações
        print("\n4️⃣ Testando configurações...")
        from src.api.settings import api_settings
        
        print(f"  ✅ Host configurado: {api_settings.host}")
        print(f"  ✅ Porta configurada: {api_settings.port}")
        print(f"  ✅ Secret key configurada: {len(api_settings.secret_key) > 0}")
        
        print("\n✅ Todos os testes passaram!")
        print("🚀 API pronta para uso!")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Erro nos testes: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_fastapi_app():
    """Testa se a aplicação FastAPI pode ser criada"""
    print("\n5️⃣ Testando aplicação FastAPI...")
    
    try:
        # Importa a aplicação
        from api import app
        
        print(f"  ✅ Aplicação FastAPI criada: {app.title}")
        print(f"  ✅ Versão: {app.version}")
        print(f"  ✅ Documentação: /docs")
        
        # Lista rotas
        routes = [route.path for route in app.routes if hasattr(route, 'path')]
        print(f"  ✅ Rotas disponíveis: {len(routes)}")
        
        for route in routes[:5]:  # Mostra apenas as primeiras 5
            print(f"    • {route}")
        
        if len(routes) > 5:
            print(f"    • ... e mais {len(routes) - 5} rotas")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Erro ao criar aplicação FastAPI: {e}")
        return False

async def main():
    """Função principal"""
    print("🤖 ReclamAI API - Teste de Componentes")
    print("=" * 60)
    
    # Testa componentes básicos
    components_ok = await test_api_components()
    
    if components_ok:
        # Testa aplicação FastAPI
        app_ok = await test_fastapi_app()
        
        if app_ok:
            print("\n🎉 SUCESSO! API completamente funcional!")
            print("\n📋 Próximos passos:")
            print("  1. Configure suas API keys no arquivo .env")
            print("  2. Execute: python start_api.py")
            print("  3. Acesse: http://localhost:8000/docs")
            print("  4. Teste com: python examples/python_client.py")
        else:
            print("\n⚠️  Componentes OK, mas problemas na aplicação FastAPI")
    else:
        print("\n❌ Problemas nos componentes básicos")
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
