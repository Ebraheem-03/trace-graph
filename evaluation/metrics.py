"""Evaluation metrics for the agentic RAG pipeline.

We measure four families:

  1. Grounding accuracy   — Faithfulness, Context Precision, Context Recall
  2. Hallucination        — claim-vs-source NLI ratio
  3. Response quality     — Answer Relevance, Citation Coverage
  4. Operational          — first-token latency, total latency, cost USD

Each metric is implemented as a pure function `(prediction, ground_truth) -> float`
so they compose freely in the runner and CI.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import mean
from typing import Any


@dataclass
class Prediction:
    query: str
    answer: str
    citations: list[str]
    retrieved_ids: list[str]
    first_token_ms: float
    total_ms: float
    cost_usd: float


@dataclass
class GroundTruth:
    query: str
    expected_answer: str | None = None
    expected_source_ids: list[str] | None = None


# ── 1. Grounding ─────────────────────────────────────────────────────

def context_precision(pred: Prediction, gt: GroundTruth) -> float:
    """Fraction of retrieved chunks that appear in the expected source set."""
    if not pred.retrieved_ids or not gt.expected_source_ids:
        return 0.0
    expected = set(gt.expected_source_ids)
    hits = sum(1 for c in pred.retrieved_ids if c in expected)
    return hits / len(pred.retrieved_ids)


def context_recall(pred: Prediction, gt: GroundTruth) -> float:
    """Fraction of expected sources that were retrieved."""
    if not gt.expected_source_ids:
        return 0.0
    retrieved = set(pred.retrieved_ids)
    hits = sum(1 for c in gt.expected_source_ids if c in retrieved)
    return hits / len(gt.expected_source_ids)


def faithfulness(pred: Prediction, gt: GroundTruth, *, judge=None) -> float:
    """LLM-as-judge: ratio of answer claims supported by cited sources. Requires a judge LLM."""
    if judge is None:
        return float("nan")
    return judge.score_faithfulness(pred.answer, pred.citations)


# ── 2. Hallucination ─────────────────────────────────────────────────

def hallucination_rate(pred: Prediction, gt: GroundTruth, *, nli=None) -> float:
    """1 - faithfulness, but with NLI rather than LLM-as-judge for stability."""
    if nli is None:
        return float("nan")
    supported = nli.entailment_ratio(pred.answer, pred.citations)
    return 1.0 - supported


# ── 3. Response quality ──────────────────────────────────────────────

def citation_coverage(pred: Prediction, gt: GroundTruth) -> float:
    """Heuristic: fraction of sentences in the answer that contain at least one citation marker."""
    if not pred.answer:
        return 0.0
    sentences = [s for s in pred.answer.split(".") if s.strip()]
    if not sentences:
        return 0.0
    cited = sum(1 for s in sentences if any(c in s for c in pred.citations))
    return cited / len(sentences)


def answer_relevance(pred: Prediction, gt: GroundTruth, *, judge=None) -> float:
    """LLM-as-judge: 0–1 score of how directly the answer addresses the query."""
    if judge is None:
        return float("nan")
    return judge.score_relevance(pred.query, pred.answer)


# ── 4. Operational ───────────────────────────────────────────────────

def latency_p95(samples: list[float]) -> float:
    if not samples:
        return 0.0
    sorted_s = sorted(samples)
    idx = max(0, int(0.95 * len(sorted_s)) - 1)
    return sorted_s[idx]


def avg_cost_usd(predictions: list[Prediction]) -> float:
    if not predictions:
        return 0.0
    return mean(p.cost_usd for p in predictions)


# ── Suite roll-up ────────────────────────────────────────────────────

def summarise(results: list[dict[str, Any]]) -> dict[str, float]:
    """Aggregate per-query metric dicts into a suite-level summary."""
    if not results:
        return {}
    keys = results[0].keys()
    return {k: mean(r[k] for r in results if isinstance(r.get(k), (int, float))) for k in keys}
