"""Provider-agnostic LLM interface. Every adapter implements this contract."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Iterator

from shared.schemas import ChatResponse, Chunk, Message, ToolSpec


class BaseLLMClient(ABC):
    """Unified surface for chat / structured / tool-calling across providers."""

    name: str
    default_model: str

    def __init__(self, model: str | None = None, **opts: Any) -> None:
        self.model = model or self.default_model
        self.opts = opts

    @abstractmethod
    def chat(
        self,
        messages: list[Message],
        *,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> ChatResponse: ...

    @abstractmethod
    def chat_stream(
        self,
        messages: list[Message],
        *,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> Iterator[Chunk]: ...

    @abstractmethod
    def structured(
        self,
        messages: list[Message],
        schema: dict[str, Any],
        *,
        system: str | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def tool_call(
        self,
        messages: list[Message],
        tools: list[ToolSpec],
        *,
        system: str | None = None,
        tool_choice: str = "auto",
        **kwargs: Any,
    ) -> ChatResponse: ...
