"""Hybrid retrieval tool: pgvector dense + Postgres FTS sparse + Reciprocal Rank Fusion."""
from __future__ import annotations

import json
from typing import Any

from agents.tools.base import Tool


class HybridRetrieveTool(Tool):
    name = "retrieve_hybrid"
    description = (
        "Retrieve top-K evidence chunks for a query using hybrid search "
        "(dense vector + BM25, fused via Reciprocal Rank Fusion). "
        "Use this whenever you need factual grounding from indexed sources."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "The search query (use rewrites for better recall)."},
            "k": {"type": "integer", "default": 20, "description": "Number of candidates to return."},
            "filters": {
                "type": "object",
                "description": "Metadata filters: env, service, source_type, since, until.",
                "default": {},
            },
        },
        "required": ["query"],
    }

    def __init__(self, store) -> None:
        self.store = store

    def invoke(self, args: dict[str, Any]) -> str:
        chunks = self.store.hybrid_search(
            query=args["query"],
            k=args.get("k", 20),
            filters=args.get("filters", {}),
        )
        return json.dumps([c.model_dump() for c in chunks])
