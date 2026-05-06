"""Eval suite runner. Used both locally (`python -m evaluation.runner --suite smoke`)
and in CI as a regression gate.

Workflow:
  1. Load a frozen test set from evaluation/datasets/<suite>.jsonl
  2. For each item, hit the agent (local import or remote URL)
  3. Compute metrics, write a JSON report, fail with non-zero exit on regression
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from evaluation.metrics import (
    GroundTruth,
    Prediction,
    citation_coverage,
    context_precision,
    context_recall,
    summarise,
)

DATASETS_DIR = Path(__file__).parent / "datasets"
RUNS_DIR = Path(__file__).parent / "runs"

# Regression thresholds — CI fails if current run drops below
THRESHOLDS = {
    "context_precision": 0.55,
    "context_recall": 0.60,
    "citation_coverage": 0.70,
}


def load_suite(name: str) -> list[GroundTruth]:
    path = DATASETS_DIR / f"{name}.jsonl"
    if not path.exists():
        raise FileNotFoundError(f"Suite not found: {path}")
    return [GroundTruth(**json.loads(line)) for line in path.read_text().splitlines() if line.strip()]


def run_one(gt: GroundTruth) -> dict:
    from agents.orchestrator import answer

    t0 = time.perf_counter()
    result = answer(gt.query)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    pred = Prediction(
        query=gt.query,
        answer=result.text,
        citations=[c.chunk_id for c in result.citations],
        retrieved_ids=[c.chunk_id for c in result.citations],
        first_token_ms=elapsed_ms,
        total_ms=elapsed_ms,
        cost_usd=result.usage.cost_usd,
    )

    return {
        "query": gt.query,
        "context_precision": context_precision(pred, gt),
        "context_recall": context_recall(pred, gt),
        "citation_coverage": citation_coverage(pred, gt),
        "total_ms": pred.total_ms,
        "cost_usd": pred.cost_usd,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--suite", default="smoke")
    parser.add_argument("--ci", action="store_true", help="Fail with non-zero exit if thresholds breached.")
    args = parser.parse_args()

    suite = load_suite(args.suite)
    results = [run_one(gt) for gt in suite]
    summary = summarise(results)

    RUNS_DIR.mkdir(exist_ok=True)
    out = RUNS_DIR / f"{int(time.time())}_{args.suite}.json"
    out.write_text(json.dumps({"summary": summary, "results": results}, indent=2))

    print(json.dumps(summary, indent=2))

    if args.ci:
        for metric, floor in THRESHOLDS.items():
            if summary.get(metric, 0) < floor:
                print(f"FAIL: {metric}={summary.get(metric):.3f} < {floor}")
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
