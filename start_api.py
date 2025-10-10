#!/usr/bin/env python3
"""
Script de inicialização da ReclamAI API
Configura e inicia o servidor FastAPI
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path

def check_dependencies():
    """Verifica se as dependências estão instaladas"""
    print("🔍 Verificando dependências...")
    
    required_packages = [
        "fastapi",
        "uvicorn",
        "jose",  # python-jose é importado como jose
        "passlib",
        "python-multipart",
        "pydantic-settings",
        "httpx"
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
            print(f"  ✅ {package}")
        except ImportError:
            missing_packages.append(package)
            print(f"  ❌ {package}")
    
    if missing_packages:
        print(f"\n❌ Pacotes faltando: {', '.join(missing_packages)}")
        print("Execute: pip install -r src/requirements.txt")
        return False
    
    print("✅ Todas as dependências estão instaladas!")
    return True

def check_environment():
    """Verifica configurações de ambiente"""
    print("\n🔍 Verificando configurações de ambiente...")
    
    # Verifica arquivo .env
    env_file = Path(".env")
    if not env_file.exists():
        print("⚠️  Arquivo .env não encontrado")
        print("   Copie config.env.example para .env e configure as variáveis")
        return False
    
    # Verifica variáveis essenciais
    from dotenv import load_dotenv
    load_dotenv()
    
    essential_vars = [
        "OPENAI_API_KEY",
        "GOOGLE_API_KEY"
    ]
    
    missing_vars = []
    for var in essential_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"⚠️  Variáveis de ambiente faltando: {', '.join(missing_vars)}")
        print("   Configure pelo menos uma API key no arquivo .env")
        return False
    
    print("✅ Configurações de ambiente OK!")
    return True

def create_directories():
    """Cria diretórios necessários"""
    print("\n📁 Criando diretórios...")
    
    directories = [
        "data/index",
        "data/processed", 
        "logs",
        "certs"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"  ✅ {directory}")

def start_server(host="0.0.0.0", port=8000, reload=True, workers=1):
    """Inicia o servidor FastAPI"""
    print(f"\n🚀 Iniciando ReclamAI API...")
    print(f"   Host: {host}")
    print(f"   Port: {port}")
    print(f"   Reload: {reload}")
    print(f"   Workers: {workers}")
    
    # Comando para iniciar o servidor
    cmd = [
        "uvicorn",
        "api:app",
        "--host", host,
        "--port", str(port),
        "--log-level", "info"
    ]
    
    if reload:
        cmd.append("--reload")
    
    if workers > 1:
        cmd.extend(["--workers", str(workers)])
    
    print(f"\n📡 Executando: {' '.join(cmd)}")
    print("=" * 50)
    
    try:
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        print("\n👋 Servidor encerrado pelo usuário")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Erro ao iniciar servidor: {e}")
        return False
    
    return True

def main():
    parser = argparse.ArgumentParser(description="Inicializar ReclamAI API")
    parser.add_argument("--host", default="0.0.0.0", help="Host do servidor")
    parser.add_argument("--port", type=int, default=8000, help="Porta do servidor")
    parser.add_argument("--no-reload", action="store_true", help="Desabilitar reload automático")
    parser.add_argument("--workers", type=int, default=1, help="Número de workers")
    parser.add_argument("--skip-checks", action="store_true", help="Pular verificações")
    
    args = parser.parse_args()
    
    print("🤖 ReclamAI API - Inicializador")
    print("=" * 40)
    
    if not args.skip_checks:
        # Verifica dependências
        if not check_dependencies():
            sys.exit(1)
        
        # Verifica ambiente
        if not check_environment():
            print("\n⚠️  Continuando mesmo com configurações incompletas...")
        
        # Cria diretórios
        create_directories()
    
    # Inicia servidor
    success = start_server(
        host=args.host,
        port=args.port,
        reload=not args.no_reload,
        workers=args.workers
    )
    
    if success:
        print("\n✅ Servidor iniciado com sucesso!")
        print(f"📖 Documentação: http://{args.host}:{args.port}/docs")
        print(f"🔍 Health Check: http://{args.host}:{args.port}/health")
    else:
        print("\n❌ Falha ao iniciar servidor")
        sys.exit(1)

if __name__ == "__main__":
    main()
