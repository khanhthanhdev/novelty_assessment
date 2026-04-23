# Complete Data Report: Novelty Assessment (Human vs LLM Reviewers)

## 1) Objective
This report analyzes benchmark outputs to answer:

1. How closely do LLM-based novelty reviewers match human reviews?
2. Which models are strongest under different evaluation goals?
3. How stable are results across conferences?
4. Which parts of the pipeline most affect final human alignment?

---

## 2) Data sources used
- `results/benchmarks/all_conferences_balanced199/summary_5conf_balanced199.json`
- `results/benchmarks/all_conferences_balanced199/summary_human_vs_models_balanced199.csv`
- `results/benchmarks/all_conferences_balanced199/results_detailed.md`
- `results/benchmarks/all_conferences_balanced199/benchmark_*_6models.csv`
- `results/benchmarks/compare/*_compare.csv`
- `results/benchmarks/compare/benchmark_*_6models_p123_shared.csv`
- `results/benchmarks/compare/benchmark_*_6models_p13.csv`
- `results/benchmarks/ablation/*_ablation.json`

---

## 3) Benchmark setup
- Conferences: **ICLR2024, ICLR2025, ICLR2026, ICML2025, Neurlps2025**
- Sample size: **199 papers per conference** (balanced), total **995** papers
- Raters/models: **human, sea, deepreview, reviewer2, cyclereview, tree**
- Pipeline setting: `task2_shared_across_models = true`

Interpretation note: all metrics below are **human-vs-model** agreement/overlap unless stated otherwise.

---

## 4) Headline results: human vs LLMs

### 4.1 Claim-level agreement and evidence overlap (mean over 5 conferences)
| Model | Weighted kappa | Macro-F1 | Best-evidence Jaccard | Aligned claims total |
|---|---:|---:|---:|---:|
| **SEA** | **0.2217** | 0.3192 | 0.3827 | 2461 |
| **DeepReview** | 0.2102 | **0.3323** | **0.4140** | **3952** |
| Reviewer2 | 0.1166 | 0.2932 | 0.3771 | 2833 |
| CycleReview | 0.1521 | 0.3308 | 0.3704 | 3453 |
| Tree | 0.1585 | 0.3283 | 0.3673 | 3235 |

### 4.2 Paper-level agreement (mean over 5 conferences)
| Model | Cohen kappa | Accuracy | Pearson r | Spearman rho | MAE (lower better) |
|---|---:|---:|---:|---:|---:|
| SEA | 0.1610 | 0.4711 | 0.3169 | 0.3001 | 0.6957 |
| **DeepReview** | 0.2018 | 0.4694 | **0.3786** | **0.3474** | 0.6780 |
| Reviewer2 | 0.1328 | 0.4313 | 0.2795 | 0.3103 | 0.7333 |
| CycleReview | 0.1518 | 0.4466 | 0.2991 | 0.2951 | 0.7216 |
| **Tree** | **0.2040** | **0.4889** | 0.3275 | 0.3335 | **0.6725** |

### 4.3 Immediate conclusions
- **Human–LLM agreement is real but moderate** (kappa values roughly 0.12–0.22 claim-level, 0.13–0.20 paper-level).
- **No single model dominates all metrics**:
  - **SEA** best on claim weighted kappa.
  - **DeepReview** best on macro-F1, evidence overlap, and correlation metrics.
  - **Tree** best on paper-level discrete agreement/accuracy and MAE.

---

## 5) Variability and robustness across conferences

### 5.1 Winner counts by conference (5 conferences)
- Claim weighted kappa: **DeepReview wins 4/5**, SEA 1/5.
- Claim macro-F1: SEA 2/5, Tree 1/5, CycleReview 1/5, DeepReview 1/5.
- Paper Cohen kappa: Tree 2/5, DeepReview 2/5, CycleReview 1/5.
- Paper accuracy: Tree 2/5, SEA 2/5, DeepReview 1/5.
- Paper Pearson: DeepReview 3/5, Tree 1/5, SEA 1/5.

### 5.2 Conference-level difficulty (mean across models)
| Conference | Claim weighted kappa | Claim macro-F1 | Paper kappa | Paper acc | Paper Pearson |
|---|---:|---:|---:|---:|---:|
| ICLR2026 | 0.1382 | 0.3256 | 0.1739 | 0.4522 | 0.2714 |
| ICLR2024 | 0.1602 | 0.3257 | 0.1560 | 0.4259 | 0.2756 |
| Neurlps2025 | 0.1670 | 0.3156 | 0.1873 | 0.4863 | 0.3434 |
| ICLR2025 | 0.1761 | 0.3078 | 0.1591 | 0.4509 | 0.3680 |
| ICML2025 | 0.2175 | 0.3289 | 0.1750 | 0.4920 | 0.3431 |

Conclusion: venue effects are non-trivial; single-conference claims are risky.

---

## 6) Human comparison at pipeline stages (why models differ)

### 6.1 Phase-1 extraction alignment (human vs model means)
| Model | Core-task similarity | Claim overlap | Stance JSD (lower better) | Claims per paper |
|---|---:|---:|---:|---:|
| SEA | 0.7095 | 0.1941 | 0.0657 | 2.9528 |
| **DeepReview** | **0.7332** | **0.2044** | 0.0899 | **8.2764** |
| Reviewer2 | 0.7154 | 0.1776 | **0.0150** | 3.5055 |
| CycleReview | 0.7113 | 0.2000 | 0.0466 | 6.3246 |
| Tree | 0.7212 | 0.1998 | 0.0308 | 4.1025 |

### 6.2 Phase-2 retrieval alignment (human vs model means)
| Model | Jaccard@30 | Spearman |
|---|---:|---:|
| SEA | 0.3211 | 0.7434 |
| **DeepReview** | **0.3579** | **0.7515** |
| Reviewer2 | 0.3312 | 0.7425 |
| CycleReview | 0.3123 | 0.7494 |
| Tree | 1.0000 | 1.0000 *(artifact from shared task2 setting)* |

Interpretation:
- DeepReview’s stronger extraction + retrieval alignment helps its macro-F1 and evidence overlap.
- DeepReview is more verbose (high claims/paper), creating more opportunities for aligned claims.

---

## 7) Coverage and decisiveness (human vs LLM behavior)

Average over conferences:

| Rater | Attempt coverage | Success coverage | Decisive coverage | Pair failure |
|---|---:|---:|---:|---:|
| human | 0.9741 | 0.9741 | 0.6123 | 0.0000 |
| SEA | 0.9685 | 0.9685 | **0.6615** | 0.0000 |
| DeepReview | 0.9662 | 0.9662 | 0.5939 | 0.0000 |
| Reviewer2 | 0.9588 | 0.9588 | 0.5952 | 0.0000 |
| CycleReview | 0.9692 | 0.9692 | 0.6062 | 0.0000 |
| Tree | 0.9677 | 0.9677 | 0.6377 | 0.0000 |

Conclusions:
- All models can process most claims (high success coverage).
- Main bottleneck is not processing failure; it is converting processed claims into decisive evidence judgments.
- SEA has the highest decisive coverage among LLMs.

---

## 8) Compare-track findings (`results/benchmarks/compare`)

### 8.1 p123_shared vs p13 consistency
Across all 5 conferences, comparing `benchmark_<CONF>_6models_p123_shared.csv` vs `benchmark_<CONF>_6models_p13.csv`:
- Maximum absolute difference on core phase-3 human-vs-model metrics = **0.0**.

Conclusion: in this setup, adding phase-2 in compare runs did not change final phase-3 summary metrics.

### 8.2 Human delta summaries (SEA/Tree/CycleReview)
Mean across conferences from `*_compare.csv`:
- SEA: mean-score delta vs human = **+0.2084**, max-score delta = **-0.0283**
- Tree: mean-score delta vs human = **+0.1330**, max-score delta = **+0.0451**
- CycleReview: mean-score delta vs human = **-0.0325**, max-score delta = **-0.0563**

Interpretation: relative to human aggregate score summaries, SEA and Tree are stronger than CycleReview on mean score; max-score behavior is mixed.

---

## 9) Ablation: scoring policy sensitivity (`results/benchmarks/ablation`)

Comparing `max` vs `top3_relevance` policy over all model-conference ablation JSONs:
- Overall mean uplift from using `max`:
  - **ΔNS = +0.1695**
  - **ΔSR = +0.3639**
  - **ΔSSR = +0.3645**
  - **Δmean_score = +0.6781**

By model, largest SR/SSR inflation appears in DeepReview and Reviewer2.

Conclusion:
- Aggregation policy materially changes reported novelty outcomes.
- `top3_relevance` is better as a conservative default; `max` should be sensitivity analysis only.

---

## 10) Statistical context and caution
(From prior full-report inferential analysis referenced in project outputs)
- Claim weighted kappa across models: Friedman **p = 0.0342** (significant at conference-block level).
- Claim macro-F1 across models: Friedman **p = 0.6057** (not significant).

Interpretation:
- Agreement-style differences are more defensible than macro-F1 differences in this 5-conference setting.

---

## 11) Model-by-model reading (human comparison lens)
- **SEA**: best weighted agreement with human labels; strong decisiveness; more variable across conferences.
- **DeepReview**: strongest macro-F1/evidence overlap/correlation; most stable claim-kappa; highest aligned-claim count.
- **Tree**: strongest paper-level discrete agreement/accuracy and MAE; weaker claim-level weighted agreement.
- **CycleReview**: competitive macro-F1 but weaker aggregate score deltas vs human.
- **Reviewer2**: generally weakest aggregate agreement profile; still moderate evidence-overlap level.

---

## 12) Practical recommendations
1. If your KPI is **human-like claim weighted agreement**: choose **SEA**.
2. If KPI is **macro-F1 + evidence alignment + continuous paper-score correlation**: choose **DeepReview**.
3. If KPI is **paper-level discrete decision matching**: choose **Tree**.
4. Always report the **aggregation policy**; default to `top3_relevance` for conservative claims.
5. Prioritize improvements in **phase-1 extraction** and **phase-2 retrieval** before only tuning phase-3 judgment.

---

## 13) Limitations
- Only 5 conference blocks for inferential claims.
- Agreement remains moderate; not evidence of human-level parity.
- Some pipeline settings introduce artifacts (e.g., Tree retrieval under shared task2).
- Score inflation risk under `max` policy can distort model comparisons.

---

## 14) Final conclusion
The data consistently shows that LLM reviewers provide useful novelty-assessment signal, but **none fully reproduces human review behavior**.

- **SEA** is closest on weighted agreement,
- **DeepReview** is strongest on classification/evidence/correlation consistency,
- **Tree** is strongest on paper-level discrete agreement.

For reliable deployment and reporting, use conservative aggregation (`top3_relevance`) and focus roadmap work on upstream extraction and retrieval quality, where most human-alignment loss originates.
