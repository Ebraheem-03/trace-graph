"""Multi-query rewrite skill: 3–5 query variants for better recall."""
from __future__ import annotations

from llm import get_client
from shared.schemas import Message, Role

_PROMPT = (
    "You are a search query expansion expert. Given an incident-investigation question, "
    "produce 4 alternative phrasings that would surface different relevant evidence "
    "(e.g. one focused on error symptoms, one on the affected service, one on time window, "
    "one on related code changes). Return a JSON array of strings, no commentary."
)


def multi_query_rewrite(query: str, n: int = 4) -> list[str]:
    client = get_client()
    schema = {"type": "array", "items": {"type": "string"}, "minItems": n, "maxItems": n}
    out = client.structured(
        messages=[Message(role=Role.USER, content=query)],
        schema=schema,
        system=_PROMPT,
    )
    return out if isinstance(out, list) else out.get("queries", [query])
