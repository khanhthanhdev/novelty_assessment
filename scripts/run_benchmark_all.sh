#!/usr/bin/env bash
# Run multi-model benchmark with automatic human n_reviews detection.
#
# Uses:
#   - output/iclr2024, output/iclr2024_gemini, output/iclr2024_granite, output/iclr2024_SEA
#   - /home/25thanh.tk/paper_data/ICLR_2024/review_json for auto-detecting n_reviews per paper
#
# Usage:
#   ./scripts/run_benchmark_all.sh
#   ./scripts/run_benchmark_all.sh --max-papers 100   # quick test

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

REVIEW_JSON_DIR="${REVIEW_JSON_DIR:-/home/25thanh.tk/paper_data/ICLR_2024/review_json}"

python scripts/multi_model_benchmark.py \
  --dirs output/iclr2024 output/iclr2024_gemini output/iclr2024_granite output/iclr2024_SEA \
  --names default gemini granite sea \
  --phases 1 2 3 \
  --output results/benchmark_comparison \
  --format both \
  --human-review-json-dir "$REVIEW_JSON_DIR" \
  "$@"
