# Methodology: Evidence-Grounded Novelty Verification Pipeline

## 1. Research Problem Analysis (5W1H)

### What
An automated pipeline for **verifying the factual grounding of novelty claims** made in peer reviews against the existing scientific literature. Rather than assessing whether a paper *is* novel, the system evaluates whether a reviewer's *statements about* novelty (e.g., "this is similar to prior work X") are substantiated by retrievable evidence.

### Why
- **Peer review reliability**: Reviewer novelty judgments are often unsupported, subjective, or factually incorrect — yet they heavily influence acceptance decisions.
- **Scalability**: Manual verification of novelty claims requires domain expertise and extensive literature search, making it infeasible at scale for venues processing thousands of submissions.
- **Transparency**: Authors receiving novelty criticisms currently lack a systematic way to evaluate whether such claims are evidence-grounded or speculative.

### Who
- **Target users**: Program chairs, meta-reviewers, authors seeking to evaluate review quality.
- **Evaluation subjects**: Peer reviews from ML/AI conferences (specifically ICLR 2024 in our experiments).

### When
- **Scope**: Papers submitted to ICLR 2024, with prior work published up to and including the submission year.
- **Temporal constraint**: The retrieval stage enforces a strict year filter, excluding papers published after the target paper's submission year.

### Where
- **Application domain**: ML/AI peer review, with potential extension to any scientific discipline using structured peer review.
- **Data sources**: Paper PDFs, peer review text (from OpenReview), Semantic Scholar API for literature retrieval.

### How
A three-stage pipeline: **(1) Structured Extraction** → **(2) Literature Retrieval** → **(3) LLM-based Claim Verification**, followed by multi-level aggregation and human–LLM comparison benchmarking.

---

## 2. Pipeline Architecture

The pipeline operates sequentially across three tasks for each (paper, review) pair. Tasks 1 and 3 use LLM calls; Task 2 is entirely deterministic and uses only the Semantic Scholar API.

### 2.1 Task 1: Structured Claim & Contribution Extraction

**Objective.** Parse a paper–review pair into structured, machine-readable targets for downstream retrieval and verification.

**Input.**
- Paper full text, truncated at the References section (≤200K characters).
- Peer review text (≤60K characters).
- Paper title (optional, for disambiguation).

**Method.** A single zero-shot LLM call (temperature $t=0$) extracts a JSON object with two required sections:

*Paper-side extraction* produces:
| Field | Description | Constraint |
|-------|-------------|------------|
| `core_task` | The primary research problem | ≤20 words |
| `contributions` | 1–3 atomic contributions | Each: `name` (≤10 words), `author_claim_text` (verbatim, ≤40 words), `description` (paraphrase, ≤60 words), `source_hint` |
| `key_terms` | Technical phrases for query expansion | 5–12 phrases |
| `must_have_entities` | Named models, datasets, metrics | Variable |

*Review-side extraction* produces:
| Field | Description |
|-------|-------------|
| `novelty_claims` | List of novelty-related statements, each annotated with: `claim_id`, `text` (verbatim from review, 1–2 sentences), `stance` ∈ {not_novel, somewhat_novel, novel, unclear}, `confidence_lang` ∈ {high, medium, low}, `mentions_prior_work` (boolean), `prior_work_strings`, `evidence_expected` |
| `all_citations_raw` | All citation-like strings found in the review |

**Normalization & Robustness.**
- `normalize_task1_output()` enforces the schema, applies word limits, and handles both nested and flat LLM output formats.
- **Verbatim enforcement**: When `strict_review_verbatim=True`, novelty claim text must appear verbatim in the review (checked via substring matching) — preventing LLM hallucination of claims.
- **Citation augmentation**: Regex-based extraction of arXiv IDs, DOIs, URLs, and bracket citations supplements LLM-extracted citations.
- **Fallback extraction**: If the combined LLM call fails, the system falls back to separate, smaller calls for core task and contributions individually. If those also fail, deterministic heuristics extract contributions from bullet-point patterns and key terms from n-gram frequency analysis.
- **Anti-hallucination constraints**: The system prompt explicitly instructs the LLM to copy citations verbatim from the review and never invent references.

**Output.** A validated JSON structure `{paper: {...}, review: {...}}` serving as input to Tasks 2 and 3 respectively.

---

### 2.2 Task 2: Targeted Literature Retrieval

**Objective.** Retrieve a curated pool of candidate prior works most likely to be relevant to the paper's contributions, without using any LLM calls.

**Input.**
- Task 1 output (paper section only): `core_task`, `contributions`, `key_terms`, `must_have_entities`.
- `paper_year` (optional): For temporal filtering.

**Method.** A five-step deterministic pipeline:

**Step 2A — Query Construction.**
For each of $N$ contributions, construct a query:
$$Q_i = \texttt{compact}(\text{core\_task}) \oplus \texttt{compact}(\text{contribution}_i.\text{name})$$
where $\texttt{compact}(\cdot)$ removes stopwords and limits to 12 content words. The final query is capped at 25 words. If no contribution-based queries can be built, a fallback query uses `core_task + key_terms`.

Two modes are supported:
- **`per_contribution`** (default): $N$ queries, one per contribution.
- **`fixed`**: Exactly 2 queries (core task + key terms; first contribution + entities).

**Step 2B — Semantic Scholar API Search.**
Each query is submitted to the Semantic Scholar Graph API (`/paper/search`), retrieving up to 10 results per query. Retrieved fields include title, abstract, year, venue, authors, external IDs, URLs, and open-access PDF links. A client pool with round-robin key rotation and built-in rate limiting (1.5s interval) with retry logic for HTTP 429/5xx errors ensures robust API access.

**Step 2C — Normalization & Deduplication.**
Raw API responses are normalized to a canonical format (`cand_id`, `title`, `year`, `venue`, `abstract`, `url`, `relevance_score`). Near-duplicate candidates are removed using approximate string matching on normalized (title + abstract) text, with a similarity threshold of 0.96 via `SequenceMatcher`.

**Step 2D — Quality Filtering.**
Two deterministic filters are applied:
- **Non-technical filter**: Removes editorials, forewords, prefaces, errata, book reviews, and calls for papers (regex-based title matching).
- **Year filter**: Excludes papers published after `paper_year` to ensure only legitimately citable prior work is considered.

**Step 2E — MMR Diversification.**
Maximal Marginal Relevance (MMR) selection balances relevance and diversity:
$$\text{MMR}(c) = \lambda \cdot \text{relevance}(c) - (1 - \lambda) \cdot \max_{c' \in S} \text{sim}(c, c')$$
where $\lambda = 0.7$ (default), relevance is the API-derived score, and similarity is Jaccard overlap of tokenized (title + abstract). The top-$k$ candidates (default $k = 30$) are selected greedily.

**Output.** `candidate_pool_top30`: up to 30 deduplicated, filtered, diversified prior works with metadata and relevance scores. Also includes query metadata and filtering statistics.

---

### 2.3 Task 3: LLM Judge Verification

**Objective.** For each novelty claim extracted in Task 1, assess whether retrieved prior works support, contradict, or provide insufficient evidence for the reviewer's assertion.


**Input.**
- Novelty claims from Task 1 (`review.novelty_claims`).
- Paper context: Abstract + Introduction of the paper under review (≤12K characters), extracted via regex-based section detection.
- Related works from Task 2 (`candidate_pool_top30`), each represented by title + abstract (≤8K characters per candidate).

**Method.**

**Step 3A — Pair-wise Verification.**
For each pair $(s_i, b_j)$ where $s_i$ is a review claim and $b_j$ is a related work, the system constructs a prompt containing:
1. The review sentence (≤1,500 characters)
2. The paper's Abstract + Introduction (≤12,000 characters)
3. The related work's title + abstract (≤8,000 characters)
4. A structured instruction prompt requiring strict JSON output

The LLM judge (temperature $t = 0$) produces a two-axis assessment:

**Axis 1 — Evidence Support (stance_alignment):**
| Value | Score | Interpretation |
|-------|:-----:|----------------|
| `aligned` | +2 | Reviewer claim aligns with and is supported by the evidence |
| `partial` | +1 | Some relation exists but evidence is not conclusive |
| `insufficient` | 0 | Claim too vague, evidence missing, or unverifiable |
| `contradicted` | −2 | Evidence contradicts the reviewer's claim |

**Axis 2 — Calibration (secondary, for analysis):**
| Value | Interpretation |
|-------|----------------|
| `accurate` | Reviewer's strength of claim matches actual evidence |
| `overstated` | Reviewer claims too strongly given the evidence |
| `understated` | Reviewer should have been stronger given the evidence |
| `N/A` | Insufficient evidence to judge calibration |

Additionally, the judge classifies each review sentence:
- **Claim** (0/1): Whether the sentence is an assertion about the paper's novelty.
- **Proof** (0/1): Whether the sentence provides evidence or reasoning.

**Step 3B — Output Normalization.**
`_normalize_judge_output()` handles schema enforcement with backward compatibility between legacy 5-level labels and the new two-axis rubric. Heuristic classification falls back on regex patterns (detecting citations, causal language) when the LLM output is malformed.

**Step 3C — Per-Claim Aggregation.**
Each review claim $s_i$ receives up to ~30 scores (one per related work). These are aggregated into a single `final_score` using one of four policies:

| Policy | Formula | Rationale |
|--------|---------|-----------|
| `top3_relevance` (default) | $\frac{\sum_{j \in \text{top-3}} \text{score}_j \cdot r_j}{\sum_{j \in \text{top-3}} r_j}$ | Weighted mean over the 3 most relevant candidates by retrieval score |
| `max` | $\max_j \text{score}_j$ | Existential: one strong match suffices |
| `mean` | $\frac{1}{|B|} \sum_j \text{score}_j$ | Average across all evidence |
| `weighted` | $\frac{\sum_j \text{score}_j \cdot (1 + |\text{score}_j|)}{\sum_j (1 + |\text{score}_j|)}$ | Upweight decisive judgments |

The default `top3_relevance` policy was adopted to mitigate the false-positive inflation inherent in `max` aggregation over ~30 candidates (estimated 79% false-positive rate at $p = 0.05$ under the null).

**Output.** Per-claim: `final_score`, `best_evidence` IDs, full `evidence_results` array. Per-pipeline: `pair_results`, `aggregated`, `stats` (pairs attempted/completed/failed), `errors`.

---

## 3. Evaluation Metrics

### 3.1 Paper-Level Normalized Metrics

Three normalized metrics ∈ [0, 1] summarize verification outcomes at the paper level:

**Normalized Score (NS):**
$$\text{NS} = \frac{\bar{s} + 2}{4}, \quad \bar{s} = \frac{1}{n} \sum_{i=1}^{n} \text{final\_score}(C_i)$$

where $\bar{s} \in [-2, +2]$ is the mean final score across $n$ claims. NS = 0.5 corresponds to all-AMBIGUOUS; NS > 0.5 indicates net evidence support.

**Support Rate (SR):**
$$\text{SR} = \frac{|\{C_i : \text{final\_score}(C_i) \geq +1\}|}{n}$$

Proportion of claims receiving at least OVERSTATED (partial evidence support).

**Strict Support Rate (SSR):**
$$\text{SSR} = \frac{|\{C_i : \text{final\_score}(C_i) = +2\}|}{n}$$

Proportion of claims receiving full SUPPORTED verdicts.

### 3.2 Inter-Rater Agreement Metrics

For comparing human reviews vs. LLM-generated reviews across multiple sources:

| Metric | Purpose |
|--------|---------|
| **Weighted Cohen's κ** (quadratic) | Pairwise agreement on ordinal labels, corrected for chance |
| **Fleiss' κ** | Multi-rater agreement across 4+ sources simultaneously |
| **Krippendorff's α** (ordinal) | Accounts for ordinal distance between labels |
| **Pearson *r*** | Linear correlation between numeric scores |
| **Spearman ρ** | Rank-order correlation |
| **Jensen–Shannon Divergence** | Distributional distance between stance-label histograms |

### 3.3 Extraction Quality (Task 1 Evaluation)

- **Claim Matching**: Hungarian algorithm for optimal bipartite matching between LLM-extracted and ground-truth claims, using ROUGE-L as the similarity measure (acceptance threshold: ROUGE-L ≥ 0.5).
- **Precision / Recall / F1**: Computed over matched claim pairs.

### 3.4 Retrieval Quality (Task 2 Evaluation)

| Metric | Formula |
|--------|---------|
| Recall@K | $\frac{|\text{found\_in\_topK} \cap \text{relevant}|}{|\text{relevant}|}$ |
| MRR | $\frac{1}{\text{rank\_of\_first\_relevant}}$ |
| NDCG@K | $\frac{\text{DCG}@K}{\text{IDCG}@K}$ |
| Jaccard@K | $\frac{|\text{topK}_A \cap \text{topK}_B|}{|\text{topK}_A \cup \text{topK}_B|}$ (for cross-model comparison) |

---

## 4. Experimental Setup

### 4.1 Dataset

- **Source**: ICLR 2024 submissions from OpenReview.
- **Scale**: 5,570 papers with paired human reviews (3–7 reviews per paper, merged).
- **Lite subset**: 42 papers for detailed analysis and ablation studies.

### 4.2 Review Sources (Multi-Model Comparison)

| Source | Description | Reviews/Paper |
|--------|-------------|:-------------:|
| **Human** | Merged ICLR 2024 peer reviews | 3–7 (merged) |
| **SEA-S** | LLM-generated review (SEA system) | 1 |
| **Gemini** | Gemini-generated review | 1 |
| **Granite** | Granite-generated review | 1 |

> **Note on fairness**: Human reviews are merged from 3–7 independent reviewers per paper, while each LLM source produces a single review. This asymmetry affects claim volume comparisons (human: 1.43 claims/review normalized; LLMs: 3.16–4.10) and is addressed in the improvement plan via 1-vs-1 and k-vs-k comparison modes.

### 4.3 LLM Configuration

- **Temperature**: 0.0 for all LLM calls (deterministic).
- **Prompting strategy**: Zero-shot with structured JSON output schema.
- **Prompt injection defense**: System prompt instructs the model to treat all input text as untrusted content and ignore embedded instructions.
- **Output format**: Strict JSON only (no markdown, no code fences).

### 4.4 Retrieval Configuration

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| Results per query | 10 | Balances coverage vs. noise |
| Candidate pool size | ≤30 | After dedup + filtering |
| Dedup threshold | 0.96 | Approximate title+abstract similarity |
| MMR λ | 0.7 | Favors relevance over diversity |
| Year filter | ≤ paper year | Only citable prior work |

---

## 5. Gap Analysis & Known Limitations

### 5.1 Methodological Gaps

| Gap | Impact | Planned Mitigation |
|-----|--------|-------------------|
| **Aggregation bias**: `max` policy inflates false-positive rate with ~30 candidates | Overestimates evidence support | `top3_relevance` weighted mean (implemented) |
| **Scale conflation**: 5-level labels mix evidence support with calibration | Ambiguous interpretation | Two-axis rubric separating stance alignment from calibration (implemented) |
| **Agreement metric invalidity**: $\text{Agreement} = 1 - |NS_h - NS_s|$ does not measure true agreement | Misleading similarity scores | Replace with weighted Cohen's κ + confusion matrix |
| **Asymmetric claims**: Positive novelty ("is novel") cannot be proven by finding prior work | Logical flaw in verification | Separate aggregation and reporting for positive vs. negative claims |
| **Unfair human baseline**: 3–7 merged human reviews vs. 1 LLM review | Confounded comparison | 1-vs-1 bootstrap and k-vs-k comparison modes |

### 5.2 Error Attribution

The pipeline's overall disagreement with human judgments may originate from three stages:

| Stage | Error Source | Diagnostic |
|-------|-------------|------------|
| **Extraction** | Claim mismatch between human and LLM reviews | ROUGE-L matching, FP/FN rate |
| **Retrieval** | Missing relevant prior work | Jaccard@30 overlap between candidate pools |
| **Judging** | LLM judge disagreement (same claims, same pool) | Isolated label comparison |

A stage-wise error decomposition analysis attributes the contribution of each stage to total disagreement.

---

## 6. Reproducibility

### 6.1 Deterministic Components
- Task 2 retrieval: Fully deterministic given the same API responses (cached).
- All normalization, filtering, deduplication, and aggregation: Deterministic.
- LLM calls: Temperature 0.0 for maximum reproducibility (though not guaranteed across API versions).

### 6.2 Artifacts

The pipeline produces the following per-paper artifacts:

```
output/<run>/<paper_id>/
├── task1/task1_result.json       # Structured extraction
├── task2/task2_result.json       # Candidate pool with metadata
├── task3/task3_result.json       # Pair-wise judgments + aggregated scores
└── comparison/
    ├── comparison.json           # Human vs. LLM comparison
    └── comparison_per_paper.csv  # Paper-level metrics
```

### 6.3 Running the Pipeline

```bash
# Task 1: Extract claims from paper + review
python scripts/run_task1.py --paper <paper.txt> --review <review.txt> --output task1_result.json

# Task 2: Retrieve related works
python scripts/run_task2.py --input task1_result.json --output task2_result.json

# Task 3: Judge verification
python scripts/run_task3.py --task1 task1_result.json --task2 task2_result.json --output task3_result.json

# Full pipeline (batch)
python scripts/run_novelty_assessment.py --input-dir <papers_dir> --output-dir output/
```

infographic sequence-roadmap-vertical-simple
data
  title Improvement Plan — Phased Execution
  desc From critical fixes to robustness validation
  items
    - label Phase A — Critical Fixes
      desc Top-3 relevance aggregation. Two-axis rubric. Weighted kappa + confusion matrix + bootstrap CI.
      icon mdi/alert-circle-outline
    - label Phase B — Methodological
      desc Positive/negative claim asymmetry. Fair 1-vs-1 comparison. Stage-wise error decomposition.
      icon mdi/cog-outline
    - label Phase C — Robustness
      desc Pool size sensitivity. Decoy stress test. Prompt sensitivity. Bootstrap CIs for all metrics.
      icon mdi/shield-check-outline
    - label Phase D — Documentation
      desc Update METRICS.md. Narrow paper claims. Add sensitivity curves and confusion matrix figures.
      icon mdi/file-document-check-outline
theme
  palette #ef4444 #f97316 #3b82f6 #34d399