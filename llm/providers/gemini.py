"""Google Gemini adapter (google-genai SDK)."""
from __future__ import annotations

import json
from typing import Any, Iterator

from llm.base import BaseLLMClient
from shared.config import settings
from shared.schemas import (
    ChatResponse,
    Chunk,
    Message,
    Role,
    ToolCall,
    ToolSpec,
    Usage,
)


def _messages_to_gemini(messages: list[Message]) -> list[dict[str, Any]]:
    """Gemini uses 'user' / 'model' roles and a different message shape."""
    out = []
    for m in messages:
        role = "model" if m.role == Role.ASSISTANT else "user"
        out.append({"role": role, "parts": [{"text": m.content}]})
    return out


class GeminiClient(BaseLLMClient):
    name = "gemini"
    default_model = "gemini-2.0-flash"

    def __init__(self, model: str | None = None, **opts: Any) -> None:
        super().__init__(model=model, **opts)
        from google import genai
        self._client = genai.Client(api_key=settings.gemini_api_key)

    def _generate(self, messages, system, temperature, max_tokens, tools=None, response_schema=None):
        config: dict[str, Any] = {
            "temperature": temperature,
            "max_output_tokens": max_tokens,
        }
        if system:
            config["system_instruction"] = system
        if tools:
            config["tools"] = [{"function_declarations": [
                {"name": t.name, "description": t.description, "parameters": t.input_schema}
                for t in tools
            ]}]
        if response_schema:
            config["response_mime_type"] = "application/json"
            config["response_schema"] = response_schema
        return self._client.models.generate_content(
            model=self.model,
            contents=_messages_to_gemini(messages),
            config=config,
        )

    def _parse(self, resp) -> ChatResponse:
        text = ""
        tool_calls: list[ToolCall] = []
        for cand in resp.candidates or []:
            for part in (cand.content.parts or []):
                if getattr(part, "text", None):
                    text += part.text
                fc = getattr(part, "function_call", None)
                if fc:
                    tool_calls.append(ToolCall(
                        id=fc.name,
                        name=fc.name,
                        arguments=dict(fc.args) if fc.args else {},
                    ))
        usage_meta = getattr(resp, "usage_metadata", None)
        usage = Usage(
            input_tokens=getattr(usage_meta, "prompt_token_count", 0) or 0,
            output_tokens=getattr(usage_meta, "candidates_token_count", 0) or 0,
        )
        return ChatResponse(
            content=text,
            finish_reason="tool_calls" if tool_calls else "stop",
            tool_calls=tool_calls,
            usage=usage,
        )

    def chat(self, messages, *, system=None, temperature=0.2, max_tokens=2048, **kwargs):
        return self._parse(self._generate(messages, system, temperature, max_tokens))

    def chat_stream(self, messages, *, system=None, temperature=0.2, max_tokens=2048, **kwargs) -> Iterator[Chunk]:
        stream = self._client.models.generate_content_stream(
            model=self.model,
            contents=_messages_to_gemini(messages),
            config={"temperature": temperature, "max_output_tokens": max_tokens,
                    **({"system_instruction": system} if system else {})},
        )
        for event in stream:
            if event.text:
                yield Chunk(delta=event.text)
        yield Chunk(finish_reason="stop")

    def structured(self, messages, schema, *, system=None, **kwargs):
        resp = self._generate(messages, system, kwargs.pop("temperature", 0.0), 2048, response_schema=schema)
        return json.loads(resp.text or "{}")

    def tool_call(self, messages: list[Message], tools: list[ToolSpec], *, system=None, tool_choice="auto", **kwargs) -> ChatResponse:
        return self._parse(self._generate(messages, system, kwargs.pop("temperature", 0.2), 2048, tools=tools))
