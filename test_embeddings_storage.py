#!/usr/bin/env python3
"""Test embedding storage with synthetic Python code."""
import asyncio
import sys
import os
from io import TextIOWrapper
from pathlib import Path

# Fix Windows encoding
if sys.platform == 'win32':
    sys.stdout = TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.services.rag_service import RAGService
from src.models.schemas import CodeChunk
from config import get_settings

# Sample Python code for testing
SAMPLE_CODE_FILES = {
    "main.py": '''#!/usr/bin/env python3
"""Main application entry point."""

def main():
    """Run the main application."""
    print("Hello, World!")
    process_data()

def process_data():
    """Process application data."""
    data = fetch_from_api()
    return analyze(data)

def fetch_from_api():
    """Fetch data from external API."""
    import requests
    response = requests.get("https://api.example.com/data")
    return response.json()

def analyze(data):
    """Analyze the fetched data."""
    return {
        "count": len(data),
        "summary": "Analysis complete"
    }

if __name__ == "__main__":
    main()
''',
    "utils.py": '''"""Utility functions."""

def authenticate(username, password):
    """Authenticate user credentials."""
    # This is a sample authentication function
    if not username or not password:
        raise ValueError("Username and password required")
    
    # Validate format
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters")
    
    return True

def configure_logging(level="INFO"):
    """Configure application logging."""
    import logging
    logging.basicConfig(level=level)
    return logging.getLogger(__name__)

def serialize_object(obj):
    """Serialize Python object to JSON."""
    import json
    return json.dumps(obj, default=str)
''',
}

async def test_embedding_storage():
    """Test embedding storage with synthetic code."""
    print("=" * 70)
    print("Testing Embedding Storage with Synthetic Python Code")
    print("=" * 70)
    
    settings = get_settings()
    rag_service = RAGService()
    
    try:
        # Initialize RAG service
        print("\n[1] Initializing RAG service...")
        await rag_service.initialize()
        print("[OK] RAG service initialized")
        
        # Create test repository in database
        print("\n[2] Creating test repository...")
        async with rag_service.pool.acquire() as conn:
            repo_id = await conn.fetchval(
                """
                INSERT INTO repositories (
                    repo_url, repo_name, repo_owner, description, status
                )
                VALUES ($1, $2, $3, $4, $5)
                ON CONFLICT (repo_url) DO UPDATE SET status = 'processing'
                RETURNING id
                """,
                "https://github.com/test/embedding-test",
                "embedding-test",
                "test-user",
                "Test repository for embedding storage",
                "processing"
            )
        print(f"[OK] Test repository created with ID: {repo_id}")
        
        # Generate embeddings and store chunks
        print("\n[3] Generating embeddings and storing chunks...")
        
        total_stored = 0
        for file_path, code_content in SAMPLE_CODE_FILES.items():
            print(f"    Processing {file_path}...")
            
            # Create chunks (split by functions for demo)
            chunks = []
            chunk_index = 0
            
            # For simplicity, treat each function as a chunk
            for line_num, line in enumerate(code_content.split('\n'), 1):
                if line.strip().startswith('def '):
                    chunk_index += 1
            
            # Create a single chunk for the whole file for this demo
            chunks.append({
                'file_path': file_path,
                'chunk_index': 0,
                'content': code_content,
                'language': 'python',
                'start_line': 1,
                'metadata': {'file': file_path, 'lines': len(code_content.split('\n'))}
            })
            
            # Store chunks
            stored = await rag_service.store_chunks(repo_id, chunks)
            total_stored += stored
            print(f"    [{stored} chunks stored]")
        
        print(f"\n[OK] Total chunks stored: {total_stored}")
        
        # Verify chunks in database
        print("\n[4] Verifying stored chunks...")
        async with rag_service.pool.acquire() as conn:
            chunk_count = await conn.fetchval(
                "SELECT COUNT(*) FROM code_chunks WHERE repository_id = $1",
                repo_id
            )
            
            # Get all chunks
            chunks = await conn.fetch(
                """
                SELECT id, file_path, content, language, 
                       embedding::text as embedding_text
                FROM code_chunks
                WHERE repository_id = $1
                ORDER BY file_path, chunk_index
                """,
                repo_id
            )
        
        print(f"[OK] Retrieved {chunk_count} chunks from database")
        
        for i, chunk in enumerate(chunks, 1):
            embedding_text = chunk['embedding_text']
            is_valid = embedding_text and embedding_text.startswith('[')
            status = "OK" if is_valid else "ERROR"
            
            # Parse embedding to verify dimensions
            if is_valid:
                embedding = eval(embedding_text)  # Safe here since we created it
                dims = len(embedding) if isinstance(embedding, (list, tuple)) else 0
                print(f"    [{status}] Chunk {i}: {chunk['file_path']} ({dims} dims)")
            else:
                print(f"    [{status}] Chunk {i}: {chunk['file_path']} (invalid format)")
        
        # Test semantic search
        if chunk_count > 0:
            print("\n[5] Testing semantic search...")
            search_queries = [
                "authenticate user password",
                "process data API",
                "configure logging JSON serialize"
            ]
            
            for query in search_queries:
                results = await rag_service.semantic_search(
                    repo_id,
                    query,
                    top_k=2
                )
                print(f"    Query: '{query}'")
                for result in results:
                    print(f"      - {result.file_path} (score: {result.similarity_score:.3f})")
        
        # Cleanup
        print("\n[6] Cleaning up...")
        await rag_service.pool.close()
        print("[OK] Connection closed")
        
        print("\n" + "=" * 70)
        print("SUCCESS: Embedding storage test completed!")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(test_embedding_storage())
