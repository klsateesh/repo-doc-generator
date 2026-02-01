# Installation Guide - Fixed Dependencies

## Issue Resolved

The `tree-sitter-languages==1.10.2` package was causing installation failures. This has been fixed in the updated `requirements.txt`.

## Installation Options

### Option 1: Full Installation (Recommended)

Install all dependencies including testing and development tools:

```bash
pip install -r requirements.txt
```

### Option 2: Minimal Installation (Core Only)

Install only the core dependencies needed to run the application:

```bash
pip install -r requirements-minimal.txt
```

## Step-by-Step Installation

### 1. Prerequisites

**Python Requirements:**
- Python 3.10 or higher
- pip (latest version recommended)

**System Requirements:**
- Git (for cloning repositories)
- Ollama installed and running
- PostgreSQL with pgvector extension

### 2. Create Virtual Environment (Recommended)

**Windows:**
```powershell
# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\activate
```

**Linux/macOS:**
```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate
```

### 3. Upgrade pip

```bash
pip install --upgrade pip setuptools wheel
```

### 4. Install Dependencies

**Full installation:**
```bash
pip install -r requirements.txt
```

**Or minimal installation:**
```bash
pip install -r requirements-minimal.txt
```

### 5. Install Ollama and Models

**Windows:**
```powershell
# Run the setup script
.\setup_ollama.ps1
```

**Linux/macOS:**
```bash
# Make executable
chmod +x setup_ollama.sh

# Run setup script
./setup_ollama.sh
```

**Or manually:**
```bash
# Install Ollama (if not already installed)
# Visit: https://ollama.ai/download

# Pull required models
ollama pull llama3.1:8b
ollama pull nomic-embed-text
```

### 6. Configure Environment Variables

```bash
# Copy example file
cp .env.example .env

# Edit .env file with your settings
# nano .env  (Linux/macOS)
# notepad .env  (Windows)
```

**Required variables:**
```bash
# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b
OLLAMA_EMBEDDING_MODEL=nomic-embed-text

# GitHub Token (required for private repos, optional for public)
GITHUB_TOKEN=your_github_token_here

# Confluence (optional - only if publishing to Confluence)
CONFLUENCE_URL=https://your-domain.atlassian.net
CONFLUENCE_USER=your-email@example.com
CONFLUENCE_API_TOKEN=your_api_token
CONFLUENCE_SPACE=DOC

# PostgreSQL
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=repo_docs
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
```

### 7. Start PostgreSQL with pgvector

**Using Docker (Recommended):**
```bash
docker-compose up -d postgres
```

**Or install PostgreSQL with pgvector manually:**
- Install PostgreSQL
- Install pgvector extension
- Create database: `createdb repo_docs`

### 8. Verify Installation

**Test Python packages:**
```bash
python -c "import langchain, ollama, fastapi; print('All packages imported successfully!')"
```

**Test Ollama connection:**
```bash
curl http://localhost:11434/api/tags
```

**Test database connection:**
```bash
python -c "import asyncpg; print('Database driver OK')"
```

## Common Installation Issues

### Issue 1: `tree-sitter-languages` not found

**Solution:** Already fixed in updated requirements.txt. Just use:
```bash
pip install -r requirements.txt
```

### Issue 2: `psycopg2-binary` compilation errors

**Solution:** Install binary version:
```bash
pip install psycopg2-binary --no-cache-dir
```

### Issue 3: `langchain-ollama` not found

**Solution:** Make sure you have the latest pip:
```bash
pip install --upgrade pip
pip install langchain-ollama
```

### Issue 4: Version conflicts with pydantic

**Solution:** Install pydantic v2 explicitly:
```bash
pip install "pydantic>=2.0.0"
pip install -r requirements.txt
```

### Issue 5: uvicorn installation issues

**Solution:** Install uvicorn with standard extras:
```bash
pip install "uvicorn[standard]"
```

### Issue 6: asyncpg build errors on Windows

**Solution:** Install pre-built wheel:
```bash
pip install asyncpg --only-binary :all:
```

## Platform-Specific Notes

### Windows

1. **Microsoft Visual C++ required** for some packages:
   - Download: https://visualstudio.microsoft.com/visual-cpp-build-tools/
   - Or install pre-built wheels

2. **Long path support:**
   - Enable in Windows settings if you encounter path length issues

3. **PowerShell execution policy:**
   ```powershell
   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
   ```

### Linux

1. **System dependencies:**
   ```bash
   # Ubuntu/Debian
   sudo apt-get update
   sudo apt-get install -y python3-dev libpq-dev git

   # Fedora/RHEL
   sudo dnf install -y python3-devel postgresql-devel git
   ```

2. **PostgreSQL pgvector:**
   ```bash
   # Ubuntu/Debian
   sudo apt-get install postgresql-14-pgvector
   ```

### macOS

1. **Homebrew packages:**
   ```bash
   brew install postgresql@14
   brew install git
   ```

2. **Xcode Command Line Tools:**
   ```bash
   xcode-select --install
   ```

## Dependency Overview

### Core Dependencies
- **langchain** - LLM framework
- **langchain-ollama** - Ollama integration for LangChain
- **ollama** - Ollama Python client
- **asyncpg** - Async PostgreSQL driver
- **pgvector** - Vector similarity search
- **PyGithub** - GitHub API client
- **gitpython** - Git operations
- **fastapi** - Web framework
- **uvicorn** - ASGI server

### Optional Dependencies
- **pytest** - Testing framework
- **black** - Code formatter
- **mypy** - Type checker
- **flake8** - Linter

## Verifying the Installation

Run this script to verify everything is installed correctly:

```python
# verify_install.py
import sys

print("Checking installations...")

packages = {
    'langchain': 'LangChain',
    'langchain_ollama': 'LangChain-Ollama',
    'ollama': 'Ollama Client',
    'fastapi': 'FastAPI',
    'asyncpg': 'AsyncPG',
    'github': 'PyGithub',
    'git': 'GitPython',
    'pydantic': 'Pydantic',
}

failed = []
for module, name in packages.items():
    try:
        __import__(module)
        print(f"✓ {name}")
    except ImportError:
        print(f"✗ {name}")
        failed.append(name)

if failed:
    print(f"\nFailed to import: {', '.join(failed)}")
    print("Run: pip install -r requirements.txt")
    sys.exit(1)
else:
    print("\n✓ All packages installed successfully!")
    sys.exit(0)
```

Run verification:
```bash
python verify_install.py
```

## Next Steps After Installation

1. **Configure environment variables** in `.env`
2. **Start Ollama service**: `ollama serve`
3. **Start PostgreSQL**: `docker-compose up -d postgres`
4. **Test the application**:
   ```bash
   python -m src.main --help
   ```
5. **Start API server** (optional):
   ```bash
   uvicorn src.api:app --reload
   ```

## Getting Help

If you encounter issues:

1. Check the error message carefully
2. Verify Python version: `python --version` (must be 3.10+)
3. Verify pip version: `pip --version`
4. Try installing packages individually to identify the problem
5. Check the [GitHub Issues](https://github.com/ollama/ollama/issues) for Ollama
6. Check the [LangChain Documentation](https://python.langchain.com)

## Clean Installation

If you need to start fresh:

```bash
# Deactivate virtual environment
deactivate

# Remove virtual environment
rm -rf venv  # Linux/macOS
# or
Remove-Item -Recurse -Force venv  # Windows

# Create new virtual environment
python -m venv venv

# Activate and reinstall
source venv/bin/activate  # Linux/macOS
# or
.\venv\Scripts\activate  # Windows

pip install --upgrade pip
pip install -r requirements.txt
```

---

**Last Updated:** January 2026  
**Python Version:** 3.10+  
**Ollama Version:** 0.2.0+
