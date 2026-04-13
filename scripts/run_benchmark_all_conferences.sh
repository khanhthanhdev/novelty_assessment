#!/usr/bin/env bash
# Run multi_model_benchmark.py for 5 conferences × 6 models.
# Output goes to output/full_conf_results/benchmarks/all_conferences/
#
# Usage:
#   bash scripts/run_benchmark_all_conferences.sh
#   bash scripts/run_benchmark_all_conferences.sh --phases 1 3          # skip phase 2
#   bash scripts/run_benchmark_all_conferences.sh --task2-shared         # share task2 across models

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DATA="${ROOT}/output/full_conf_results"
OUT="${DATA}/benchmarks/all_conferences"
mkdir -p "$OUT"

MODELS=(human sea deepreview reviewer2 cyclereview tree)
CONFERENCES=(ICLR2024 ICLR2025 ICLR2026 ICML2025 Neurlps2025)

# Default: phases 1 2 3 with task2 shared across models
PHASES="1 2 3"
EXTRA_ARGS=("--task2-shared-across-models")

# Parse optional overrides
while [[ $# -gt 0 ]]; do
    case "$1" in
        --phases)
            shift; PHASES=""
            while [[ $# -gt 0 && "$1" =~ ^[0-9]+$ ]]; do
                PHASES="$PHASES $1"; shift
            done
            PHASES="${PHASES# }"
            ;;
        --task2-shared)
            EXTRA_ARGS+=("--task2-shared-across-models"); shift
            ;;
        --no-task2-shared)
            EXTRA_ARGS=(); shift
            ;;
        *)
            EXTRA_ARGS+=("$1"); shift
            ;;
    esac
done

echo "=== Multi-model benchmark: ${#CONFERENCES[@]} conferences × ${#MODELS[@]} models ==="
echo "    Phases: ${PHASES}"
echo "    Output: ${OUT}"
echo ""

for CONF in "${CONFERENCES[@]}"; do
    echo "────────────────────────────────────────────────────"
    echo "  Conference: ${CONF}"
    echo "────────────────────────────────────────────────────"

    DIRS=()
    NAMES=()
    SKIP=false
    for MODEL in "${MODELS[@]}"; do
        DIR="${DATA}/${MODEL}/${CONF}"
        if [[ ! -d "$DIR" ]]; then
            echo "  WARNING: missing ${DIR}, skipping ${CONF}"
            SKIP=true
            break
        fi
        DIRS+=("$DIR")
        NAMES+=("$MODEL")
    done

    if $SKIP; then
        continue
    fi

    python "${ROOT}/scripts/multi_model_benchmark.py" \
        --dirs "${DIRS[@]}" \
        --names "${NAMES[@]}" \
        --phases ${PHASES} \
        --output "${OUT}/benchmark_${CONF}_6models" \
        --format both \
        --verbose \
        "${EXTRA_ARGS[@]}"

    echo ""
done

echo "=== All conferences done. Results in ${OUT}/ ==="
ls -la "${OUT}/"
