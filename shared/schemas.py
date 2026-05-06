"""Shared Pydantic schemas. Provider adapters normalise to these types."""
from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class Role(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class Message(BaseModel):
    role: Role
    content: str
    name: str | None = None
    tool_call_id: str | None = None


class ToolSpec(BaseModel):
    """JSON-Schema-shaped tool descriptor handed to the LLM."""
    name: str
    description: str
    input_schema: dict[str, Any]


class ToolCall(BaseModel):
    id: str
    name: str
    arguments: dict[str, Any]


class ToolResult(BaseModel):
    tool_call_id: str
    content: str
    is_error: bool = False


class Usage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0


class ChatResponse(BaseModel):
    content: str
    finish_reason: Literal["stop", "length", "tool_calls", "content_filter"] = "stop"
    tool_calls: list[ToolCall] = Field(default_factory=list)
    usage: Usage = Field(default_factory=Usage)
    raw: dict[str, Any] | None = None


class Chunk(BaseModel):
    """Streaming delta from chat_stream."""
    delta: str = ""
    tool_call_delta: ToolCall | None = None
    finish_reason: str | None = None


# ── RAG / Agent domain ───────────────────────────────────────────────

class SourceType(str, Enum):
    GITHUB = "github"
    SLACK = "slack"
    JIRA = "jira"
    LOG = "log"


class RetrievedChunk(BaseModel):
    id: str
    text: str
    source_type: SourceType
    source_id: str
    score: float
    metadata: dict[str, Any] = Field(default_factory=dict)


class Citation(BaseModel):
    chunk_id: str
    source_type: SourceType
    source_uri: str
    snippet: str


class Answer(BaseModel):
    text: str
    citations: list[Citation]
    refused: bool = False
    confidence: float = 0.0
    trace_id: str | None = None
    usage: Usage = Field(default_factory=Usage)
