# Benchmark Conclusions from Data

## Scope and sources
This conclusion document is derived from:
- `benchmarks/analysis-output/full-benchmark-report-12figs.md`
- `results/benchmarks/all_conferences_balanced199/` (main balanced benchmark outputs)
- `results/benchmarks/compare/` (p123_shared vs p13 and conference compare summaries)
- `results/benchmarks/ablation/` (policy-ablation JSONs)

Dataset setting used for the main benchmark:
- 5 conferences: ICLR2024, ICLR2025, ICLR2026, ICML2025, Neurlps2025
- 199 papers/conference (balanced), 995 total
- 6 systems (human + 5 models)

---

## 1) High-confidence conclusions

1. **Human–model agreement exists, but is still moderate.**
   - Best claim weighted kappa ≈ **0.2217 (SEA)**.
   - Best paper-level kappa ≈ **0.2040 (Tree)**.
   - Best paper-level correlation ≈ **0.3786 (DeepReview)**.
   These are meaningful but not close to “high agreement” regimes.

2. **No single model dominates all objectives.**
   - **SEA**: strongest claim-level weighted agreement.
   - **DeepReview**: best claim macro-F1 and best paper-level correlation.
   - **Tree**: best paper-level agreement/accuracy on average.

3. **Leaderboard depends on metric choice.**
   Different “best model” outcomes are consistent across the full report and balanced199 outputs; selecting one headline metric can change ranking conclusions.

4. **Ablation policy is a first-order factor, not a minor detail.**
   Across `results/benchmarks/ablation/`, using `max` instead of `top3_relevance` increases scores substantially:
   - Overall average uplift: **ΔNS +0.1695**, **ΔSR +0.3639**, **ΔSSR +0.3645**.
   - Largest policy sensitivity appears in **DeepReview** and **Reviewer2**.

---

## 2) Model-level summary (mean over 5 conferences)

| Model | Claim weighted kappa | Claim macro-F1 | Best-evidence Jaccard | Paper kappa | Paper accuracy | Paper Pearson r |
|---|---:|---:|---:|---:|---:|---:|
| SEA | **0.2217** | 0.3192 | 0.3827 | 0.1610 | 0.4711 | 0.3169 |
| DeepReview | 0.2102 | **0.3323** | **0.4140** | 0.2018 | 0.4694 | **0.3786** |
| Tree | 0.1585 | 0.3283 | 0.3673 | **0.2040** | **0.4889** | 0.3275 |
| CycleReview | 0.1521 | 0.3308 | 0.3704 | 0.1518 | 0.4466 | 0.2991 |
| Reviewer2 | 0.1166 | 0.2932 | 0.3771 | 0.1328 | 0.4313 | 0.2795 |

Interpretation:
- **SEA vs DeepReview** is a tradeoff between agreement-style kappa (SEA) and classification/correlation/evidence overlap (DeepReview).
- **Tree** is strongest for paper-level discrete decisions, but weaker on claim-level weighted agreement.

---

## 3) Conference variability and robustness

- Claim weighted-kappa winners by conference: **DeepReview wins 4/5**, SEA wins ICML2025.
- Macro-F1 winners are split (Tree/CycleReview/DeepReview/SEA), showing metric-specific behavior.
- Conference difficulty (mean claim kappa across models) is lowest in **ICLR2026** and highest in **ICML2025**.

This indicates both **model-specific** and **venue-specific** effects; results should not be generalized from a single conference.

---

## 4) What compare outputs add (`results/benchmarks/compare/`)

### 4.1 p123_shared vs p13 consistency
Comparing `benchmark_<CONF>_6models_p123_shared.csv` vs `benchmark_<CONF>_6models_p13.csv`:
- For all 5 conferences, max absolute difference on core Phase-3 human-vs-model metrics was **0.0**.

Conclusion:
- Under `task2_shared_across_models`, adding Phase-2 to the comparison run does **not** change final Phase-3 summary metrics in these outputs.

### 4.2 Conference compare summaries (SEA/Tree/CycleReview vs human)
Average over conferences (`*_compare.csv`):
- SEA and Tree have higher average mean score than human (+0.208 and +0.133 respectively).
- CycleReview is slightly below human on mean score (-0.033).
- Max-score differences are small/mixed (SEA slightly below human on average, Tree slightly above).

Conclusion:
- Score profile differences are model-dependent and not uniformly favorable on all summary views.

---

## 5) Pipeline-level drivers (from balanced outputs + full report)

- Phase-1 extraction alignment and claim volume differ strongly by model (DeepReview is most verbose and has the highest aligned-claim total).
- Retrieval overlap to human evidence is highest for DeepReview among non-artifact cases.
- Full-report error decomposition indicates **extraction is the largest disagreement source**, with retrieval also materially contributing.

Conclusion:
- The best next gains are likely **upstream** (extraction + retrieval), not only final judge tuning.

---

## 6) Statistical interpretation from the full report

From conference-block inferential analysis in the full report:
- Claim weighted kappa across models: **Friedman p=0.0342** (significant).
- Claim macro-F1 across models: **Friedman p=0.6057** (not significant).

Interpretation:
- Model differences are more reliable for weighted-agreement behavior than for macro-F1 under this 5-block setup.

---

## 7) Label-level risk pattern (important caveat)

The full report shows a stable pattern:
- High recall for **SUPPORTED** claims
- Very low recall for **UNSUPPORTED** claims

Conclusion:
- Systems are biased toward recognizing support more than contradiction/non-support; unsupported-claim detection remains a key reliability gap.

---

## 8) Practical decisions you can make now

1. If you optimize for **claim weighted agreement**: prefer **SEA** (with venue sensitivity in mind).
2. If you optimize for **macro-F1/correlation/evidence overlap**: prefer **DeepReview**.
3. If you optimize for **paper-level discrete agreement/accuracy**: prefer **Tree**.
4. For conservative reporting: use **`top3_relevance`** as default; report `max` only as sensitivity analysis.
5. For roadmap priority: focus on **claim extraction quality** and **retrieval alignment**, then judge calibration.

---

## 9) What you should NOT over-claim

- This is still moderate agreement, not human-level parity.
- Inference uses only 5 conference blocks; significance is informative but still limited in power.
- Aggregation policy can materially inflate outcomes; cross-paper comparisons must control for policy.

---

## Bottom line

The benchmark data consistently supports this conclusion:
**current systems provide useful novelty-assessment signal but are not yet strongly aligned with human judgment; upstream extraction/retrieval quality and conservative aggregation policy dominate the reliability of reported performance.**
