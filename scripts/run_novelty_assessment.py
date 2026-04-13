#!/usr/bin/env python3
"""
CLI entry point for the NCU-based novelty assessment pipeline.

Thin wrapper around :func:`novelty_assessment.pipeline.run_pipeline`.
Handles argument parsing, logging setup, and ``.env`` loading.

Usage
-----
::

    python scripts/run_novelty_assessment.py \\
        --paper data/1BuWv9poWz.mmd \\
        --review data/1BuWv9poWz.txt \\
        --paper-title "Enhancing Transferable Adversarial Attacks on Vision Transformers" \\
        --paper-year 2024 \\
        --output-dir output/novelty/1BuWv9poWz
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# Ensure the project root is importable when running as a script
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from dotenv import load_dotenv  # noqa: E402

from novelty_assessment.pipeline import load_paper_text, run_pipeline  # noqa: E402
from novelty_assessment.phase1_review import load_review_text  # noqa: E402
from paper_novelty_pipeline.services.llm_client import create_llm_client  # noqa: E402


def main() -> None:
    """Parse arguments, initialize services, and run the pipeline."""
    parser = argparse.ArgumentParser(
        description="Run the NCU-based novelty assessment pipeline on a paper + review pair.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--paper", required=True, type=Path,
        help="Path to the paper file (.mmd or .txt)",
    )
    parser.add_argument(
        "--review", required=True, type=Path,
        help="Path to the review file (.json, .txt, or .md)",
    )
    parser.add_argument(
        "--paper-title", default="",
        help="Paper title (extracted from text if not provided)",
    )
    parser.add_argument(
        "--paper-year", type=int, default=None,
        help="Paper publication year (for retrieval time filtering)",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path("output/novelty_assessment"),
        help="Output directory for artifacts (default: output/novelty_assessment)",
    )
    parser.add_argument(
        "--log-level", default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level (default: INFO)",
    )

    args = parser.parse_args()

    # Logging
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    # Load environment variables
    load_dotenv()

    # Load inputs
    paper_text = load_paper_text(args.paper)
    review_text = load_review_text(args.review)

    # Create LLM client
    llm_client = create_llm_client()
    if llm_client is None:
        logging.error("Failed to create LLM client — check .env configuration")
        sys.exit(1)

    # Run pipeline
    report = run_pipeline(
        paper_text=paper_text,
        review_text=review_text,
        paper_title=args.paper_title,
        paper_year=args.paper_year,
        llm_client=llm_client,
        output_dir=args.output_dir,
    )

    # Print summary
    print("\n" + "=" * 60)
    print("NOVELTY ASSESSMENT COMPLETE")
    print("=" * 60)
    print(f"  Overall posture:    {report.overall_posture}")
    print(f"  Contributions:      {len(report.per_contribution)}")
    print(f"  Recommended action: {report.recommended_action}")
    print(f"  Output directory:   {args.output_dir}")
    print(f"  Report:             {args.output_dir / 'phase4' / 'novelty_report.md'}")
    print("=" * 60)


if __name__ == "__main__":
    main()
