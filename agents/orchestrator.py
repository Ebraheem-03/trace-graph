"""Top-level agent entry point. Wraps the loop with guardrails, cache, and budget enforcement."""
from __future__ import annotations

from typing import Iterator

from agents.loop import AgentContext, run, stream
from agents.tools.base import ToolRegistry
from agents.tools.rerank import RerankTool
from shared.config import settings
from shared.schemas import Answer


def build_default_registry(store=None) -> ToolRegistry:
    """Wire up the default tool set. `store` is optional so the registry can be built without DB for tests."""
    registry = ToolRegistry()
    if store is not None:
        from agents.tools.retrieve import HybridRetrieveTool
        registry.register(HybridRetrieveTool(store=store))
    registry.register(RerankTool())
    return registry


def answer(query: str, *, store=None, conversation_id: str | None = None) -> Answer:
    if settings.kill_switch:
        return Answer(text="Trace-Graph is in maintenance mode. Try again shortly.", citations=[], refused=True)
    # TODO: semantic cache lookup, RBAC filter, budget check.
    ctx = AgentContext(tools=build_default_registry(store=store))
    return run(query, ctx)


def answer_stream(query: str, *, store=None, conversation_id: str | None = None) -> Iterator[dict]:
    if settings.kill_switch:
        yield {"type": "final", "answer": {"text": "Maintenance mode.", "refused": True}}
        return
    ctx = AgentContext(tools=build_default_registry(store=store))
    yield from stream(query, ctx)
