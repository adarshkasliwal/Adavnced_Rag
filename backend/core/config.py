"""Pydantic-based application settings loaded from environment variables."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application configuration."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ── LLM (Gemini) ────────────────────────────────────────────────────
    gemini_api_key: str = ""
    chat_model: str = "gemini-2.5-flash"
    embed_model: str = "models/gemini-embedding-001"
    vision_model: str = "gemini-2.5-flash"  # Gemini flash handles both text & vision
    embedding_dims: int = 3072

    # ── Database ─────────────────────────────────────────────────────────
    postgres_host: str = "postgres"
    postgres_port: int = 5432
    postgres_db: str = "ragdb"
    postgres_user: str = "raguser"
    postgres_password: str = "ragpassword"

    @property
    def database_url(self) -> str:
        """Async asyncpg DSN."""
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # ── Redis ────────────────────────────────────────────────────────────
    redis_url: str = "redis://redis:6379/0"

    # ── Upload limits ────────────────────────────────────────────────────
    max_upload_size_mb: int = 200
    min_total_pages: int = 0

    # ── Chunking ─────────────────────────────────────────────────────────
    chunk_size: int = 512
    chunk_overlap: int = 128

    # ── Retrieval ────────────────────────────────────────────────────────
    top_k_retrieval: int = 20
    top_k_rerank: int = 5

    # ── Cache ────────────────────────────────────────────────────────────
    cache_ttl_seconds: int = 3600
    semantic_cache_threshold: float = 0.92

    # ── Data paths ───────────────────────────────────────────────────────
    data_dir: str = "/data"
    images_dir: str = "/data/images"


settings = Settings()
