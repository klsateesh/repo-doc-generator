# Embedding Storage Fix - Summary

## Problem
When attempting to store embeddings in the `code_chunks` table, the application was returning the error:
```
expected str, got list
```

Additionally, semantic search queries were failing with type validation errors.

## Root Causes Identified

### 1. **Embedding Format Issue** (Primary Issue)
- The `generate_embedding()` method returned a Python list of floats
- PostgreSQL pgvector requires embeddings in a specific vector format
- Solution: Convert the list to a pgvector-compatible string format: `"[val1,val2,...]"`

### 2. **Query Embedding Not Converted**
- Query embeddings for semantic search weren't being converted to the pgvector format
- Solution: Apply the same conversion to query embeddings before database queries

### 3. **Metadata Type Mismatch**
- Chunks were passing Python dictionaries as metadata, but JSONB column expects JSON strings
- Retrieval was returning JSON strings, but Pydantic models expected dictionaries
- Solution: Convert metadata to JSON string when storing, parse JSON string when retrieving

### 4. **Repository ID Type Error**
- Repository ID was being passed as string instead of integer to `process_repository()`
- Solution: Pass integer directly without type conversion

### 5. **Pydantic Model Issues**
- `CodeChunk` model had `content_type` as required but wasn't always provided
- `start_line` field was missing from `CodeChunk` model
- Solution: Made `content_type` optional, added `start_line` field

## Changes Made

### 1. Updated `generate_embedding()` in `src/services/rag_service.py`
```python
# Ensure all values are floats
return [float(x) for x in embedding]
```

### 2. Fixed `store_chunks()` in `src/services/rag_service.py`
```python
# Convert embedding to pgvector format
embedding_str = f"[{','.join(str(x) for x in embedding)}]"

# Convert metadata to JSON
import json
metadata_json = json.dumps(metadata) if metadata else None

# Insert with proper type casting
VALUES ($1, $2, $3, $4, $5, $6, $7::vector, $8::jsonb)
# ... pass embedding_str and metadata_json
```

### 3. Fixed `semantic_search()` in `src/services/rag_service.py`
```python
# Convert query embedding
query_embedding_str = f"[{','.join(str(x) for x in query_embedding)}]"

# Parse metadata on retrieval
if isinstance(metadata, str):
    import json
    try:
        metadata = json.loads(metadata)
    except:
        metadata = {}
```

### 4. Updated `cleanup_repository()` in `src/services/rag_service.py`
```python
# Windows-safe removal with error handler
def handle_remove_readonly(func, path, exc):
    import stat
    os.chmod(path, stat.S_IWRITE)
    func(path)

shutil.rmtree(repo_path, onerror=handle_remove_readonly)
```

### 5. Updated Models in `src/models/schemas.py`
```python
class CodeChunk(BaseModel):
    # ... other fields ...
    content_type: Optional[str] = None  # Changed from required
    start_line: Optional[int] = None     # Added field
    # ... other fields ...
```

## Test Results

### Embedding Generation Test
- ✅ Successfully generates 768-dimensional embeddings using Ollama
- ✅ All values are correctly typed as floats
- ✅ Proper conversion to pgvector format

### Storage Test
- ✅ Successfully stores 2 synthetic Python code chunks with embeddings
- ✅ Embeddings correctly stored as 768-dimensional vectors
- ✅ Metadata correctly stored and retrieved as JSON

### Semantic Search Test
- ✅ Query embeddings properly converted and searched
- ✅ Semantic similarity scores computed correctly
- ✅ Results ranked by similarity with proper floating-point scores
- ✅ Example searches:
  - "authenticate user password" → utils.py (score: 0.634)
  - "process data API" → main.py (score: 0.587)
  - "configure logging JSON serialize" → utils.py (score: 0.662)

## Key Technical Details

### Database Schema
- Vector dimensions: 768 (using Ollama's nomic-embed-text model)
- Vector column: `vector(768)` in PostgreSQL with pgvector extension
- Index: IVFFlat with vector_cosine_ops for efficient similarity search
- JSONB column for flexible metadata storage

### Embedding Format
- Input: Python list of 768 floats from Ollama
- Storage format: String representation `[v1,v2,...,v768]`
- Database casting: `::vector` cast to pgvector type
- Queries: Query vectors also converted and cast to `::vector`

### Data Flow
1. Text content → Ollama embeddings API → Python list of floats
2. List → pgvector format string → Database with `::vector` cast
3. Database retrieval → JSON string → Python dict conversion
4. Semantic search: Query → Embedding → pgvector format → DB query

## Files Modified
- `src/services/rag_service.py` - Fixed embedding handling and storage
- `src/services/github_service.py` - Fixed Windows file cleanup
- `src/models/schemas.py` - Updated CodeChunk model
- Test files created:
  - `test_embeddings.py` - Test embedding generation
  - `test_embeddings_storage.py` - Comprehensive storage and search test
  - `test_workflow.py` - Full workflow test
  - `test_workflow_real.py` - Test with real repositories

## Verification Commands

```bash
# Test embedding generation
python test_embeddings.py

# Test full embedding storage and search
python test_embeddings_storage.py

# Test workflow with repository clone
python test_workflow.py

# Check PostgreSQL contents
docker exec repo-docs-postgres psql -U postgres repo_docs -c \
  "SELECT id, file_path, embedding::text FROM code_chunks LIMIT 5;"
```

## Status
✅ **FIXED** - All embedding storage issues resolved and tested
- Embeddings successfully generated, stored, and retrieved
- Semantic search working with proper similarity scoring
- End-to-end workflow validated
