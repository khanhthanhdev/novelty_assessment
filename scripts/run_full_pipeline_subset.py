#!/usr/bin/env python3
"""
Run the full novelty assessment pipeline (Task 1 → Task 2 → Task 3)
across all papers in the 5-conference data subset with support for multiple
review types (human, sea, etc.).

Optimized: runs each phase for ALL papers before moving to the next phase,
with concurrent workers for Task 1 and Task 3 (LLM-bound) and rate-limited
sequential processing for Task 2 (Semantic Scholar API).

Cost Optimization:
  - Use --share-task2 to reuse Task 2 results across review types
  - Task 2 finds related works based on paper content (not review)
  - Saves ~N-1 x (related works API calls) when processing N review types

Usage:
    # Single review type (default human)
    python scripts/run_full_pipeline_subset.py \
        --data-root /home/25thanh.tk/crawl_data/full_conf

    # Multiple review types with shared Task 2 (saves API costs)
    python scripts/run_full_pipeline_subset.py \
        --data-root /home/25thanh.tk/crawl_data/full_conf \
        --review-types human sea \
        --share-task2

    # With custom LLM settings
    python scripts/run_full_pipeline_subset.py \
        --data-root /home/25thanh.tk/crawl_data/full_conf \
        --review-types human sea \
        --share-task2 \
        --llm-provider openai \
        --llm-model-name gemini-2.5-flash-lite \
        --llm-api-endpoint "https://generativelanguage.googleapis.com/v1beta/openai/" \
        --llm-api-key "YOUR_GOOGLE_API_KEY"
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))


# ---------------------------------------------------------------------------
# Conference layout config
# ---------------------------------------------------------------------------
CONFERENCES = [
    {"name": "ICLR2024",    "paper_dir": "papers", "paper_ext": ".mmd",        "year": 2024},
    {"name": "ICLR2025",    "paper_dir": "papers", "paper_ext": ".grobid.txt", "year": 2025},
    {"name": "ICLR2026",    "paper_dir": "papers", "paper_ext": ".txt",        "year": 2026},
    {"name": "ICML2025",    "paper_dir": "papers", "paper_ext": ".grobid.txt", "year": 2025},
    {"name": "Neurlps2025", "paper_dir": "papers", "paper_ext": ".grobid.txt", "year": 2025},
]

# Optional review type mapping: review_type_key -> review_dir_name
# (kept for backwards compatibility; other review types are resolved dynamically)
REVIEW_TYPES = {
    "human": "human_reviews",
    "sea": "sea_reviews",
    "tree": "tree_reviews",
    "cyclereview": "cyclereview_reviews",
    "deepreview": "deepreview_reviews",
    "reviewer2": "reviewer2_reviews",
}

# Task 2 rate limiting (Semantic Scholar)
_task2_lock = threading.Lock()
_task2_last_call = 0.0
_TASK2_MIN_INTERVAL = 1.5  # seconds between Task 2 calls


def setup_logging(verbose: bool = False) -> logging.Logger:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    return logging.getLogger("full_pipeline")


def resolve_review_dir(conf_root: Path, conf: dict, review_type: str) -> Optional[Path]:
    """Resolve the review directory for a given conference/review type."""
    conf_name = conf["name"].lower()
    conf_name_aliases = {
        conf_name,
        conf_name.replace("_", ""),
        conf_name.replace("neurlps", "neurips"),
        conf_name.replace("neurips", "neurlps"),
    }

    candidates: List[Path] = []
    # Explicit mapping (e.g. human -> human_reviews)
    if review_type in REVIEW_TYPES:
        candidates.append(conf_root / REVIEW_TYPES[review_type])

    # Common naming patterns
    candidates.append(conf_root / review_type)
    candidates.append(conf_root / f"{review_type}_reviews")
    for alias in sorted(conf_name_aliases):
        candidates.append(conf_root / f"{review_type}_{alias}")

    # Last-resort: any directory with prefix "<review_type>_"
    candidates.extend(sorted(p for p in conf_root.glob(f"{review_type}_*") if p.is_dir()))

    seen = set()
    for candidate in candidates:
        # de-duplicate while preserving order
        key = str(candidate)
        if key in seen:
            continue
        seen.add(key)
        if candidate.exists() and candidate.is_dir():
            return candidate
    return None


def discover_papers(data_root: Path, conf: dict, review_type: str = "human") -> List[dict]:
    """
    Return list of {paper_id, paper_path, review_path, review_type} for a conference.

    Args:
        data_root: Root data directory
        conf: Conference config dict
        review_type: Review type key (e.g., 'human', 'sea'). Default: 'human'
    """
    conf_root = data_root / conf["name"]
    paper_dir = conf_root / conf["paper_dir"]
    review_dir = resolve_review_dir(conf_root, conf, review_type)

    if not paper_dir.exists() or review_dir is None:
        return []

    papers = []
    review_files = list(review_dir.glob("*.json")) + list(review_dir.glob("*.txt"))
    for review_file in sorted(review_files):
        stem = review_file.stem
        candidate_ids = [stem]
        # Some datasets append suffixes like "_review" to review filenames.
        if stem.endswith("_review"):
            candidate_ids.append(stem[:-7])
        if stem.endswith("-review"):
            candidate_ids.append(stem[:-7])

        matched = False
        for paper_id in candidate_ids:
            paper_file = paper_dir / (paper_id + conf["paper_ext"])
            if not paper_file.exists():
                paper_file = paper_dir / (paper_id + ".txt")
            if paper_file.exists():
                papers.append({
                    "paper_id": paper_id,
                    "conference": conf["name"],
                    "year": conf["year"],
                    "paper_path": paper_file,
                    "review_path": review_file,
                    "review_type": review_type,
                })
                matched = True
                break

        if not matched:
            continue
    return papers


def _merge_text_parts(parts: List[str]) -> str:
    cleaned = [p.strip() for p in parts if isinstance(p, str) and p.strip()]
    return "\n\n".join(cleaned)


def _reviews_to_text(reviews: Any) -> str:
    if not isinstance(reviews, list) or not reviews:
        return ""

    # Variant: list[str]
    if all(isinstance(r, str) for r in reviews):
        return _merge_text_parts(reviews)

    # Variant: list[dict]
    parts: List[str] = []
    if all(isinstance(r, dict) for r in reviews):
        for i, rev in enumerate(reviews):
            # Common parsed format from deepreview/cyclereview outputs
            text = rev.get("text")
            if isinstance(text, str) and text.strip():
                parts.append(text.strip())
                continue

            sections = []
            for key in (
                "Summary", "Strengths", "Weaknesses", "Questions", "Limitations",
                "Soundness", "Presentation", "Contribution",
                "summary", "strengths", "weaknesses", "questions", "limitations",
            ):
                val = rev.get(key)
                if isinstance(val, str) and val.strip():
                    title = key if key[:1].isupper() else key.capitalize()
                    sections.append(f"## {title}\n{val.strip()}")

            if sections:
                reviewer_id = rev.get("reviewer_id") or i + 1
                rating = rev.get("Rating") or rev.get("rating") or "N/A"
                parts.append(f"### Reviewer {reviewer_id} (Rating: {rating})\n" + "\n".join(sections))

    return _merge_text_parts(parts)


def _generated_review_to_text(generated_review: Any) -> str:
    if isinstance(generated_review, str):
        return generated_review.strip()

    if isinstance(generated_review, dict):
        parts: List[str] = []

        # Prefer parsed reviews list when available (avoids long chain-of-thought/raw dumps)
        parsed_reviews = _reviews_to_text(generated_review.get("reviews"))
        if parsed_reviews:
            parts.append(parsed_reviews)
            for key in ("meta_review", "decision"):
                val = generated_review.get(key)
                if isinstance(val, str) and val.strip():
                    parts.append(val.strip())
            return _merge_text_parts(parts)

        for key in ("content", "raw_text", "review", "text", "meta_review", "decision"):
            val = generated_review.get(key)
            if isinstance(val, str) and val.strip():
                parts.append(val.strip())

        return _merge_text_parts(parts)

    if isinstance(generated_review, list):
        parts: List[str] = []
        for item in generated_review:
            item_text = _generated_review_to_text(item)
            if item_text:
                parts.append(item_text)
        return _merge_text_parts(parts)

    return ""


def load_review_text(review_path: Path) -> str:
    """Load review data and concatenate all reviewer texts into a single string."""
    if review_path.suffix.lower() == ".txt":
        return review_path.read_text(encoding="utf-8")

    with open(review_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Tree format: {"full_review": "..."}
    full_review = data.get("full_review")
    if isinstance(full_review, str) and full_review.strip():
        return full_review.strip()

    # CycleReview / DeepReview formats
    generated_review_text = _generated_review_to_text(data.get("generated_review"))
    if generated_review_text:
        return generated_review_text

    # Human-style / parsed variants at top-level
    reviews_text = _reviews_to_text(data.get("reviews"))
    if reviews_text:
        return reviews_text

    # Fallbacks for other JSON schemas
    for key in ("review", "content", "text"):
        val = data.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()

    return json.dumps(data, ensure_ascii=False)


def load_paper_text(paper_path: Path) -> str:
    return paper_path.read_text(encoding="utf-8")


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Phase runners
# ---------------------------------------------------------------------------

def run_task1_single(entry: dict, output_dir: Path, log: logging.Logger, skip_existing: bool) -> dict:
    """Run Task 1 for a single paper. Returns {paper_id, conference, ok, error, result}."""
    from novelty_assessment.task1_extractor import extract_task1

    paper_id = entry["paper_id"]
    conference = entry["conference"]
    review_type = entry.get("review_type", "human")
    paper_out = output_dir / review_type / conference / paper_id
    task1_path = paper_out / "task1_result.json"

    if skip_existing and task1_path.exists():
        log.info(f"[{conference}/{paper_id}] Task 1 SKIP (exists)")
        return {"paper_id": paper_id, "conference": conference, "ok": True, "error": None,
                "result": json.loads(task1_path.read_text(encoding="utf-8"))}

    try:
        log.info(f"[{conference}/{paper_id}] Task 1 START")
        paper_text = load_paper_text(entry["paper_path"])
        review_text = load_review_text(entry["review_path"])
        task1 = extract_task1(paper_text=paper_text, review_text=review_text, logger=log)
        save_json(task1_path, task1)
        log.info(f"[{conference}/{paper_id}] Task 1 OK")
        return {"paper_id": paper_id, "conference": conference, "ok": True, "error": None, "result": task1}
    except Exception as e:
        log.error(f"[{conference}/{paper_id}] Task 1 FAILED: {e}")
        return {"paper_id": paper_id, "conference": conference, "ok": False, "error": f"Task1: {e}", "result": None}


def _rate_limit_task2() -> None:
    """Enforce rate limiting for Task 2: minimum interval between calls."""
    global _task2_last_call
    with _task2_lock:
        now = time.time()
        elapsed = now - _task2_last_call
        if elapsed < _TASK2_MIN_INTERVAL:
            time.sleep(_TASK2_MIN_INTERVAL - elapsed)
        _task2_last_call = time.time()


def run_task2_single(entry: dict, task1_result: dict, output_dir: Path, log: logging.Logger, skip_existing: bool) -> dict:
    """Run Task 2 for a single paper (rate-limited). Returns {paper_id, conference, ok, error, result}."""
    from novelty_assessment.task2_related_works import retrieve_related_works

    paper_id = entry["paper_id"]
    conference = entry["conference"]
    review_type = entry.get("review_type", "human")
    paper_out = output_dir / review_type / conference / paper_id
    task2_path = paper_out / "task2_result.json"

    if skip_existing and task2_path.exists():
        log.info(f"[{conference}/{paper_id}] Task 2 SKIP (exists)")
        return {"paper_id": paper_id, "conference": conference, "ok": True, "error": None,
                "result": json.loads(task2_path.read_text(encoding="utf-8"))}

    try:
        _rate_limit_task2()
        log.info(f"[{conference}/{paper_id}] Task 2 START")
        task2 = retrieve_related_works(
            task1_result,
            paper_year=entry.get("year"),
            mode="per_contribution",
            logger=log,
        )
        save_json(task2_path, task2)
        log.info(f"[{conference}/{paper_id}] Task 2 OK")
        return {"paper_id": paper_id, "conference": conference, "ok": True, "error": None, "result": task2}
    except Exception as e:
        log.error(f"[{conference}/{paper_id}] Task 2 FAILED: {e}")
        return {"paper_id": paper_id, "conference": conference, "ok": False, "error": f"Task2: {e}", "result": None}


def run_task3_single(entry: dict, task1_result: dict, task2_result: dict, output_dir: Path, log: logging.Logger, skip_existing: bool) -> dict:
    """Run Task 3 for a single paper. Returns {paper_id, conference, ok, error}."""
    from novelty_assessment.task3_judge import (
        extract_abstract_intro_from_text,
        run_task3_verification,
    )

    paper_id = entry["paper_id"]
    conference = entry["conference"]
    review_type = entry.get("review_type", "human")
    paper_out = output_dir / review_type / conference / paper_id
    task3_path = paper_out / "task3_result.json"

    if skip_existing and task3_path.exists():
        log.info(f"[{conference}/{paper_id}] Task 3 SKIP (exists)")
        return {"paper_id": paper_id, "conference": conference, "ok": True, "error": None}

    try:
        log.info(f"[{conference}/{paper_id}] Task 3 START")
        paper_text = load_paper_text(entry["paper_path"])
        paper_context = extract_abstract_intro_from_text(paper_text, max_chars=12000)

        review = task1_result.get("review") or {}
        claims = review.get("novelty_claims") or []
        review_sentences = []
        for idx, claim in enumerate(claims):
            if not isinstance(claim, dict):
                continue
            text = (claim.get("text") or "").strip()
            if not text:
                continue
            sid = claim.get("claim_id") or f"S_{idx + 1:03d}"
            review_sentences.append({"review_sentence_id": str(sid), "text": text})

        related_works = []
        for key in ("candidate_pool_top30", "candidate_pool_topN", "candidate_pool", "candidates"):
            val = task2_result.get(key)
            if isinstance(val, list):
                related_works = val
                break

        if not review_sentences:
            log.warning(f"[{conference}/{paper_id}] No novelty claims for Task 3")
            save_json(task3_path, {"note": "no novelty claims", "verdicts": []})
        else:
            task3 = run_task3_verification(
                review_sentences=review_sentences,
                paper_context=paper_context,
                related_works=related_works,
                logger=log,
            )
            save_json(task3_path, task3)
            log.info(f"[{conference}/{paper_id}] Task 3 OK")

        return {"paper_id": paper_id, "conference": conference, "ok": True, "error": None}
    except Exception as e:
        log.error(f"[{conference}/{paper_id}] Task 3 FAILED: {e}")
        return {"paper_id": paper_id, "conference": conference, "ok": False, "error": f"Task3: {e}"}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run full novelty pipeline (Task 1→2→3) on the 5-conference subset."
    )
    parser.add_argument(
        "--data-root", type=Path, required=True,
        help="Root of the subset data (e.g. /home/25thanh.tk/crawl_data/data_subset)",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path("output/subset_results"),
        help="Output directory (default: output/subset_results)",
    )
    parser.add_argument(
        "--conferences", nargs="*", default=None,
        help="Run only specific conferences (e.g. ICLR_2024 ICML_2025). Default: all 5.",
    )
    parser.add_argument(
        "--review-types", nargs="*", default=["human"],
        help="Review types to process (e.g. human sea). Default: ['human'].",
    )
    parser.add_argument(
        "--share-task2", action="store_true",
        help="Reuse Task 2 (related works) from first review type for all others to save API calls.",
    )
    parser.add_argument("--no-skip", action="store_true", help="Re-run even if outputs exist")
    parser.add_argument(
        "--max-workers", type=int, default=20,
        help="Max concurrent workers for Task 1 and Task 3 (default: 20)",
    )
    parser.add_argument(
        "--task2-workers", type=int, default=1,
        help="Max concurrent workers for Task 2 — keep low due to Semantic Scholar rate limits (default: 1)",
    )
    parser.add_argument("--llm-provider", type=str, help="LLM provider")
    parser.add_argument("--llm-api-key", type=str, help="LLM API key")
    parser.add_argument("--llm-api-endpoint", type=str, help="LLM API endpoint URL")
    parser.add_argument("--llm-model-name", type=str, help="LLM model name")
    parser.add_argument("-v", "--verbose", action="store_true")

    args = parser.parse_args()

    # Set env vars for LLM before any imports that read config
    if args.llm_provider:
        os.environ["LLM_PROVIDER"] = args.llm_provider
    if args.llm_api_key:
        os.environ["LLM_API_KEY"] = args.llm_api_key
    if args.llm_api_endpoint:
        os.environ["LLM_API_ENDPOINT"] = args.llm_api_endpoint
    if args.llm_model_name:
        os.environ["LLM_MODEL_NAME"] = args.llm_model_name

    log = setup_logging(verbose=args.verbose)
    skip_existing = not args.no_skip

    # Discover all papers for selected review types
    selected_confs = [c["name"] for c in CONFERENCES] if not args.conferences else args.conferences
    all_papers = []
    for review_type in args.review_types:
        for conf in CONFERENCES:
            if conf["name"] not in selected_confs:
                continue
            papers = discover_papers(args.data_root, conf, review_type=review_type)
            log.info(f"{conf['name']} ({review_type}): {len(papers)} papers found")
            all_papers.extend(papers)

    log.info(f"Total papers to process: {len(all_papers)}")
    if not all_papers:
        log.error("No papers found. Check --data-root path.")
        sys.exit(1)

    t0 = time.time()
    # Build lookup by (conference, paper_id, review_type)
    entry_map = {(e["conference"], e["paper_id"], e.get("review_type", "human")): e for e in all_papers}

    # ===================================================================
    # PHASE 1: Run Task 1 for ALL papers concurrently (LLM-bound)
    # ===================================================================
    log.info("=" * 60)
    log.info(f"PHASE 1: Extracting claims — {len(all_papers)} papers, {args.max_workers} workers")
    log.info("=" * 60)
    task1_results: Dict[tuple, dict] = {}  # (conf, pid, review_type) -> task1 output
    task1_ok = 0

    with ThreadPoolExecutor(max_workers=args.max_workers) as executor:
        futures = {
            executor.submit(run_task1_single, entry, args.output_dir, log, skip_existing): entry
            for entry in all_papers
        }
        for future in as_completed(futures):
            entry = futures[future]
            key = (entry["conference"], entry["paper_id"], entry.get("review_type", "human"))
            res = future.result()
            if res["ok"] and res["result"] is not None:
                task1_results[key] = res
                task1_ok += 1
            else:
                task1_results[key] = res

    t1 = time.time()
    log.info(f"PHASE 1 COMPLETE: {task1_ok}/{len(all_papers)} succeeded in {t1 - t0:.0f}s")

    # Filter papers that passed Task 1
    task1_passed = [e for e in all_papers if task1_results[(e["conference"], e["paper_id"], e.get("review_type", "human"))]["ok"]]

    # ===================================================================
    # PHASE 2: Run Task 2 for ALL papers (rate-limited Semantic Scholar)
    # ===================================================================
    log.info("=" * 60)
    
    # Determine which entries need Task 2: only primary review type or all?
    if args.share_task2:
        primary_review_type = args.review_types[0] if args.review_types else "human"
        task2_entries = [e for e in task1_passed if e.get("review_type", "human") == primary_review_type]
        log.info(f"PHASE 2: Retrieving related works (--share-task2 mode) — {len(task2_entries)} papers, {args.task2_workers} workers")
    else:
        task2_entries = task1_passed
        log.info(f"PHASE 2: Retrieving related works — {len(task2_entries)} papers, {args.task2_workers} workers")
    
    log.info("=" * 60)
    task2_results: Dict[tuple, dict] = {}
    task2_ok = 0

    with ThreadPoolExecutor(max_workers=args.task2_workers) as executor:
        futures = {}
        for entry in task2_entries:
            key = (entry["conference"], entry["paper_id"], entry.get("review_type", "human"))
            t1_res = task1_results[key]["result"]
            futures[executor.submit(
                run_task2_single, entry, t1_res, args.output_dir, log, skip_existing
            )] = entry

        for future in as_completed(futures):
            entry = futures[future]
            key = (entry["conference"], entry["paper_id"], entry.get("review_type", "human"))
            res = future.result()
            if res["ok"] and res["result"] is not None:
                task2_results[key] = res
                task2_ok += 1
            else:
                task2_results[key] = res
    
    # If sharing Task 2, copy results from primary to other review types
    if args.share_task2:
        primary_review_type = args.review_types[0] if args.review_types else "human"
        for entry in task1_passed:
            rt = entry.get("review_type", "human")
            if rt != primary_review_type:
                # Link to primary review type's Task 2 result
                primary_key = (entry["conference"], entry["paper_id"], primary_review_type)
                if primary_key in task2_results:
                    task2_results[(entry["conference"], entry["paper_id"], rt)] = task2_results[primary_key]

    t2 = time.time()
    log.info(f"PHASE 2 COMPLETE: {task2_ok}/{len(task1_passed)} succeeded in {t2 - t1:.0f}s")

    # Filter papers that passed Task 2
    task2_passed = [e for e in task1_passed if task2_results.get((e["conference"], e["paper_id"], e.get("review_type", "human")), {}).get("ok")]

    # ===================================================================
    # PHASE 3: Run Task 3 for ALL papers concurrently (LLM-bound)
    # ===================================================================
    log.info("=" * 60)
    log.info(f"PHASE 3: Judging novelty — {len(task2_passed)} papers, {args.max_workers} workers")
    log.info("=" * 60)
    task3_ok = 0

    with ThreadPoolExecutor(max_workers=args.max_workers) as executor:
        futures = {}
        for entry in task2_passed:
            key = (entry["conference"], entry["paper_id"], entry.get("review_type", "human"))
            t1_res = task1_results[key]["result"]
            t2_res = task2_results[key]["result"]
            futures[executor.submit(
                run_task3_single, entry, t1_res, t2_res, args.output_dir, log, skip_existing
            )] = entry

        for future in as_completed(futures):
            res = future.result()
            if res["ok"]:
                task3_ok += 1

    t3 = time.time()
    log.info(f"PHASE 3 COMPLETE: {task3_ok}/{len(task2_passed)} succeeded in {t3 - t2:.0f}s")

    # ===================================================================
    # Final summary
    # ===================================================================
    elapsed = time.time() - t0

    task2_passed_keys = {(e["conference"], e["paper_id"], e.get("review_type", "human")) for e in task2_passed}
    results = []
    for entry in all_papers:
        key = (entry["conference"], entry["paper_id"], entry.get("review_type", "human"))
        t1 = task1_results.get(key, {})
        t2 = task2_results.get(key, {})
        review_type = entry.get("review_type", "human")
        task3_path = args.output_dir / review_type / entry["conference"] / entry["paper_id"] / "task3_result.json"
        r = {
            "paper_id": entry["paper_id"],
            "conference": entry["conference"],
            "task1_ok": t1.get("ok", False),
            "task2_ok": t2.get("ok", False),
            "task3_ok": key in task2_passed_keys and task3_path.exists(),
            "error": t1.get("error") or t2.get("error"),
        }
        results.append(r)

    ok1 = sum(1 for r in results if r["task1_ok"])
    ok2 = sum(1 for r in results if r["task2_ok"])
    ok3 = sum(1 for r in results if r["task3_ok"])
    full_ok = sum(1 for r in results if r["task1_ok"] and r["task2_ok"] and r["task3_ok"])
    failed = [r for r in results if r.get("error")]

    batch_summary = {
        "total_papers": len(all_papers),
        "task1_success": ok1,
        "task2_success": ok2,
        "task3_success": ok3,
        "full_pipeline_success": full_ok,
        "failed": len(failed),
        "elapsed_seconds": round(elapsed, 1),
        "failures": failed,
        "results": results,
    }
    summary_path = args.output_dir / "_pipeline_summary.json"
    save_json(summary_path, batch_summary)

    log.info("=" * 60)
    log.info(f"PIPELINE COMPLETE in {elapsed:.0f}s")
    log.info(f"  Total:   {len(all_papers)}")
    log.info(f"  Task 1:  {ok1}/{len(all_papers)}")
    log.info(f"  Task 2:  {ok2}/{len(all_papers)}")
    log.info(f"  Task 3:  {ok3}/{len(all_papers)}")
    log.info(f"  Full OK: {full_ok}/{len(all_papers)}")
    log.info(f"  Failed:  {len(failed)}")
    log.info(f"  Summary: {summary_path}")
    log.info("=" * 60)

    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
