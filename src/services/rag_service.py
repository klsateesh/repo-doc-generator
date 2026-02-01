"""
RAG (Retrieval-Augmented Generation) Service
Handles code chunking, embedding generation, and vector storage/retrieval using pgvector
"""

import os
import re
from typing import List, Dict, Any, Optional, Tuple
import asyncpg
import numpy as np
from pathlib import Path
import ollama
from config.settings import get_settings
settings = get_settings()
from src.models.schemas import CodeChunk, SearchResult
import logging

logger = logging.getLogger(__name__)


class RAGService:
    """Service for managing code embeddings and semantic search using pgvector"""
    
    def __init__(self):
        self.ollama_client = ollama.AsyncClient(host=settings.ollama_base_url)
        self.embedding_model = settings.ollama_embedding_model
        self.embedding_dim = 768  # nomic-embed-text dimension
        self.pool: Optional[asyncpg.Pool] = None
        
    async def initialize(self):
        """Initialize database connection pool"""
        self.pool = await asyncpg.create_pool(
            host=settings.postgres_host,
            port=settings.postgres_port,
            user=settings.postgres_user,
            password=settings.postgres_password,
            database=settings.postgres_db,
            min_size=2,
            max_size=10
        )
        logger.info("RAG Service initialized with database connection pool")
        
    async def close(self):
        """Close database connection pool"""
        if self.pool:
            await self.pool.close()
            logger.info("RAG Service connection pool closed")
    
    def chunk_code(
        self,
        file_path: str,
        content: str,
        chunk_size: int = 1000,
        overlap: int = 200
    ) -> List[Dict[str, Any]]:
        """
        Chunk code into smaller segments with overlap for better context preservation
        
        Args:
            file_path: Path to the file
            content: File content
            chunk_size: Maximum characters per chunk
            overlap: Overlap characters between chunks
            
        Returns:
            List of chunk dictionaries with metadata
        """
        chunks = []
        file_extension = Path(file_path).suffix
        
        # Detect language from extension
        language = self._detect_language(file_extension)
        
        # Try to split by function/class boundaries for better semantic chunks
        semantic_chunks = self._split_by_semantic_boundaries(content, language)
        
        # If semantic splitting didn't work or chunks are too large, fall back to character-based
        final_chunks = []
        for semantic_chunk in semantic_chunks:
            if len(semantic_chunk) <= chunk_size:
                final_chunks.append(semantic_chunk)
            else:
                # Split large semantic chunks with overlap
                for i in range(0, len(semantic_chunk), chunk_size - overlap):
                    final_chunks.append(semantic_chunk[i:i + chunk_size])
        
        # Create chunk metadata
        for idx, chunk_content in enumerate(final_chunks):
            if chunk_content.strip():  # Skip empty chunks
                chunks.append({
                    "file_path": file_path,
                    "content": chunk_content,
                    "chunk_index": idx,
                    "language": language,
                    "start_line": self._estimate_line_number(content, chunk_content),
                    "metadata": {
                        "file_extension": file_extension,
                        "chunk_size": len(chunk_content),
                        "total_chunks": len(final_chunks)
                    }
                })
        
        return chunks
    
    def _detect_language(self, file_extension: str) -> str:
        """Detect programming language from file extension"""
        language_map = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".jsx": "jsx",
            ".tsx": "tsx",
            ".java": "java",
            ".cpp": "cpp",
            ".c": "c",
            ".cs": "csharp",
            ".go": "go",
            ".rs": "rust",
            ".rb": "ruby",
            ".php": "php",
            ".swift": "swift",
            ".kt": "kotlin",
            ".scala": "scala",
            ".sh": "bash",
            ".yaml": "yaml",
            ".yml": "yaml",
            ".json": "json",
            ".xml": "xml",
            ".html": "html",
            ".css": "css",
            ".sql": "sql",
            ".md": "markdown",
        }
        return language_map.get(file_extension.lower(), "text")
    
    def _split_by_semantic_boundaries(self, content: str, language: str) -> List[str]:
        """
        Split code by semantic boundaries (functions, classes, etc.)
        Falls back to line-based splitting if no boundaries found
        """
        chunks = []
        
        # Patterns for different languages
        patterns = {
            "python": r"(?:^|\n)(?:def |class |async def )",
            "javascript": r"(?:^|\n)(?:function |class |const \w+ = (?:async )?(?:function|\()|export )",
            "typescript": r"(?:^|\n)(?:function |class |interface |type |const \w+ = (?:async )?(?:function|\()|export )",
            "java": r"(?:^|\n)(?:public |private |protected |static |final |abstract |class |interface |enum )",
            "go": r"(?:^|\n)(?:func |type |interface )",
            "rust": r"(?:^|\n)(?:fn |struct |enum |impl |trait )",
        }
        
        pattern = patterns.get(language)
        if pattern:
            # Split by semantic boundaries
            parts = re.split(pattern, content)
            if len(parts) > 1:
                # Reconstruct with separators
                separators = re.findall(pattern, content)
                for i, part in enumerate(parts[1:]):  # Skip first empty part
                    chunks.append(separators[i] + part)
                return chunks if chunks else [content]
        
        # Fallback: split by lines (every 50 lines)
        lines = content.split('\n')
        for i in range(0, len(lines), 50):
            chunk = '\n'.join(lines[i:i + 50])
            if chunk.strip():
                chunks.append(chunk)
        
        return chunks if chunks else [content]
    
    def _estimate_line_number(self, full_content: str, chunk_content: str) -> int:
        """Estimate the starting line number of a chunk in the full content"""
        try:
            index = full_content.index(chunk_content[:100])  # Use first 100 chars to find position
            return full_content[:index].count('\n') + 1
        except ValueError:
            return 1
    
    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding vector for text using Ollama API
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        try:
            response = await self.ollama_client.embeddings(
                model=self.embedding_model,
                prompt=text[:8000]  # Limit to avoid token limits
            )
            embedding = response['embedding']
            # Ensure it's a list of floats for pgvector
            return [float(x) for x in embedding]
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise
    
    async def store_chunks(
        self,
        repo_id: int,
        chunks: List[Dict[str, Any]]
    ) -> int:
        """
        Store code chunks with embeddings in pgvector database
        
        Args:
            repo_id: Repository ID
            chunks: List of chunk dictionaries
            
        Returns:
            Number of chunks stored
        """
        if not self.pool:
            raise RuntimeError("RAG Service not initialized. Call initialize() first.")
        
        stored_count = 0
        async with self.pool.acquire() as conn:
            for chunk in chunks:
                try:
                    # Generate embedding
                    embedding = await self.generate_embedding(chunk["content"])
                    
                    # Convert embedding list to pgvector format (array of floats)
                    # pgvector expects the embedding as a list, asyncpg will handle the conversion
                    embedding_str = f"[{','.join(str(x) for x in embedding)}]"
                    
                    # Convert metadata to JSON string for JSONB column
                    import json
                    metadata = chunk.get("metadata", {})
                    metadata_json = json.dumps(metadata) if metadata else None
                    
                    # Store in database
                    await conn.execute(
                        """
                        INSERT INTO code_chunks (
                            repository_id, 
                            file_path, 
                            chunk_index,
                            content, 
                            language, 
                            start_line, 
                            embedding, 
                            metadata
                        ) 
                        VALUES ($1, $2, $3, $4, $5, $6, $7::vector, $8::jsonb)
                        """,
                        repo_id,
                        chunk["file_path"],
                        chunk["chunk_index"],
                        chunk["content"],
                        chunk["language"],
                        chunk.get("start_line"),
                        embedding_str,
                        metadata_json
                    )
                    stored_count += 1
                    
                    if stored_count % 10 == 0:
                        logger.info(f"Stored {stored_count}/{len(chunks)} chunks")
                        
                except Exception as e:
                    logger.error(f"Error storing chunk {chunk.get('file_path')}: {e}")
                    continue
        
        logger.info(f"Successfully stored {stored_count} chunks for repository {repo_id}")
        return stored_count
    
    async def semantic_search(
        self,
        repo_id: int,
        query: str,
        top_k: int = 5,
        language_filter: Optional[str] = None
    ) -> List[SearchResult]:
        """
        Perform semantic search on code chunks using vector similarity
        
        Args:
            repo_id: Repository ID to search within
            query: Search query
            top_k: Number of results to return
            language_filter: Optional language filter
            
        Returns:
            List of search results with similarity scores
        """
        if not self.pool:
            raise RuntimeError("RAG Service not initialized. Call initialize() first.")
        
        # Generate query embedding
        query_embedding = await self.generate_embedding(query)
        # Convert to pgvector format string
        query_embedding_str = f"[{','.join(str(x) for x in query_embedding)}]"
        
        # Perform vector similarity search
        async with self.pool.acquire() as conn:
            if language_filter:
                rows = await conn.fetch(
                    """
                    SELECT 
                        id, file_path, content, chunk_index, language,
                        start_line, metadata,
                        1 - (embedding <=> $1::vector) as similarity
                    FROM code_chunks
                    WHERE repository_id = $2 AND language = $3
                    ORDER BY embedding <=> $1::vector
                    LIMIT $4
                    """,
                    query_embedding_str,
                    repo_id,
                    language_filter,
                    top_k
                )
            else:
                rows = await conn.fetch(
                    """
                    SELECT 
                        id, file_path, content, chunk_index, language,
                        start_line, metadata,
                        1 - (embedding <=> $1::vector) as similarity
                    FROM code_chunks
                    WHERE repository_id = $2
                    ORDER BY embedding <=> $1::vector
                    LIMIT $3
                    """,
                    query_embedding_str,
                    repo_id,
                    top_k
                )
        
        # Convert to SearchResult objects
        results = []
        for row in rows:
            # Parse metadata if it's a string (from JSONB)
            metadata = row["metadata"]
            if isinstance(metadata, str):
                import json
                try:
                    metadata = json.loads(metadata)
                except:
                    metadata = {}
            
            results.append(SearchResult(
                chunk_id=row["id"],
                file_path=row["file_path"],
                content=row["content"],
                chunk_index=row["chunk_index"],
                language=row["language"],
                start_line=row["start_line"],
                similarity_score=float(row["similarity"]),
                metadata=metadata
            ))
        
        logger.info(f"Found {len(results)} results for query: {query[:50]}...")
        return results
    
    async def get_file_chunks(self, repo_id: int, file_path: str) -> List[CodeChunk]:
        """
        Get all chunks for a specific file
        
        Args:
            repo_id: Repository ID
            file_path: File path
            
        Returns:
            List of code chunks
        """
        if not self.pool:
            raise RuntimeError("RAG Service not initialized. Call initialize() first.")
        
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id, file_path, content, chunk_index, language, start_line, metadata
                FROM code_chunks
                WHERE repository_id = $1 AND file_path = $2
                ORDER BY chunk_index
                """,
                repo_id,
                file_path
            )
        
        return [
            CodeChunk(
                id=row["id"],
                repository_id=repo_id,
                file_path=row["file_path"],
                content=row["content"],
                chunk_index=row["chunk_index"],
                language=row["language"],
                start_line=row["start_line"],
                metadata=row["metadata"]
            )
            for row in rows
        ]
    
    async def process_repository(
        self,
        repo_id: int,
        repo_path: str,
        file_patterns: List[str] = None
    ) -> Dict[str, Any]:
        """
        Process entire repository: chunk files and store embeddings
        
        Args:
            repo_id: Repository ID
            repo_path: Path to cloned repository
            file_patterns: File patterns to include (default: common code files)
            
        Returns:
            Processing statistics
        """
        if file_patterns is None:
            file_patterns = [
                "*.py", "*.js", "*.ts", "*.jsx", "*.tsx",
                "*.java", "*.go", "*.rs", "*.rb", "*.php",
                "*.cpp", "*.c", "*.cs", "*.swift", "*.kt"
            ]
        
        all_chunks = []
        processed_files = 0
        skipped_files = 0
        
        # Walk through repository
        repo_root = Path(repo_path)
        for pattern in file_patterns:
            for file_path in repo_root.rglob(pattern):
                # Skip common directories to ignore
                if any(part in file_path.parts for part in ['.git', 'node_modules', 'venv', '__pycache__', 'build', 'dist']):
                    continue
                
                try:
                    # Read file content
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    
                    # Skip empty or very small files
                    if len(content.strip()) < 50:
                        skipped_files += 1
                        continue
                    
                    # Chunk the file
                    relative_path = str(file_path.relative_to(repo_root))
                    chunks = self.chunk_code(relative_path, content)
                    all_chunks.extend(chunks)
                    processed_files += 1
                    
                    if processed_files % 10 == 0:
                        logger.info(f"Processed {processed_files} files, generated {len(all_chunks)} chunks")
                
                except Exception as e:
                    logger.error(f"Error processing file {file_path}: {e}")
                    skipped_files += 1
                    continue
        
        # Store all chunks with embeddings
        stored_count = await self.store_chunks(repo_id, all_chunks)
        
        return {
            "processed_files": processed_files,
            "skipped_files": skipped_files,
            "total_chunks": len(all_chunks),
            "stored_chunks": stored_count
        }
