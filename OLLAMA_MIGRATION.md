# Ollama Migration Guide

## Overview
This guide covers the migration from OpenAI to Ollama for the GitHub Repository Documentation Generator. All AI-powered components now use Ollama instead of OpenAI's API.

## Changes Summary

### 1. Configuration Updates

#### `config/settings.py`
- **Removed**: OpenAI API key requirement
- **Added**: Ollama base URL configuration
- **Changed**: Model names updated to Ollama models
  - `ollama_base_url`: Default "http://localhost:11434"
  - `ollama_model`: Default "llama3.1:8b" (for text generation)
  - `ollama_embedding_model`: Default "nomic-embed-text" (for embeddings)

#### `.env.example`
Updated environment variables:
```bash
# Before (OpenAI)
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_MODEL=gpt-4-turbo-preview
OPENAI_EMBEDDING_MODEL=text-embedding-3-large

# After (Ollama)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
```

### 2. Dependencies

#### `requirements.txt`
- **Removed**: `openai`, `langchain-openai`
- **Added**: `ollama`, `langchain-ollama`, `asyncpg`

```txt
# Key changes
- openai==1.30.1
+ ollama==0.2.1
- langchain-openai==0.1.7
+ langchain-ollama==0.1.0
+ asyncpg==0.29.0  # Added for async PostgreSQL support
```

### 3. Service Updates

#### RAG Service (`src/services/rag_service.py`)
**Changes:**
- Replaced `AsyncOpenAI` client with `ollama.AsyncClient`
- Updated embedding generation to use Ollama API
- Changed embedding dimensions from 1536 (OpenAI) to 768 (nomic-embed-text)

```python
# Before
from openai import AsyncOpenAI
self.openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
self.embedding_dim = 1536

# After
import ollama
self.ollama_client = ollama.AsyncClient(host=settings.ollama_base_url)
self.embedding_dim = 768
```

**Embedding Generation:**
```python
# Before
response = await self.openai_client.embeddings.create(
    model=self.embedding_model,
    input=text[:8000]
)
return response.data[0].embedding

# After
response = await self.ollama_client.embeddings(
    model=self.embedding_model,
    prompt=text[:8000]
)
return response['embedding']
```

#### Documentation Agent (`src/agents/documentation_agent.py`)
**Changes:**
- Replaced `ChatOpenAI` with `ChatOllama`
- Removed API key requirement
- Added base_url configuration

```python
# Before
from langchain_openai import ChatOpenAI
self.llm = ChatOpenAI(
    model=settings.openai_model,
    temperature=0.3,
    api_key=settings.openai_api_key
)

# After
from langchain_ollama import ChatOllama
self.llm = ChatOllama(
    model=settings.ollama_model,
    temperature=0.3,
    base_url=settings.ollama_base_url
)
```

#### Architecture Agent (`src/agents/architecture_agent.py`)
Same changes as Documentation Agent - replaced `ChatOpenAI` with `ChatOllama`.

#### Diagram Agent (`src/agents/diagram_agent.py`)
- Same LLM client changes
- Fixed f-string syntax issues with curly braces in Mermaid examples
- Escaped braces in diagram templates: `{` → `{{`, `}` → `}}`

## Setup Instructions

### Prerequisites

1. **Install Ollama**
   ```bash
   # macOS/Linux
   curl https://ollama.ai/install.sh | sh
   
   # Windows
   # Download from https://ollama.ai/download/windows
   ```

2. **Pull Required Models**
   ```bash
   # Pull the LLM model for text generation
   ollama pull llama3.1:8b
   
   # Pull the embedding model
   ollama pull nomic-embed-text
   ```

3. **Verify Ollama is Running**
   ```bash
   # Check if Ollama is running
   curl http://localhost:11434/api/tags
   ```

### Installation

1. **Update Python Dependencies**
   ```bash
   cd repo-doc-generator
   pip install -r requirements.txt
   ```

2. **Update Environment Variables**
   Create or update `.env` file:
   ```bash
   cp .env.example .env
   # Edit .env and set:
   OLLAMA_BASE_URL=http://localhost:11434
   OLLAMA_MODEL=llama3.1:8b
   OLLAMA_EMBEDDING_MODEL=nomic-embed-text
   ```

3. **Start PostgreSQL with pgvector**
   ```bash
   docker-compose up -d postgres
   ```

### Usage

The usage remains the same as before:

**CLI:**
```bash
python -m src.main https://github.com/user/repo
```

**API:**
```bash
uvicorn src.api:app --reload --port 8000
```

## Model Recommendations

### For Text Generation (Documentation/Analysis):

1. **llama3.1:8b** (Default - Good balance)
   - Fast inference
   - Good quality documentation
   - Requires ~8GB RAM

2. **llama3.1:70b** (Better quality, slower)
   - Best quality output
   - Slower inference
   - Requires ~48GB RAM

3. **mistral:7b** (Alternative)
   - Fast and efficient
   - Good for technical documentation
   - Requires ~7GB RAM

### For Embeddings:

1. **nomic-embed-text** (Default - Recommended)
   - 768 dimensions
   - Optimized for semantic search
   - Good performance

2. **mxbai-embed-large** (Alternative)
   - 1024 dimensions
   - Better for complex code
   - Slightly slower

## Performance Comparison

### OpenAI vs Ollama

| Aspect | OpenAI | Ollama |
|--------|--------|--------|
| **Cost** | Pay per token ($$$) | Free (local) |
| **Speed** | Fast (API) | Varies (depends on hardware) |
| **Privacy** | Data sent to OpenAI | Fully local |
| **Quality** | Very high (GPT-4) | Good (depends on model) |
| **Dependencies** | Internet required | Runs offline |
| **Setup** | API key only | Install + model download |

### Embedding Dimensions

- **OpenAI (text-embedding-3-large)**: 1536 dimensions
- **Ollama (nomic-embed-text)**: 768 dimensions

**Impact:** 
- Smaller vector size = less storage, faster search
- Slightly different semantic similarity scores
- May need to rebuild existing embeddings

## Database Schema Update

The pgvector database schema remains the same, but if you have existing data with OpenAI embeddings (1536 dims), you'll need to:

1. **Clear existing embeddings:**
   ```sql
   TRUNCATE TABLE code_chunks CASCADE;
   ```

2. **Re-process repositories:**
   ```bash
   python -m src.main <repo-url>
   ```

## Troubleshooting

### Ollama Connection Issues

**Problem:** "Connection refused" or "Cannot connect to Ollama"

**Solution:**
```bash
# Check if Ollama is running
ollama list

# Start Ollama service
ollama serve

# Verify it's accessible
curl http://localhost:11434/api/tags
```

### Model Not Found

**Problem:** "Model 'llama3.1:8b' not found"

**Solution:**
```bash
# Pull the model
ollama pull llama3.1:8b

# Verify it's installed
ollama list
```

### Slow Generation

**Problem:** Documentation generation is very slow

**Solutions:**
1. Use a smaller model (e.g., `llama3.1:8b` instead of `70b`)
2. Upgrade hardware (more RAM, GPU if available)
3. Reduce `max_tokens` in settings
4. Use GPU acceleration if available

### Memory Issues

**Problem:** Out of memory errors

**Solutions:**
1. Switch to smaller model
2. Close other applications
3. Adjust `num_ctx` parameter in Ollama:
   ```bash
   # In .env
   OLLAMA_NUM_CTX=2048  # Default is 4096
   ```

## Advanced Configuration

### Custom Ollama Server

If running Ollama on a different machine:

```bash
# .env
OLLAMA_BASE_URL=http://192.168.1.100:11434
```

### Using Different Models

```bash
# .env
OLLAMA_MODEL=mistral:7b  # For faster generation
OLLAMA_EMBEDDING_MODEL=mxbai-embed-large  # For better embeddings
```

### GPU Acceleration

Ollama automatically uses GPU if available (NVIDIA, AMD, or Apple Silicon).

Verify GPU usage:
```bash
# Check Ollama is using GPU
ollama run llama3.1:8b "Hello"
# Look for GPU indicators in logs
```

## Migration Checklist

- [x] Update `config/settings.py` with Ollama configuration
- [x] Update `.env.example` file
- [x] Update `requirements.txt` dependencies
- [x] Update RAG service to use Ollama embeddings
- [x] Update Documentation Agent to use ChatOllama
- [x] Update Architecture Agent to use ChatOllama
- [x] Update Diagram Agent to use ChatOllama
- [ ] Install Ollama on target system
- [ ] Pull required models (llama3.1:8b, nomic-embed-text)
- [ ] Update environment variables in `.env`
- [ ] Reinstall Python dependencies
- [ ] Test embeddings generation
- [ ] Test documentation generation
- [ ] Test diagram generation

## Rollback Plan

If you need to rollback to OpenAI:

1. Restore previous versions of files:
   - `config/settings.py`
   - `.env.example`
   - `requirements.txt`
   - `src/services/rag_service.py`
   - `src/agents/*.py`

2. Reinstall dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Update `.env` with OpenAI credentials

## Support

For issues with:
- **Ollama**: https://github.com/ollama/ollama/issues
- **LangChain-Ollama**: https://python.langchain.com/docs/integrations/llms/ollama
- **This Application**: Check application logs in `repo_doc_generator.log`

## Benefits of Migration

1. **Zero API Costs**: No per-token charges
2. **Privacy**: All data stays local
3. **Offline Capability**: Works without internet
4. **Customization**: Can fine-tune models if needed
5. **No Rate Limits**: Generate unlimited documentation

## Potential Drawbacks

1. **Setup Complexity**: Requires local model installation
2. **Hardware Requirements**: Needs sufficient RAM/CPU
3. **Quality**: May not match GPT-4 for complex analysis
4. **Speed**: Depends on local hardware vs. OpenAI's infrastructure

---

**Last Updated**: January 2026  
**Ollama Version**: 0.2.1  
**LangChain-Ollama Version**: 0.1.0
