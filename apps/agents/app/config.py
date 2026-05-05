"""Application configuration."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """App settings loaded from environment variables."""

    # App
    app_env: str = "development"
    log_level: str = "INFO"

    # Anthropic
    anthropic_api_key: str = ""

    # Voyage AI (embeddings)
    voyage_api_key: str = ""

    # Serper (Google Search)
    serper_api_key: str = ""

    # Supabase
    database_url: str = "postgresql://localhost:5432/velora"
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""

    # Qdrant
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Model routing
    model_strategic: str = "claude-opus-4-6"
    model_content: str = "claude-sonnet-4-6"
    model_routine: str = "claude-haiku-4-5-20251001"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
