#!/usr/bin/env python3
"""
Generate human annotation templates for benchmarking the novelty assessment pipeline.

Reads task1_result.json and task2_result.json for each paper, then produces a
pre-filled human_annotations.json that annotators complete by hand.

Usage:
  python scripts/generate_annotation_templates.py --run-dir output/iclr2024
  python scripts/generate_annotation_templates.py --run-dir output/iclr2024 --papers 0akLDTFR9x 014CgNPAGy
  python scripts/generate_annotation_templates.py --run-dir output/iclr2024 --overwrite
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


LABEL_SCORE_MAP = {
    "SUPPORTED": 2,
    "OVERSTATED": 1,
    "AMBIGUOUS": 0,
    "UNDERSTATED": -1,
    "UNSUPPORTED": -2,
}


def load_json(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def build_template(
    paper_id: str,
    task1: Optional[Dict[str, Any]],
    task2: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    template: Dict[str, Any] = {
        "paper_id": paper_id,
        "annotator": "",
        "annotation_guidelines": {
            "task1_extraction": (
                "List the ground-truth novelty claims from the review. "
                "Each claim should be a passage (1-4 sentences) that makes "
                "a judgment about novelty. The LLM-extracted claims are shown "
                "under '_llm_reference' for comparison -- do NOT copy them blindly."
            ),
            "task2_retrieval": (
                "For each ground-truth claim, list the Semantic Scholar IDs of "
                "papers that are truly relevant. Use graded_relevance: "
                "2 = highly relevant (directly proves/disproves), "
                "1 = relevant (related topic), 0 = marginally relevant. "
                "Candidate papers from the LLM pool are listed under '_candidates'."
            ),
            "task3_verification": (
                "For each LLM-extracted claim (by claim_id from task1), assign "
                "the correct label. Valid labels: SUPPORTED (+2), OVERSTATED (+1), "
                "AMBIGUOUS (0), UNDERSTATED (-1), UNSUPPORTED (-2)."
            ),
        },
    }

    # ---- Task 1: Extraction ground truth ----
    llm_claims: List[Dict[str, Any]] = []
    if task1:
        for c in task1.get("review", {}).get("novelty_claims", []):
            llm_claims.append({
                "claim_id": c.get("claim_id", ""),
                "text": c.get("text", ""),
                "stance": c.get("stance", ""),
                "mentions_prior_work": c.get("mentions_prior_work", False),
            })

    template["task1_extraction"] = {
        "_llm_reference": llm_claims,
        "novelty_claims": [
            {
                "claim_id": "GT_C1",
                "text": "__FILL_IN__",
                "stance": "__not_novel|partially_novel|novel|unclear__",
                "mentions_prior_work": False,
            }
        ],
    }

    # ---- Task 2: Retrieval ground truth ----
    candidates_summary: List[Dict[str, str]] = []
    if task2:
        for cand in task2.get("candidate_pool_top30", []):
            candidates_summary.append({
                "cand_id": cand.get("cand_id", ""),
                "title": cand.get("title", ""),
                "year": str(cand.get("year", "")),
            })

    claim_ids = [c["claim_id"] for c in llm_claims] if llm_claims else ["GT_C1"]
    retrieval_gt: Dict[str, Any] = {"_candidates": candidates_summary}
    for cid in claim_ids:
        retrieval_gt[cid] = {
            "paper_ids": ["__FILL_SEMANTIC_SCHOLAR_IDS__"],
            "graded_relevance": {"__PAPER_ID__": "__2_or_1_or_0__"},
        }
    template["task2_retrieval"] = retrieval_gt

    # ---- Task 3: Verification ground truth ----
    claim_labels: Dict[str, Dict[str, Any]] = {}
    for c in llm_claims:
        cid = c["claim_id"]
        claim_labels[cid] = {
            "label": "__SUPPORTED|OVERSTATED|AMBIGUOUS|UNDERSTATED|UNSUPPORTED__",
            "score": "__+2|+1|0|-1|-2__",
        }
    if not claim_labels:
        claim_labels["C1"] = {
            "label": "__SUPPORTED|OVERSTATED|AMBIGUOUS|UNDERSTATED|UNSUPPORTED__",
            "score": "__+2|+1|0|-1|-2__",
        }
    template["task3_verification"] = {"claim_labels": claim_labels}

    return template


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate human annotation templates for benchmarking.",
    )
    parser.add_argument(
        "--run-dir",
        type=Path,
        required=True,
        help="Directory with per-paper task results (e.g. output/iclr2024)",
    )
    parser.add_argument(
        "--papers",
        nargs="*",
        default=None,
        help="Specific paper IDs to generate templates for (default: all)",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing human_annotations.json files",
    )
    args = parser.parse_args()

    run_dir: Path = args.run_dir
    if not run_dir.is_dir():
        print(f"Error: {run_dir} is not a directory.", file=sys.stderr)
        return 1

    if args.papers:
        paper_ids = args.papers
    else:
        paper_ids = sorted(
            d.name for d in run_dir.iterdir()
            if d.is_dir() and (d / "task1_result.json").exists()
        )

    created = 0
    skipped = 0
    for pid in paper_ids:
        paper_dir = run_dir / pid
        out_path = paper_dir / "human_annotations.json"

        if out_path.exists() and not args.overwrite:
            skipped += 1
            continue

        task1 = load_json(paper_dir / "task1_result.json")
        task2 = load_json(paper_dir / "task2_result.json")

        if task1 is None:
            print(f"  skip {pid}: no task1_result.json", file=sys.stderr)
            skipped += 1
            continue

        template = build_template(pid, task1, task2)
        with out_path.open("w", encoding="utf-8") as f:
            json.dump(template, f, indent=2, ensure_ascii=False)
        created += 1

    print(f"Created {created} templates, skipped {skipped}.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
