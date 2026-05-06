"""The agent loop: Reason → Act → Observe.

The loop is intentionally small. All complexity lives in tools (side effects)
and skills (prompt strategies). Stop conditions are explicit and observable.
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from typing import Any, Iterator

from agents.memory import ConversationMemory
from agents.tools.base import ToolRegistry
from llm import get_client
from llm.base import BaseLLMClient
from shared.schemas import Answer, Citation, Message, Role, ToolCall

MAX_STEPS = 8

SYSTEM_PROMPT = """\
You are Trace-Graph, an incident investigator. You answer engineering questions
by gathering evidence from indexed sources (Git, Slack, Jira, logs) and synthesising
a sourced answer.

Operating rules:
1. Always retrieve before answering. Never reason from prior knowledge alone.
2. Use `retrieve_hybrid` first; then `rerank` to filter the candidates.
3. If after rerank the maximum score is below the configured threshold,
   return a final answer that explicitly says you do not have enough evidence.
4. Every factual claim in your final answer MUST cite at least one chunk by id.
5. Prefer narrow filters (env, service, time window) when the user gives them.
6. Do not call the same tool twice with identical arguments. If a retrieval is empty,
   try a query rewrite or relax filters before giving up.
7. When you have enough evidence, stop calling tools and emit the final answer.
"""


@dataclass
class AgentContext:
    tools: ToolRegistry
    memory: ConversationMemory = field(default_factory=ConversationMemory)
    llm: BaseLLMClient | None = None
    trace_id: str = field(default_factory=lambda: uuid.uuid4().hex)


@dataclass
class StepRecord:
    plan: ToolCall | None
    observation: str | None
    final_text: str | None = None


@dataclass
class AgentState:
    query: str
    history: list[Message]
    steps: list[StepRecord] = field(default_factory=list)

    def messages_for_llm(self) -> list[Message]:
        msgs = list(self.history)
        msgs.append(Message(role=Role.USER, content=self.query))
        for s in self.steps:
            if s.plan:
                msgs.append(Message(
                    role=Role.ASSISTANT,
                    content=f"[tool_call:{s.plan.name}] {json.dumps(s.plan.arguments)}",
                ))
            if s.observation is not None:
                # Cap observation size to protect context window
                truncated = s.observation[:8000]
                msgs.append(Message(
                    role=Role.TOOL,
                    name=s.plan.name if s.plan else "unknown",
                    tool_call_id=s.plan.id if s.plan else "",
                    content=truncated,
                ))
        return msgs


def _extract_citations(observations: list[str]) -> list[Citation]:
    """Parse retrieval observations to surface citation candidates."""
    citations: list[Citation] = []
    for obs in observations:
        try:
            data = json.loads(obs)
        except (ValueError, TypeError):
            continue
        if not isinstance(data, list):
            continue
        for item in data:
            if not isinstance(item, dict) or "id" not in item:
                continue
            citations.append(Citation(
                chunk_id=str(item.get("id")),
                source_type=item.get("source_type", "github"),
                source_uri=item.get("metadata", {}).get("uri", ""),
                snippet=(item.get("text") or "")[:240],
            ))
    return citations


def run(query: str, ctx: AgentContext) -> Answer:
    """Synchronous agent run. Returns the final Answer with citations."""
    client = ctx.llm or get_client()
    state = AgentState(query=query, history=ctx.memory.messages())

    for _ in range(MAX_STEPS):
        plan = client.tool_call(
            messages=state.messages_for_llm(),
            tools=ctx.tools.schemas(),
            system=SYSTEM_PROMPT,
        )

        # Final answer: model declined to call a tool
        if not plan.tool_calls:
            citations = _extract_citations([s.observation for s in state.steps if s.observation])
            return Answer(
                text=plan.content,
                citations=citations,
                confidence=_confidence_from_steps(state.steps),
                trace_id=ctx.trace_id,
                usage=plan.usage,
            )

        for call in plan.tool_calls:
            tool = ctx.tools.get(call.name)
            try:
                observation = tool.invoke(call.arguments)
            except Exception as exc:
                observation = json.dumps({"error": str(exc), "tool": call.name})
            state.steps.append(StepRecord(plan=call, observation=observation))

    # MAX_STEPS hit — force a final synthesis pass
    state.history.append(Message(
        role=Role.USER,
        content="You have exhausted your tool budget. Produce the best grounded answer you can from the evidence already gathered, or refuse if none is sufficient.",
    ))
    final = client.chat(
        messages=state.messages_for_llm(),
        system=SYSTEM_PROMPT,
    )
    citations = _extract_citations([s.observation for s in state.steps if s.observation])
    return Answer(
        text=final.content,
        citations=citations,
        confidence=_confidence_from_steps(state.steps),
        trace_id=ctx.trace_id,
        usage=final.usage,
    )


def stream(query: str, ctx: AgentContext) -> Iterator[dict[str, Any]]:
    """Streaming agent run. Yields SSE-friendly events: status / token / final."""
    answer = run(query, ctx)
    yield {"type": "status", "msg": "synthesising"}
    for word in answer.text.split(" "):
        yield {"type": "token", "delta": word + " "}
    yield {"type": "final", "answer": answer.model_dump()}


def _confidence_from_steps(steps: list[StepRecord]) -> float:
    """Crude confidence estimate based on rerank tool outputs."""
    best = 0.0
    for s in steps:
        if s.plan and s.plan.name == "rerank" and s.observation:
            try:
                data = json.loads(s.observation)
                for item in data:
                    best = max(best, float(item.get("score", 0)))
            except (ValueError, TypeError):
                pass
    return best
