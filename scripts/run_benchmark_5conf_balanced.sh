#!/usr/bin/env bash
# Run balanced multi-conference benchmark using scripts/multi_model_benchmark.py
#
# Default behavior:
# - 5 conferences
# - 6 models
# - equal paper count per conference via --max-papers (default: 199)
# - phases 1/2/3
#
# Usage:
#   bash scripts/run_benchmark_5conf_balanced.sh
#   bash scripts/run_benchmark_5conf_balanced.sh --max-papers 199 --out-dir output/full_conf_results/benchmarks/all_conferences_balanced199

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DATA="${ROOT}/output/full_conf_results"
MODELS=(human sea deepreview reviewer2 cyclereview tree)
CONFS=(ICLR2024 ICLR2025 ICLR2026 ICML2025 Neurlps2025)

MAX_PAPERS=199
OUT_DIR="${DATA}/benchmarks/all_conferences_balanced199"
EXTRA_ARGS=("--task2-shared-across-models")

while [[ $# -gt 0 ]]; do
  case "$1" in
    --max-papers)
      MAX_PAPERS="$2"; shift 2 ;;
    --out-dir)
      OUT_DIR="$2"; shift 2 ;;
    --no-task2-shared)
      EXTRA_ARGS=(); shift ;;
    *)
      EXTRA_ARGS+=("$1"); shift ;;
  esac
done

mkdir -p "$OUT_DIR"

echo "=== Balanced 5-conference benchmark ==="
echo "max_papers per conference: ${MAX_PAPERS}"
echo "output: ${OUT_DIR}"

for CONF in "${CONFS[@]}"; do
  DIRS=()
  for M in "${MODELS[@]}"; do
    DIRS+=("${DATA}/${M}/${CONF}")
  done

  echo "--- ${CONF} ---"
  python "${ROOT}/scripts/multi_model_benchmark.py" \
    --dirs "${DIRS[@]}" \
    --names "${MODELS[@]}" \
    --phases 1 2 3 \
    --max-papers "${MAX_PAPERS}" \
    --output "${OUT_DIR}/benchmark_${CONF}_6models" \
    --format both \
    "${EXTRA_ARGS[@]}"
done

echo "Done. Files written to ${OUT_DIR}"