# Improvement Plan: Novelty Assessment Pipeline

Based on critical review of METRICS.md and codebase analysis.

---

## Priority 1 — Critical Fixes (High Impact, Required for Publication)

### 1.1 Replace `max` Aggregation Default → `top-k relevance-weighted mean`

**Problem**: With ~30 candidates, `max` inflates support (79% false-positive rate at p=0.05).

**Files to change**:
- `novelty_assessment/task3_judge.py` → `_aggregate_scores()` (line 560–574)
- `novelty_assessment/task3_judge.py` → `run_task3_verification()` default param (line 97)

**Plan**:
```
1. Add new policy "top3_relevance" to _aggregate_scores():
   - Sort pair_results by retrieval relevance_score (from task2)
   - Take top-3 most relevant papers
   - Compute weighted mean: Σ(score_i × relevance_i) / Σ(relevance_i)

2. Thread `relevance_score` from task2 candidates into task3 pair_results
   - Currently task3 receives related_works but doesn't carry relevance_score
   - Add relevance_score field to _normalize_related_works() output

3. Change default aggregate_policy from "max" to "top3_relevance"

4. Keep "max", "mean", "weighted" for ablation reporting

5. Add sensitivity analysis script:
   scripts/ablation_aggregation.py
   - Recompute final_scores under all 4 policies
   - Report NS/SR/SSR under each policy
   - Output: output/ablation_aggregation.json
```

### 1.2 Separate 5-Level Scale → Two-Axis Rubric

**Problem**: Current scale conflates correctness, calibration, and uncertainty.

**Files to change**:
- `novelty_assessment/task3_judge.py` → `TASK3_INSTRUCTION_PROMPT` (line 25–49)
- `novelty_assessment/task3_judge.py` → `LABEL_SCORE_MAP` (line 14–20)
- `novelty_assessment/task3_judge.py` → `_normalize_judge_output()` (line 380–423)

**Plan**:
```
1. New output schema for Task 3 judge:
   {
     "review_sentence_id": "S_001",
     "related_paper_id": "B_003",
     "classification": {"claim": 1, "proof": 0},
     "stance_alignment": "aligned | partial | contradicted | insufficient",
     "calibration": "accurate | overstated | understated | N/A",
     "explanation": "..."
   }

2. Axis 1 — Evidence Support (primary):
   - "aligned"       → reviewer's claim matches evidence
   - "partial"       → some relation but not conclusive
   - "insufficient"  → not enough evidence to judge
   - "contradicted"  → evidence contradicts reviewer

3. Axis 2 — Calibration (secondary, for analysis only):
   - "accurate"     → reviewer's strength of claim matches evidence
   - "overstated"   → reviewer claims too strongly
   - "understated"  → reviewer should have been stronger
   - "N/A"          → not applicable (insufficient evidence)

4. For backward compatibility, compute legacy score:
   EVIDENCE_SCORE_MAP = {
     "aligned": 2, "partial": 1, "insufficient": 0, "contradicted": -2
   }

5. Update _normalize_judge_output() to handle both old and new schemas
```

### 1.3 Fix "Agreement" Metric → Claim-Level Metrics

**Problem**: `Agreement = 1 - |NS_h - NS_s|` is invalid (identical means ≠ agreement).

**Files to change**:
- `scripts/compare_human_llm_scores.py` → add claim-level confusion matrix
- `scripts/multi_model_benchmark.py` → replace Agreement metric

**Plan**:
```
1. Remove Agreement NS metric from comparison output

2. Add claim-level confusion matrix:
   - For each aligned claim pair (human_claim, llm_claim):
     → compare final_score labels
   - Output: 5×5 confusion matrix per model pair

3. Add weighted Cohen's κ (quadratic weights for ordinal scale):
   - Use sklearn.metrics.cohen_kappa_score(weights='quadratic')
   - Already have cohen_kappa in multi_model_benchmark.py → switch to weighted

4. Add macro-F1 at claim level:
   - For each label class, compute F1
   - Average across classes

5. Add bootstrap CIs (n=1000):
   - Resample papers with replacement
   - Compute κ, F1 for each bootstrap sample
   - Report 95% CI
```

---

## Priority 2 — Methodological Improvements (Medium Impact)

### 2.1 Handle Positive vs Negative Novelty Claims Asymmetrically

**Problem**: A prior paper can refute novelty but cannot prove it. Treating both directions equally is logically flawed.

**Files to change**:
- `novelty_assessment/task3_judge.py` → `TASK3_INSTRUCTION_PROMPT`
- `novelty_assessment/task3_judge.py` → `_aggregate_scores()`

**Plan**:
```
1. Use stance from Task 1 to determine claim polarity:
   - not_novel / somewhat_novel → "negative novelty claim" (existential check)
   - novel → "positive novelty claim" (absence check)
   - unclear → treat as negative by default

2. For negative claims (reviewer says "not novel"):
   - Keep current approach: find prior work that supports this
   - One strong match is sufficient (max-like, but top-3 weighted)

3. For positive claims (reviewer says "novel"):
   - Cannot be "proven" by finding a prior paper
   - Instead: label = "no_contradicting_evidence" if no strong prior found
   - Separate reporting: do NOT mix into same aggregate

4. Add stance_polarity field to aggregated output
5. Report NS/SR/SSR separately for positive vs negative claims
```

### 2.2 Fair Human Baseline Comparison

**Problem**: 3–7 merged human reviews vs 1 LLM review is unfair.

**Files to change**:
- `scripts/multi_model_benchmark.py` → `run_benchmark()`, per-paper logic
- New script: `scripts/fair_comparison.py`

**Plan**:
```
1. Add "1-vs-1" comparison mode:
   - For each paper, sample 1 human review randomly
   - Run Task 1 extraction on that single review
   - Compare with single LLM review
   - Repeat 10× with different random seeds, report mean + std

2. Add "k-vs-k" comparison mode:
   - Generate k LLM reviews per paper (different prompts/temperatures)
   - Merge k LLM reviews the same way human reviews are merged
   - Compare merged-human vs merged-LLM

3. Implementation in scripts/fair_comparison.py:
   - --mode 1v1 | kvk
   - --n-samples 10 (for 1v1 bootstrapping)
   - --k 3 (for kvk mode)
   - Output: fair_comparison_results.json
```

### 2.3 Stage-Wise Error Decomposition

**Problem**: Low κ could come from extraction, retrieval, or judge errors — no way to tell currently.

**Plan**:
```
New script: scripts/error_decomposition.py

1. Extraction error:
   - Use ROUGE-L matching between human and LLM extracted claims
   - Report: % claims that failed to match (FP + FN)

2. Retrieval error:
   - For papers where human and LLM extract similar claims,
     compare candidate pools (Jaccard@30)
   - Report: % claims where relevant prior work was missed

3. Judge error:
   - For papers with same claims AND same candidate pool,
     compare judge labels
   - This isolates the LLM judge's contribution to disagreement

4. Output attribution table:
   | Stage       | Contribution to total disagreement |
   |-------------|-----------------------------------|
   | Extraction  | X%                                |
   | Retrieval   | Y%                                |
   | Judging     | Z%                                |
```

---

## Priority 3 — Robustness & Validation (Lower Priority, Strengthens Paper)

### 3.1 Candidate Pool Size Sensitivity

```
New script: scripts/sensitivity_pool_size.py
- Rerun Task 3 with pool sizes: 5, 10, 15, 20, 25, 30, 50
- For each size, compute NS/SR/SSR
- Plot: score inflation vs pool size curve
- Expect: monotonic increase with max policy, stable with top3_relevance
```

### 3.2 False-Support Stress Test

```
New script: scripts/stress_test_decoy.py
- Inject N random/irrelevant papers into candidate pool
- Run Task 3 judge on these decoy papers
- Measure false-positive rate per N decoys
- Validates: how robust is the judge to noise?
```

### 3.3 Prompt Sensitivity Analysis

```
New script: scripts/sensitivity_prompt.py
- Vary Task 3 judge prompt (3 variations)
- Vary temperature: [0.0, 0.3, 0.5]
- Report: variance of NS/SR/SSR across variations
- Goal: show pipeline is robust to prompt engineering
```

### 3.4 Bootstrap Confidence Intervals

```
Add to scripts/multi_model_benchmark.py:
- For all reported metrics (κ, NS, SR, SSR, F1):
  → Resample papers 1000× with replacement
  → Report: metric ± 95% CI
- Flag any metric where CI crosses significance threshold
```

---

## Implementation Order

```
Phase A (Week 1-2): Critical fixes
  A1. Thread relevance_score through task3 → add top3_relevance policy
  A2. Update judge prompt to two-axis rubric (with backward compat)
  A3. Replace Agreement metric with weighted κ + confusion matrix + bootstrap CI

Phase B (Week 3-4): Methodological improvements
  B1. Positive/negative claim asymmetry
  B2. Fair 1-vs-1 comparison script
  B3. Error decomposition script

Phase C (Week 5-6): Robustness
  C1. Pool size sensitivity
  C2. Decoy stress test
  C3. Prompt sensitivity
  C4. Bootstrap CIs for all metrics

Phase D (Week 7): Documentation
  D1. Update METRICS.md with new metric definitions
  D2. Narrow claims in paper draft
  D3. Add figures: sensitivity curves, confusion matrices, error attribution
```

---

## Reframed Paper Claims (Narrowed)

**Before** (overclaim):
> "LLM cannot replace human reviewers for novelty assessment"

**After** (defensible):
> "Under our extraction→retrieval→judging pipeline, LLM-generated reviews show low
> claim-level agreement with human reviews on novelty support labels (weighted κ = X.XX,
> 95% CI [a, b]). Error decomposition reveals that Y% of disagreement originates from
> the extraction stage, suggesting that improving claim extraction is the highest-leverage
> intervention for closing the human-LLM gap."

---

## Files Changed Summary

| File | Change Type | Priority |
|------|------------|----------|
| `novelty_assessment/task3_judge.py` | Modify: aggregation + rubric | P1 |
| `scripts/compare_human_llm_scores.py` | Modify: remove Agreement, add confusion matrix | P1 |
| `scripts/multi_model_benchmark.py` | Modify: weighted κ, bootstrap CIs | P1 |
| `scripts/ablation_aggregation.py` | New: aggregation policy sensitivity | P1 |
| `scripts/fair_comparison.py` | New: 1-vs-1 and k-vs-k comparison | P2 |
| `scripts/error_decomposition.py` | New: stage-wise error attribution | P2 |
| `scripts/sensitivity_pool_size.py` | New: candidate pool size ablation | P3 |
| `scripts/stress_test_decoy.py` | New: false-support stress test | P3 |
| `scripts/sensitivity_prompt.py` | New: prompt/temperature sensitivity | P3 |
| `novelty_assessment/METRICS.md` | Modify: updated metric definitions | P3 |
