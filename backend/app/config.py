"""Application configuration management."""
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings."""

    # Application
    APP_NAME: str = "Research Document Processing"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Server
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # Database
    DATABASE_URL: str = Field(
        default="sqlite:///./research_docs.db",
        description="Database connection string"
    )

    # Redis
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection string"
    )

    # Celery
    CELERY_BROKER_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Celery broker URL"
    )
    CELERY_RESULT_BACKEND: str = Field(
        default="redis://localhost:6379/1",
        description="Celery result backend URL"
    )
    CELERY_TASK_TIMEOUT: int = 3600  # 1 hour
    CELERY_MAX_RETRIES: int = 3

    # File Storage
    UPLOAD_DIR: str = "./data/uploads"
    MAX_FILE_SIZE: int = 500 * 1024 * 1024  # 500 MB

    # Vector Store
    VECTOR_STORE_PATH: str = "./data/vector_store"
    VECTOR_DIM: int = 384  # Dimension for all-MiniLM-L6-v2

    # Embeddings
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"  # or all-mpnet-base-v2
    EMBEDDING_PROVIDER: str = "local"  # or 'openai'
    EMBEDDING_BATCH_SIZE: int = 32
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    # LLM (for RAG)
    LLM_PROVIDER: str = "gemini"
    LLM_MODEL: str = "gemini-2.0-flash"
    LLM_TEMPERATURE: float = 0.3
    LLM_MAX_TOKENS: int = 2000
    OPENAI_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None

    # Chunking
    CHUNK_SIZE: int = 1000  # Target tokens per chunk
    CHUNK_OVERLAP: int = 200  # Overlap tokens
    MAX_CHUNK_SIZE: int = 1500  # Maximum chunk size
    MIN_CHUNK_SIZE: int = 100  # Minimum chunk size

    # PDF Processing
    PDF_BATCH_SIZE: int = 20  # Pages per batch

    # Retrieval
    DEFAULT_TOP_K: int = 10
    MAX_TOP_K: int = 50
    SIMILARITY_THRESHOLD: float = 0.5

    # CORS - comma-separated string
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8000"

    # Logging
    LOG_LEVEL: str = "INFO"

    model_config = {
        "env_file": ".env",
        "case_sensitive": True,
        "extra": "ignore",
    }

    @property
    def cors_origins_list(self) -> list[str]:
        """Get CORS origins as a list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]


# Global settings instance
settings = Settings()
