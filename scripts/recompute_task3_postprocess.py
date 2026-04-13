#!/usr/bin/env python3
"""
Recompute Task 3 postprocess fields without any LLM/API calls.

For each task3_result.json, this script recomputes:
- aggregated (including policy-aware best_evidence)
- stats.coverage (new coverage metrics)

It uses existing `review_sentences`, `pair_results`, and `errors` only.

Usage:
  python scripts/recompute_task3_postprocess.py \
    --root output/full_conf_results

  python scripts/recompute_task3_postprocess.py \
    --root output/full_conf_results --policy top3_relevance
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, Any

sys.path.insert(0, str(Path(__file__).parent.parent))

from novelty_assessment.task3_judge import _aggregate_results, _compute_coverage_stats


def recompute_file(path: Path, policy: str) -> bool:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return False

    review_sentences = data.get("review_sentences") or []
    pair_results = data.get("pair_results") or []
    errors = data.get("errors") or []

    aggregated = _aggregate_results(
        pair_results=pair_results,
        review_sentences=review_sentences,
        aggregate_policy=policy,
    )

    attempted_by_sentence: Dict[str, int] = defaultdict(int)
    completed_by_sentence: Dict[str, int] = defaultdict(int)
    failed_by_sentence: Dict[str, int] = defaultdict(int)

    for row in pair_results:
        sid = row.get("review_sentence_id")
        if sid:
            attempted_by_sentence[str(sid)] += 1
            completed_by_sentence[str(sid)] += 1

    for row in errors:
        sid = row.get("review_sentence_id")
        if sid:
            attempted_by_sentence[str(sid)] += 1
            failed_by_sentence[str(sid)] += 1

    total_pairs = len(pair_results) + len(errors)
    coverage = _compute_coverage_stats(
        review_sentences=review_sentences,
        aggregated=aggregated,
        total_pairs=total_pairs,
        pairs_completed=len(pair_results),
        pairs_failed=len(errors),
        attempted_by_sentence=attempted_by_sentence,
        completed_by_sentence=completed_by_sentence,
        failed_by_sentence=failed_by_sentence,
    )

    data["aggregated"] = aggregated
    data["aggregate_policy"] = policy

    stats: Dict[str, Any] = data.get("stats") if isinstance(data.get("stats"), dict) else {}
    stats.update(
        {
            "review_sentences": len(review_sentences),
            "related_works": len(data.get("related_works") or []),
            "pairs_attempted": total_pairs,
            "pairs_completed": len(pair_results),
            "pairs_failed": len(errors),
            "coverage": coverage,
        }
    )
    data["stats"] = stats

    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Recompute Task 3 postprocess fields from existing outputs.")
    parser.add_argument("--root", type=Path, required=True, help="Root directory to scan for task3_result.json")
    parser.add_argument(
        "--policy",
        type=str,
        default="top3_relevance",
        choices=["max", "mean", "weighted", "top3_relevance"],
        help="Aggregation policy used to recompute aggregated results",
    )
    args = parser.parse_args()

    files = sorted(args.root.rglob("task3_result.json"))
    if not files:
        print(f"No task3_result.json found under: {args.root}")
        return

    ok = 0
    for i, path in enumerate(files, start=1):
        if recompute_file(path, args.policy):
            ok += 1
        if i % 200 == 0:
            print(f"Processed {i}/{len(files)} ...")

    print(f"Done. Updated {ok}/{len(files)} files with policy='{args.policy}'.")


if __name__ == "__main__":
    main()
