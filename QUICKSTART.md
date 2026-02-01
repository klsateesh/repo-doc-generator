# GitHub Repository Documentation Generator - Quick Start

## Problem Fixed: ModuleNotFoundError

The `ModuleNotFoundError: No module named 'src'` has been resolved. 

### Solution

Use the `run.py` script instead of running `main.py` directly:

```bash
# CORRECT WAY:
python run.py <github-url>

# WRONG WAY (will cause ModuleNotFoundError):
python src/main.py <github-url>
python -m src.main <github-url>
```

## Usage

```bash
# Basic usage
python run.py https://github.com/user/repo

# With options
python run.py https://github.com/user/repo --skip-diagrams --output-dir ./output

# See all options
python run.py --help
```

## What Was Fixed

1. **Created `run.py`** - Startup script that properly sets Python path
2. **Fixed imports** - Changed `from src.config` to `from config.settings`
3. **Updated LangChain imports** - Changed to `langchain_core` for compatibility
4. **Added async support** - Using `asyncio.run(main())`

## Next Steps

1. Start PostgreSQL: `docker-compose up -d postgres`
2. Ensure Ollama is running: `ollama serve`  
3. Configure `.env` file with your settings
4. Run the application: `python run.py <repo-url>`

## Files Modified

- `run.py` - New startup script (USE THIS!)
- `src/__init__.py` - Added to make src a package
- `src/main.py` - Fixed import paths
- `src/agents/*.py` - Fixed LangChain imports
- `src/services/*.py` - Fixed config imports
- `src/models/schemas.py` - Added missing fields
- `docker/init.sql` - Updated vector dimensions for Ollama
