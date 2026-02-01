#!/usr/bin/env python3
"""Test end-to-end workflow with embedding storage."""
import asyncio
import sys
import os
import json
from pathlib import Path
from io import TextIOWrapper

# Fix Windows encoding
if sys.platform == 'win32':
    sys.stdout = TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.services.github_service import GitHubService
from src.services.rag_service import RAGService
from config import get_settings

async def test_workflow():
    """Test full workflow: clone, analyze, store embeddings."""
    print("=" * 70)
    print("Testing End-to-End Workflow: Clone -> Analyze -> Store Embeddings")
    print("=" * 70)
    
    settings = get_settings()
    github_service = GitHubService()
    rag_service = RAGService()
    
    try:
        # Step 1: Clone repository
        print("\n[1] Cloning repository...")
        test_repo_url = "https://github.com/octocat/Hello-World"
        repo_info = github_service.get_repo_info(test_repo_url)
        print(f"    Repository: {repo_info.repo_name}")
        print(f"    Owner: {repo_info.repo_owner}")
        
        repo_path = github_service.clone_repository(test_repo_url, repo_info.repo_name)
        print(f"[OK] Cloned to: {repo_path}")
        
        # Step 2: Analyze repository
        print("\n[2] Analyzing repository structure...")
        analysis = github_service.analyze_repository(repo_path)
        print(f"[OK] Analysis complete:")
        print(f"    Files: {analysis.file_count}")
        print(f"    Total lines: {analysis.total_lines}")
        print(f"    Languages: {dict(analysis.languages)}")
        
        # Step 3: Initialize RAG service and create repository in DB
        print("\n[3] Initializing RAG service...")
        await rag_service.initialize()
        print("[OK] RAG service initialized")
        
        # Step 4: Create repository entry in database
        print("\n[4] Creating repository entry in database...")
        async with rag_service.pool.acquire() as conn:
            repo_id = await conn.fetchval(
                """
                INSERT INTO repositories (
                    repo_url, repo_name, repo_owner, description,
                    primary_language, license, stars, forks, topics, status
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                ON CONFLICT (repo_url) DO UPDATE SET status = 'processing'
                RETURNING id
                """,
                test_repo_url,
                repo_info.repo_name,
                repo_info.repo_owner,
                repo_info.description,
                repo_info.primary_language,
                repo_info.license,
                repo_info.stars,
                repo_info.forks,
                repo_info.topics,
                "processing"
            )
        print(f"[OK] Repository created with ID: {repo_id}")
        
        # Step 5: Process repository and store chunks with embeddings
        print("\n[5] Processing repository and storing embeddings...")
        stats = await rag_service.process_repository(repo_id, str(repo_path))
        print("[OK] Processing complete:")
        print(f"    Files processed: {stats.get('files_processed', 0)}")
        print(f"    Files skipped: {stats.get('files_skipped', 0)}")
        print(f"    Chunks created: {stats.get('chunks_created', 0)}")
        print(f"    Chunks stored: {stats.get('chunks_stored', 0)}")
        
        # Step 6: Verify chunks in database
        print("\n[6] Verifying stored chunks...")
        async with rag_service.pool.acquire() as conn:
            chunk_count = await conn.fetchval(
                "SELECT COUNT(*) FROM code_chunks WHERE repository_id = $1",
                repo_id
            )
            
            # Get a sample chunk
            sample = await conn.fetchrow(
                """
                SELECT id, file_path, content, language,
                       embedding::text as embedding_text
                FROM code_chunks
                WHERE repository_id = $1
                LIMIT 1
                """,
                repo_id
            )
        
        print(f"[OK] Total chunks stored: {chunk_count}")
        if sample:
            print(f"    Sample chunk file: {sample['file_path']}")
            print(f"    Sample chunk language: {sample['language']}")
            # Check embedding format
            embedding_text = sample['embedding_text']
            if embedding_text and embedding_text.startswith('['):
                print(f"[OK] Embedding format is valid vector: {embedding_text[:50]}...")
            else:
                print(f"[ERROR] Unexpected embedding format: {embedding_text}")
        
        # Step 7: Test semantic search
        if chunk_count > 0:
            print("\n[7] Testing semantic search...")
            results = await rag_service.semantic_search(
                repo_id,
                "hello world function",
                top_k=3
            )
            print(f"[OK] Found {len(results)} search results:")
            for i, result in enumerate(results, 1):
                print(f"    [{i}] {result.file_path} (similarity: {result.similarity_score:.3f})")
        
        # Cleanup
        print("\n[8] Cleaning up...")
        github_service.cleanup_repository(repo_path)
        await rag_service.pool.close()
        print("[OK] Cleanup complete")
        
        print("\n" + "=" * 70)
        print("SUCCESS: End-to-end workflow test completed!")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(test_workflow())
