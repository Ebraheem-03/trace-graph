"""Cross-encoder reranker tool. BGE-reranker-base on CPU, ~200ms for 20 candidates."""
from __future__ import annotations

import json
from typing import Any

from agents.tools.base import Tool
from shared.config import settings
from shared.schemas import RetrievedChunk


class RerankTool(Tool):
    name = "rerank"
    description = (
        "Rerank candidate chunks against the query using a cross-encoder. "
        "Returns the top-N most relevant chunks with calibrated scores. "
        "Refuse downstream answer generation if all scores fall below the configured threshold."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "candidates": {"type": "array", "items": {"type": "object"}},
            "top_n": {"type": "integer", "default": 5},
        },
        "required": ["query", "candidates"],
    }

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.reranker_model
        self._model = None  # lazy

    def _load(self):
        if self._model is None:
            from sentence_transformers import CrossEncoder
            self._model = CrossEncoder(self.model_name)
        return self._model

    def invoke(self, args: dict[str, Any]) -> str:
        model = self._load()
        query = args["query"]
        candidates = [RetrievedChunk(**c) for c in args["candidates"]]
        top_n = args.get("top_n", 5)
        if not candidates:
            return json.dumps([])

        pairs = [[query, c.text] for c in candidates]
        scores = model.predict(pairs)
        ranked = sorted(zip(candidates, scores), key=lambda x: float(x[1]), reverse=True)[:top_n]
        for c, s in ranked:
            c.score = float(s)
        return json.dumps([c.model_dump() for c, _ in ranked])
