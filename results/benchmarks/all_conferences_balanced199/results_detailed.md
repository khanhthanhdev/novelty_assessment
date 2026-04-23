# Detailed Results Analysis (Balanced 5-Conference Session)

## Setup recap
- Conferences: ICLR2024, ICLR2025, ICLR2026, ICML2025, Neurlps2025
- Models: human, sea, deepreview, reviewer2, cyclereview, tree
- Balanced sample: **199 papers per conference** (995 total)
- Script: `scripts/multi_model_benchmark.py` with phases 1/2/3 and `--task2-shared-across-models`

---

## 1) Main claim-level agreement (human vs model)

| Model | Weighted kappa (mean±std) | Macro-F1 (mean±std) | BE-Jaccard (mean±std) | Total aligned claims |
|---|---:|---:|---:|---:|
| SEA | **0.2217 ± 0.0878** | 0.3192 ± 0.0507 | 0.3827 ± 0.0358 | 2461 |
| DeepReview | 0.2102 ± **0.0303** | **0.3323 ± 0.0184** | **0.4140 ± 0.0264** | 3952 |
| Reviewer2 | 0.1166 ± 0.0379 | 0.2932 ± 0.0212 | 0.3771 ± 0.0297 | 2833 |
| CycleReview | 0.1521 ± 0.0353 | 0.3308 ± 0.0281 | 0.3704 ± 0.0272 | 3453 |
| Tree | 0.1585 ± 0.0487 | 0.3283 ± 0.0230 | 0.3673 ± 0.0267 | 3235 |

### Interpretation
- **SEA** gives the highest mean weighted kappa.
- **DeepReview** gives the highest macro-F1 and best-evidence overlap, and is the most stable across conferences.
- Best-evidence overlap remains moderate overall (~0.37–0.41), suggesting partial but not strong convergence to human evidence sets.

---

## 2) Conference-wise behavior

### Human-vs-model claim-level weighted kappa

| Conference | SEA | DeepReview | Reviewer2 | CycleReview | Tree |
|---|---:|---:|---:|---:|---:|
| ICLR2024 | 0.1799 | 0.1982 | 0.1476 | 0.1195 | 0.1558 |
| ICLR2025 | 0.2111 | 0.2261 | 0.0466 | 0.2183 | 0.1785 |
| ICLR2026 | 0.1280 | 0.1714 | 0.1493 | 0.1281 | 0.1140 |
| ICML2025 | **0.3875** | 0.1953 | 0.1085 | 0.1567 | 0.2395 |
| Neurlps2025 | 0.2022 | **0.2598** | 0.1308 | 0.1378 | 0.1046 |

### Human-vs-model claim-level macro-F1

| Conference | SEA | DeepReview | Reviewer2 | CycleReview | Tree |
|---|---:|---:|---:|---:|---:|
| ICLR2024 | 0.2970 | 0.3505 | 0.3107 | 0.3013 | **0.3689** |
| ICLR2025 | 0.2610 | 0.3133 | 0.2749 | **0.3646** | 0.3254 |
| ICLR2026 | 0.2914 | **0.3570** | 0.2977 | 0.3520 | 0.3300 |
| ICML2025 | **0.4074** | 0.3133 | 0.2632 | 0.3421 | 0.3186 |
| Neurlps2025 | **0.3391** | 0.3275 | 0.3193 | 0.2938 | 0.2985 |

### Interpretation
- DeepReview wins weighted-kappa in 4/5 conferences; SEA dominates ICML2025.
- Macro-F1 winners are split across multiple models, indicating metric-dependent leadership.
- Reviewer2 has a notable weakness on ICLR2025 (weighted kappa 0.0466).

---

## 3) Stage diagnostics (why differences appear)

### Phase 1 (extraction) averages, human-vs-model
- Claim overlap (ROUGE-L): DeepReview 0.2044 (highest), Reviewer2 0.1776 (lowest)
- Core-task similarity: DeepReview 0.7332 (highest)
- Stance JSD: Reviewer2 0.0150 (closest to human stance distribution)

### Claim volume effect
- Human mean claims/paper: **5.080**
- DeepReview mean claims/paper: **8.276** (much higher)

This likely increases alignment opportunities (more claim candidates), helping DeepReview on macro-F1 and aligned-claim count.

### Phase 2 (retrieval) averages, human-vs-model
- Jaccard@30: DeepReview 0.3579 (best non-trivial), SEA 0.3211, CycleReview 0.3123
- Spearman rank: DeepReview 0.7515 (best non-trivial)
- Tree is 1.0 / 1.0 due shared Task2 setup (expected artifact)

---

## 4) Coverage and decisiveness

| Model | Success coverage | Decisive coverage | Gap |
|---|---:|---:|---:|
| human | 0.9741 | 0.6123 | 0.3617 |
| sea | 0.9685 | **0.6615** | **0.3070** |
| deepreview | 0.9662 | 0.5939 | 0.3723 |
| reviewer2 | 0.9588 | 0.5952 | 0.3636 |
| cyclereview | 0.9692 | 0.6062 | 0.3631 |
| tree | 0.9677 | 0.6377 | 0.3300 |

### Interpretation
- All models process most claims successfully (~0.96–0.97).
- Pair-failure is 0 for all models.
- The main bottleneck is conversion from “processable” to “decisive.”
- SEA has the strongest decisive-rate profile.

---

## 5) Multi-rater paper-level agreement

- Fleiss’ kappa by conference: 0.1626, 0.1499, 0.1637, 0.1376, 0.1753
- Krippendorff alpha by conference: 0.2786, 0.3713, 0.3191, 0.3793, 0.3507
- Means: Fleiss = **0.1578**, Krippendorff = **0.3398**

Interpretation: non-zero but modest cross-rater agreement at paper level.

---

## 6) Policy sensitivity (ablation context)

From ablation inferential outputs (`analysis-output/tables/ablation_inferential_max_vs_top3.csv`):
- `max - top3_relevance` mean uplift:
  - NS: +0.161
  - SR: +0.351
  - SSR: +0.351
- All comparisons are strongly significant after BH correction (q-values extremely small).

Interpretation: `max` substantially inflates support-oriented outcomes; `top3_relevance` is the more conservative reporting default.

---

## 7) Practical takeaway

- If prioritizing **highest weighted agreement** to human labels: SEA is strongest on average.
- If prioritizing **macro-F1 + evidence-set alignment stability**: DeepReview is strongest.
- Retrieval and extraction behavior strongly shape downstream verification metrics; report phase-wise diagnostics together with final agreement numbers.
