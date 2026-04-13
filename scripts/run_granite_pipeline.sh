#!/usr/bin/env bash
# Run Task 1, 2, and 3 with LLM (Granite) reviews from SEA/results_granite.
# Paper content is from the same ICLR_2024 paper dir; only the review source changes.
# Optionally reuses task2 from human run (output/iclr2024) to avoid duplicate Semantic Scholar calls.
#
# Usage (from novelty_vefification or repo root):
#   ./scripts/run_granite_pipeline.sh
#   ./scripts/run_granite_pipeline.sh --paper-ids 07xuZw59uB 0H6DFoZZXZ
#   ./scripts/run_granite_pipeline.sh --no-reuse-task2   # run task2 instead of reusing

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

# Paths (relative to novelty_vefification after cd "$REPO_ROOT")
# Paper content: often at workspace root under paper_data/
PAPER_DIR="${PAPER_DIR:-../paper_data/ICLR_2024/paper_nougat_mmd}"
GRANITE_REVIEW_DIR="${GRANITE_REVIEW_DIR:-../SEA/results_gemini}"

if [[ ! -d "$PAPER_DIR" ]]; then
  echo "Error: Paper dir not found: $PAPER_DIR (set PAPER_DIR to override)" >&2
  exit 1
fi
if [[ ! -d "$GRANITE_REVIEW_DIR" ]]; then
  echo "Error: Granite review dir not found: $GRANITE_REVIEW_DIR (set GRANITE_REVIEW_DIR to override)" >&2
  exit 1
fi

NO_REUSE_TASK2=""
PYTHON_ARGS=()
for arg in "$@"; do
  if [[ "$arg" == "--no-reuse-task2" ]]; then
    NO_REUSE_TASK2=1
  else
    PYTHON_ARGS+=("$arg")
  fi
done

REUSE_TASK2_FROM=""
if [[ -z "$NO_REUSE_TASK2" ]] && [[ -d "output/iclr2024" ]]; then
  REUSE_TASK2_FROM="--reuse-task2-from output/iclr2024"
fi

CMD=(python scripts/run_task1_task2_iclr2024.py
  --paper-dir "$PAPER_DIR"
  --review-dir "$GRANITE_REVIEW_DIR"
  --output-dir output/iclr2024_gemini
  --run-task3
)
[[ -n "$REUSE_TASK2_FROM" ]] && CMD+=( $REUSE_TASK2_FROM )
exec "${CMD[@]}" "${PYTHON_ARGS[@]}"
