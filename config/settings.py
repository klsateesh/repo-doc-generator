from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Ollama Configuration
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    ollama_embedding_model: str = "nomic-embed-text"
    temperature: float = 0.7
    max_tokens: int = 4000
    
    # GitHub Configuration (optional for public repos)
    github_token: Optional[str] = None
    
    # Confluence Configuration (optional)
    confluence_url: Optional[str] = None
    confluence_user: Optional[str] = None
    confluence_api_token: Optional[str] = None
    confluence_space: str = "DOC"
    
    # PostgreSQL Configuration
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "repo_docs"
    postgres_user: str = "postgres"
    postgres_password: Optional[str] = "postgres"
    
    # Application Settings
    chunk_size: int = 1000
    chunk_overlap: int = 200
    max_repo_size_mb: int = 500
    clone_timeout: int = 300
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "app.log"
    
    # API Settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    @property
    def database_url(self) -> str:
        """Get PostgreSQL connection URL."""
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
