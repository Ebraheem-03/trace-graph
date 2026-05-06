"""Shared helpers for OpenAI-compatible APIs (used by both OpenAI and Groq adapters)."""
from __future__ import annotations

from typing import Any, Iterator

from shared.schemas import (
    ChatResponse,
    Chunk,
    Message,
    Role,
    ToolCall,
    ToolSpec,
    Usage,
)


def messages_to_openai(messages: list[Message], system: str | None = None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if system:
        out.append({"role": "system", "content": system})
    for m in messages:
        item: dict[str, Any] = {"role": m.role.value, "content": m.content}
        if m.name:
            item["name"] = m.name
        if m.tool_call_id:
            item["tool_call_id"] = m.tool_call_id
        out.append(item)
    return out


def tools_to_openai(tools: list[ToolSpec]) -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,
                "parameters": t.input_schema,
            },
        }
        for t in tools
    ]


def parse_openai_response(resp: Any) -> ChatResponse:
    choice = resp.choices[0]
    msg = choice.message
    tool_calls: list[ToolCall] = []
    for tc in (msg.tool_calls or []) if hasattr(msg, "tool_calls") else []:
        import json
        try:
            args = json.loads(tc.function.arguments or "{}")
        except json.JSONDecodeError:
            args = {"_raw": tc.function.arguments}
        tool_calls.append(ToolCall(id=tc.id, name=tc.function.name, arguments=args))

    usage = Usage(
        input_tokens=getattr(resp.usage, "prompt_tokens", 0) or 0,
        output_tokens=getattr(resp.usage, "completion_tokens", 0) or 0,
    )
    return ChatResponse(
        content=msg.content or "",
        finish_reason=choice.finish_reason or "stop",
        tool_calls=tool_calls,
        usage=usage,
    )


def parse_openai_stream(stream: Iterator[Any]) -> Iterator[Chunk]:
    for event in stream:
        if not event.choices:
            continue
        delta = event.choices[0].delta
        text = getattr(delta, "content", None) or ""
        finish = event.choices[0].finish_reason
        yield Chunk(delta=text, finish_reason=finish)
