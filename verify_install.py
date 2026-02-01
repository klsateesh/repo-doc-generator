#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Installation Verification Script
Checks if all required packages are installed correctly
"""

import sys
import io

# Fix Windows console encoding issues
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def check_package(module_name, package_name):
    """Check if a package is installed"""
    try:
        __import__(module_name)
        print(f"[OK] {package_name:30}")
        return True
    except ImportError as e:
        print(f"[MISSING] {package_name:30}")
        return False

def main():
    print("="*60)
    print("GitHub Repo Documentation Generator")
    print("Installation Verification")
    print("="*60)
    print()
    
    # Check Python version
    print(f"Python version: {sys.version}")
    if sys.version_info < (3, 10):
        print("[ERROR] Python 3.10 or higher is required!")
        sys.exit(1)
    print("[OK] Python version OK")
    print()
    
    print("Checking core dependencies...")
    print("-"*60)
    
    packages = {
        # Core AI/LLM
        'langchain': 'LangChain',
        'langchain_ollama': 'LangChain-Ollama',
        'langchain_community': 'LangChain-Community',
        'ollama': 'Ollama Client',
        
        # Vector Database
        'asyncpg': 'AsyncPG',
        'pgvector': 'PGVector',
        
        # GitHub Integration
        'github': 'PyGithub',
        'git': 'GitPython',
        
        # Confluence
        'atlassian': 'Atlassian Python API',
        
        # Web Framework
        'fastapi': 'FastAPI',
        'uvicorn': 'Uvicorn',
        
        # Core Utilities
        'pydantic': 'Pydantic',
        'pydantic_settings': 'Pydantic Settings',
        'dotenv': 'Python-Dotenv',
        'requests': 'Requests',
        'aiohttp': 'AioHTTP',
        
        # Code Analysis
        'radon': 'Radon',
        'markdown2': 'Markdown2',
    }
    
    failed = []
    for module, name in packages.items():
        if not check_package(module, name):
            failed.append(name)
    
    print()
    print("="*60)
    
    if failed:
        print(f"✗ FAILED: {len(failed)} packages missing")
        print()
        print("Missing packages:")
        for pkg in failed:
            print(f"  - {pkg}")
        print()
        print("To install missing packages, run:")
        print("  pip install -r requirements.txt")
        print()
        sys.exit(1)
    else:
        print(f"✓ SUCCESS: All {len(packages)} core packages installed!")
        print()
        
        # Additional checks
        print("Additional checks:")
        print("-"*60)
        
        # Check Ollama connection
        try:
            import requests
            response = requests.get("http://localhost:11434/api/tags", timeout=2)
            if response.status_code == 200:
                print("[OK] Ollama service is running")
            else:
                print("[WARNING] Ollama service returned unexpected status")
        except Exception as e:
            print(f"[ERROR] Ollama service not accessible: {e}")
            print("  Start Ollama with: ollama serve")
        
        # Check for .env file
        import os
        if os.path.exists('.env'):
            print("[OK] .env file exists")
        else:
            print("[WARNING] .env file not found")
            print("  Copy .env.example to .env and configure it")
        
        print()
        print("="*60)
        print("Installation verified successfully!")
        print()
        print("Next steps:")
        print("1. Configure .env file with your settings")
        print("2. Start Ollama: ollama serve")
        print("3. Start PostgreSQL: docker-compose up -d postgres")
        print("4. Run the application: python -m src.main <repo-url>")
        print()
        sys.exit(0)

if __name__ == "__main__":
    main()
