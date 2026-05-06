"""Centralised settings loaded from environment. Imported everywhere via `from shared.config import settings`."""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # LLM
    llm_provider: Literal["groq", "openai", "gemini"] = "groq"
    llm_model: str | None = None
    llm_temperature: float = 0.2
    llm_max_tokens: int = 2048
    groq_api_key: str | None = None
    openai_api_key: str | None = None
    gemini_api_key: str | None = None

    # Retrieval
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    reranker_model: str = "BAAI/bge-reranker-base"
    reranker_threshold: float = 0.4

    # Data
    database_url: str | None = None
    redis_url: str | None = None
    semantic_cache_threshold: float = 0.95

    # Guardrails
    daily_llm_budget_usd: float = 0.50
    per_ip_daily_queries: int = 10
    kill_switch: bool = False

    # Runtime
    port: int = 7860
    log_level: str = "info"
    env: Literal["development", "staging", "production"] = "development"
    allowed_origins: str = "http://localhost:3000"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
