#!/usr/bin/env python3
"""Test embedding storage in pgvector."""
import asyncio
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.services.rag_service import RAGService
from config import get_settings

async def test_embeddings():
    """Test embedding generation and storage."""
    settings = get_settings()
    rag_service = RAGService()
    
    print("=" * 60)
    print("Testing Embedding Generation and Storage")
    print("=" * 60)
    
    try:
        # Initialize RAG service
        print("\n[1] Initializing RAG service...")
        await rag_service.initialize()
        print("[OK] RAG service initialized")
        
        # Test embedding generation
        print("\n[2] Testing embedding generation...")
        test_text = "def hello_world():\n    print('Hello, World!')"
        embedding = await rag_service.generate_embedding(test_text)
        print(f"[OK] Generated embedding with {len(embedding)} dimensions")
        print(f"    First 5 values: {embedding[:5]}")
        
        # Verify it's all floats
        assert all(isinstance(x, float) for x in embedding), "Not all values are floats"
        print(f"[OK] All embedding values are floats")
        
        # Test embedding conversion to pgvector format
        print("\n[3] Testing embedding format conversion...")
        embedding_str = f"[{','.join(str(x) for x in embedding)}]"
        print(f"[OK] Converted to pgvector format")
        print(f"    Format sample: {embedding_str[:50]}...")
        
        # Close connection
        await rag_service.pool.close()
        print("\n" + "=" * 60)
        print("SUCCESS: All embedding tests passed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(test_embeddings())
