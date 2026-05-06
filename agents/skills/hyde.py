"""HyDE skill: generate a hypothetical answer to use as an embedding-space query."""
from __future__ import annotations

from llm import get_client
from shared.schemas import Message, Role

_PROMPT = (
    "Given the following incident question, draft a brief, plausible answer as if you already knew the cause. "
    "The answer will be embedded and used to retrieve real evidence — so make it dense with technical "
    "vocabulary the actual sources would use (status codes, service names, error keywords). 3-4 sentences."
)


def hyde_draft(query: str) -> str:
    client = get_client()
    resp = client.chat(
        messages=[Message(role=Role.USER, content=query)],
        system=_PROMPT,
        temperature=0.3,
        max_tokens=300,
    )
    return resp.content
