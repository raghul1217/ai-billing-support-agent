"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with safe defaults for local demo and testing."""

    app_name: str = "AI-Powered Billing Support Agent"
    app_env: str = "development"
    debug: bool = True

    database_url: str = "sqlite:///./billing_support.db"
    auth_secret_key: str = "demo-dev-secret-key-change-in-production"

    # LLM configuration: "mock" works offline without an API key; "openai" uses OpenAI API
    llm_mode: str = "mock"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_timeout_seconds: int = 20

    # RAG & ChromaDB configuration
    chroma_persist_dir: str = "./chroma_db"
    docs_dir: str = str(Path(__file__).resolve().parent.parent / "docs")
    reports_dir: str = str(Path(__file__).resolve().parent.parent / "reports")

    # DeepEval configuration
    deepeval_threshold: float = 0.7

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
