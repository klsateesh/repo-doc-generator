"""Data models and schemas for the application."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, HttpUrl


class RepositoryRequest(BaseModel):
    """Request model for repository documentation generation."""
    repo_url: HttpUrl
    confluence_space: Optional[str] = None
    include_diagrams: bool = True
    update_existing: bool = False


class RepositoryInfo(BaseModel):
    """Repository information model."""
    id: Optional[int] = None
    repo_url: str
    repo_name: str
    repo_owner: str
    name: Optional[str] = None  # Full repository name (used by agents)
    description: Optional[str] = None
    primary_language: Optional[str] = None
    language: Optional[str] = None  # Alias for primary_language (used by agents)
    license: Optional[str] = None
    topics: List[str] = []
    stars: int = 0
    forks: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    last_analyzed_at: Optional[datetime] = None
    confluence_page_id: Optional[str] = None
    status: str = "pending"
    
    def __init__(self, **data):
        """Initialize with automatic field mapping."""
        super().__init__(**data)
        # Auto-populate convenience fields
        if not self.name and self.repo_name:
            self.name = self.repo_name
        if not self.language and self.primary_language:
            self.language = self.primary_language


class CodeChunk(BaseModel):
    """Code chunk model for vector storage."""
    id: Optional[int] = None
    repository_id: int
    file_path: str
    chunk_index: int
    content: str
    content_type: Optional[str] = None
    language: Optional[str] = None
    start_line: Optional[int] = None
    embedding: Optional[List[float]] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime] = None


class Documentation(BaseModel):
    """Documentation model."""
    id: Optional[int] = None
    repository_id: int
    doc_type: str  # overview, architecture, api, setup, etc.
    title: str
    content: str
    confluence_page_id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class Diagram(BaseModel):
    """Diagram model."""
    id: Optional[int] = None
    repository_id: int
    diagram_type: str  # architecture, dataflow, sequence, etc.
    diagram_format: str  # mermaid, plantuml
    title: str
    content: str
    rendered_url: Optional[str] = None
    confluence_attachment_id: Optional[str] = None
    created_at: Optional[datetime] = None


class GenerationStatus(BaseModel):
    """Status of documentation generation."""
    repository_id: int
    repo_name: str
    status: str
    progress: int = Field(ge=0, le=100)
    current_step: str
    confluence_page_url: Optional[str] = None
    error: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None


class SearchResult(BaseModel):
    """Semantic search result."""
    chunk_id: Optional[int] = None  # Database chunk ID
    file_path: str
    chunk_index: int
    content: str
    language: Optional[str] = None  # Programming language
    start_line: Optional[int] = None  # Starting line number in file
    similarity_score: float
    metadata: Optional[Dict[str, Any]] = None


class AnalysisResult(BaseModel):
    """Repository analysis result."""
    repo_info: RepositoryInfo
    file_count: int
    total_lines: int
    languages: Dict[str, int]
    dependencies: List[str]
    file_structure: Dict[str, Any]
    entry_points: List[str]
