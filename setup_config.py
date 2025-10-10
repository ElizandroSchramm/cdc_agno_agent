#!/usr/bin/env python3
"""
Script de configuração para ReclamAI
Ajuda a configurar as chaves de API necessárias
"""

import os
import sys
from pathlib import Path

def create_env_file():
    """Cria arquivo .env baseado no env.development"""
    project_root = Path(__file__).parent
    env_dev_path = project_root / "env.development"
    env_path = project_root / ".env"
    
    if env_path.exists():
        print("✅ Arquivo .env já existe")
        return True
    
    if not env_dev_path.exists():
        print("❌ Arquivo env.development não encontrado")
        return False
    
    # Lê o arquivo de desenvolvimento
    with open(env_dev_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Cria o arquivo .env
    with open(env_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ Arquivo .env criado com sucesso!")
    return True

def check_api_keys():
    """Verifica se as chaves de API estão configuradas"""
    project_root = Path(__file__).parent
    env_path = project_root / ".env"
    
    if not env_path.exists():
        print("❌ Arquivo .env não encontrado. Execute: python setup_config.py")
        return False
    
    # Carrega variáveis do .env
    from dotenv import load_dotenv
    load_dotenv(env_path)
    
    openai_key = os.getenv("OPENAI_API_KEY", "")
    google_key = os.getenv("GOOGLE_API_KEY", "")
    
    issues = []
    
    if not openai_key or openai_key.startswith("sk-your-"):
        issues.append("OPENAI_API_KEY não configurada ou usando valor padrão")
    
    if not google_key or google_key.startswith("your-google-"):
        issues.append("GOOGLE_API_KEY não configurada ou usando valor padrão")
    
    if issues:
        print("❌ Problemas encontrados:")
        for issue in issues:
            print(f"   - {issue}")
        return False
    
    print("✅ Todas as chaves de API estão configuradas!")
    return True

def main():
    """Função principal"""
    print("🔧 Configuração do ReclamAI")
    print("=" * 40)
    
    # Verifica se o arquivo .env existe
    if not Path(".env").exists():
        print("📝 Criando arquivo .env...")
        if not create_env_file():
            sys.exit(1)
    
    # Verifica as chaves de API
    print("\n🔑 Verificando chaves de API...")
    if not check_api_keys():
        print("\n📋 Para resolver os problemas:")
        print("1. Edite o arquivo .env")
        print("2. Substitua as chaves de API pelos valores reais:")
        print("   - OPENAI_API_KEY: https://platform.openai.com/account/api-keys")
        print("   - GOOGLE_API_KEY: https://makersuite.google.com/app/apikey")
        print("3. Execute novamente: python setup_config.py")
        sys.exit(1)
    
    print("\n🎉 Configuração concluída com sucesso!")
    print("Você pode agora executar o sistema ReclamAI.")

if __name__ == "__main__":
    main()
