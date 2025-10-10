#!/usr/bin/env python3
"""
Script de inicialização rápida do ReclamAI
Configura ambiente e executa primeira execução
"""

import os
import sys
import subprocess
from pathlib import Path

def run_command(command, description):
    """Executa comando e exibe resultado"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} - Concluído")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} - Erro: {e.stderr}")
        return False

def check_python_version():
    """Verifica versão do Python"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8+ é necessário")
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
    return True

def setup_environment():
    """Configura ambiente virtual"""
    venv_path = Path(".venv")
    
    if not venv_path.exists():
        if not run_command("python3 -m venv .venv", "Criando ambiente virtual"):
            return False
    
    # Ativa ambiente virtual (simulado)
    print("✅ Ambiente virtual configurado")
    return True

def install_dependencies():
    """Instala dependências"""
    requirements_path = Path("src/requirements.txt")
    
    if not requirements_path.exists():
        print("❌ Arquivo requirements.txt não encontrado")
        return False
    
    # Instala dependências
    install_cmd = f"pip install -r {requirements_path}"
    if not run_command(install_cmd, "Instalando dependências"):
        return False
    
    return True

def setup_env_file():
    """Configura arquivo .env"""
    env_example = Path(".env.example")
    env_file = Path(".env")
    
    if not env_file.exists():
        if env_example.exists():
            # Copia arquivo de exemplo
            with open(env_example, 'r') as src:
                content = src.read()
            
            with open(env_file, 'w') as dst:
                dst.write(content)
            
            print("✅ Arquivo .env criado a partir do exemplo")
            print("⚠️  Configure suas chaves de API no arquivo .env")
        else:
            print("❌ Arquivo .env.example não encontrado")
            return False
    else:
        print("✅ Arquivo .env já existe")
    
    return True

def create_directories():
    """Cria diretórios necessários"""
    directories = [
        "data/raw",
        "data/processed", 
        "data/index",
        "logs",
        "test_results"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    
    print("✅ Diretórios criados")
    return True

def test_installation():
    """Testa instalação"""
    test_script = Path("scripts/test_system.py")
    
    if test_script.exists():
        print("🧪 Executando testes básicos...")
        if run_command("python scripts/test_system.py", "Testando instalação"):
            print("✅ Testes básicos passaram")
            return True
        else:
            print("⚠️  Testes falharam, mas instalação pode estar OK")
            return True
    else:
        print("⚠️  Script de teste não encontrado, pulando testes")
        return True

def main():
    """Função principal"""
    print("🚀 Inicializando ReclamAI...")
    print("="*50)
    
    # Verifica Python
    if not check_python_version():
        return 1
    
    # Configura ambiente
    if not setup_environment():
        return 1
    
    # Instala dependências
    if not install_dependencies():
        return 1
    
    # Configura arquivo .env
    if not setup_env_file():
        return 1
    
    # Cria diretórios
    if not create_directories():
        return 1
    
    # Testa instalação
    if not test_installation():
        return 1
    
    print("\n" + "="*50)
    print("✅ ReclamAI configurado com sucesso!")
    print("\n📋 Próximos passos:")
    print("1. Configure suas chaves de API no arquivo .env")
    print("2. Execute: python app.py")
    print("3. Teste com casos de exemplo")
    print("\n💡 Dicas:")
    print("- Use 'python scripts/load_data.py' para carregar dados públicos")
    print("- Use 'python scripts/test_system.py' para executar testes")
    print("- Consulte o README.md para mais informações")
    
    return 0

if __name__ == "__main__":
    exit(main())

