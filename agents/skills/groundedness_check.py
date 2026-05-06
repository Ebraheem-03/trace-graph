"""Groundedness check skill: self-critique that every claim in the answer maps to a retrieved source."""
from __future__ import annotations

from llm import get_client
from shared.schemas import Message, Role

_PROMPT = (
    "You are a strict fact-checker. Given an answer and the source chunks it claims to cite, "
    "decide if every factual claim in the answer is supported by at least one source. "
    "Return JSON: {\"is_grounded\": bool, \"unsupported_claims\": [string], \"confidence\": float in [0,1]}."
)


def groundedness_check(answer: str, sources: list[str]) -> dict:
    client = get_client()
    payload = f"ANSWER:\n{answer}\n\nSOURCES:\n" + "\n---\n".join(sources)
    schema = {
        "type": "object",
        "properties": {
            "is_grounded": {"type": "boolean"},
            "unsupported_claims": {"type": "array", "items": {"type": "string"}},
            "confidence": {"type": "number"},
        },
        "required": ["is_grounded", "unsupported_claims", "confidence"],
    }
    return client.structured(
        messages=[Message(role=Role.USER, content=payload)],
        schema=schema,
        system=_PROMPT,
    )
