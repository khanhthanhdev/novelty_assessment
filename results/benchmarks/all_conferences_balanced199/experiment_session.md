# Experiment Session: 5-Conference Multi-Model Benchmark (Balanced)

## Objective
Run `scripts/multi_model_benchmark.py` on a balanced multi-conference dataset and compute phase-wise agreement metrics, including coverage stats and best-evidence overlap.

## Requested setup
- Conferences: `ICLR2024`, `ICLR2025`, `ICLR2026`, `ICML2025`, `Neurlps2025`
- Models: `human`, `sea`, `deepreview`, `reviewer2`, `cyclereview`, `tree`
- Target: 200 papers per conference with equal distribution

## Effective setup used
Strict six-model intersection yields **199 common papers** for `ICML2025`.
To keep equal distribution across all five conferences, we used:
- **199 papers per conference**
- Total: **995 paper instances**
- Phases: `1 2 3`
- `--task2-shared-across-models` enabled

## Command pattern
```bash
python scripts/multi_model_benchmark.py \
  --dirs output/full_conf_results/human/<CONF> \
         output/full_conf_results/sea/<CONF> \
         output/full_conf_results/deepreview/<CONF> \
         output/full_conf_results/reviewer2/<CONF> \
         output/full_conf_results/cyclereview/<CONF> \
         output/full_conf_results/tree/<CONF> \
  --names human sea deepreview reviewer2 cyclereview tree \
  --phases 1 2 3 \
  --max-papers 199 \
  --task2-shared-across-models \
  --output output/full_conf_results/benchmarks/all_conferences_balanced199/benchmark_<CONF>_6models \
  --format both
```

## Key outputs
- Per-conference benchmark JSON/CSV:
  - `benchmark_ICLR2024_6models.{json,csv}`
  - `benchmark_ICLR2025_6models.{json,csv}`
  - `benchmark_ICLR2026_6models.{json,csv}`
  - `benchmark_ICML2025_6models.{json,csv}`
  - `benchmark_Neurlps2025_6models.{json,csv}`
- Aggregate summary:
  - `summary_5conf_balanced199.json`
  - `summary_human_vs_models_balanced199.csv`

## Main metrics (mean over 5 conferences, human-vs-model claim level)
- SEA: weighted kappa **0.2217**, macro-F1 0.3192, BE-Jaccard 0.3827
- DeepReview: weighted kappa 0.2102, macro-F1 **0.3323**, BE-Jaccard **0.4140**
- Reviewer2: weighted kappa 0.1166, macro-F1 0.2932, BE-Jaccard 0.3771
- CycleReview: weighted kappa 0.1521, macro-F1 0.3308, BE-Jaccard 0.3704
- Tree: weighted kappa 0.1585, macro-F1 0.3283, BE-Jaccard 0.3673

## Coverage diagnostics (mean over conferences)
- Claim attempt/success/evidence coverage: ~0.959 to 0.974 across models
- Decisive coverage: ~0.594 to 0.662
- Pair failure rate: 0.000 for all models

## Multi-rater paper-level agreement (mean over conferences)
- Fleiss' kappa: **0.1578**
- Krippendorff alpha (ordinal): **0.3398**
