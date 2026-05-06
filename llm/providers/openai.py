"""OpenAI adapter."""
from __future__ import annotations

from typing import Any, Iterator

from llm.base import BaseLLMClient
from llm.providers._openai_compat import (
    messages_to_openai,
    parse_openai_response,
    parse_openai_stream,
    tools_to_openai,
)
from shared.config import settings
from shared.schemas import ChatResponse, Chunk, Message, ToolSpec


class OpenAIClient(BaseLLMClient):
    name = "openai"
    default_model = "gpt-4o-mini"

    def __init__(self, model: str | None = None, **opts: Any) -> None:
        super().__init__(model=model, **opts)
        from openai import OpenAI
        self._client = OpenAI(api_key=settings.openai_api_key)

    def chat(self, messages, *, system=None, temperature=0.2, max_tokens=2048, **kwargs):
        resp = self._client.chat.completions.create(
            model=self.model,
            messages=messages_to_openai(messages, system),
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
        return parse_openai_response(resp)

    def chat_stream(self, messages, *, system=None, temperature=0.2, max_tokens=2048, **kwargs) -> Iterator[Chunk]:
        stream = self._client.chat.completions.create(
            model=self.model,
            messages=messages_to_openai(messages, system),
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
            **kwargs,
        )
        return parse_openai_stream(stream)

    def structured(self, messages, schema, *, system=None, **kwargs):
        import json
        resp = self._client.chat.completions.create(
            model=self.model,
            messages=messages_to_openai(messages, system),
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "structured_output", "schema": schema, "strict": True},
            },
            temperature=kwargs.pop("temperature", 0.0),
            **kwargs,
        )
        return json.loads(resp.choices[0].message.content or "{}")

    def tool_call(self, messages: list[Message], tools: list[ToolSpec], *, system=None, tool_choice="auto", **kwargs) -> ChatResponse:
        resp = self._client.chat.completions.create(
            model=self.model,
            messages=messages_to_openai(messages, system),
            tools=tools_to_openai(tools),
            tool_choice=tool_choice,
            temperature=kwargs.pop("temperature", 0.2),
            **kwargs,
        )
        return parse_openai_response(resp)
