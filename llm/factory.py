"""Single entry point for obtaining an LLM client. Reads provider from env unless overridden."""
from __future__ import annotations

from functools import lru_cache

from llm.base import BaseLLMClient
from shared.config import settings


@lru_cache(maxsize=8)
def get_client(provider: str | None = None, model: str | None = None) -> BaseLLMClient:
    provider = (provider or settings.llm_provider).lower()
    model = model or settings.llm_model

    if provider == "groq":
        from llm.providers.groq import GroqClient
        return GroqClient(model=model)
    if provider == "openai":
        from llm.providers.openai import OpenAIClient
        return OpenAIClient(model=model)
    if provider == "gemini":
        from llm.providers.gemini import GeminiClient
        return GeminiClient(model=model)

    raise ValueError(f"Unknown LLM provider: {provider!r}. Use one of: groq, openai, gemini.")
