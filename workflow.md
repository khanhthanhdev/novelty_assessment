This research pipeline outlines a structured, agentic approach to automating and verifying scholarly novelty assessments. By extracting claims from both the paper and its peer reviews, and then grounding those claims in retrieved literature, the system creates a verifiable "truth" score for novelty.

---

## **Novelty Assessment Pipeline: Agentic Verification Framework**

### **Phase 1: Knowledge & Claim Extraction**

The goal of this phase is to establish the "ground truth" of what the paper claims to do and what reviewers think of those claims.

* **Paper Analysis:**
* **Core Task:** Identify the primary problem the paper aims to solve.
* **Contributions:** Extract 1–3 specific contributions (typically found in the Introduction).


* **Review Analysis (The Novelty Lens):**
* Filter review text to isolate **novelty-related statements** (e.g., *"This work is incremental,"* or *"The main novelty lies in..."*).
* Focus on statements comparing the work to prior art or questioning the uniqueness of the combination.



---

### **Phase 2: Targeted Literature Retrieval**

Instead of a broad search, this phase uses the extracted contributions to find highly specific "threats" to novelty.

1. **Iterative Querying:** For $N$ claimed contributions, perform $N$ separate searches using the formula:

$$\text{Query}_i = \text{Core Problem} + \text{Contribution}_i$$


2. **Sourcing & Filtering:**
* **Source:** Semantic Scholar (Top 10 results per query).
* **Deduplication:** Remove overlaps based on title and abstract similarity.
* **Temporal Check:** Apply a **time filter** to exclude papers published after the paper under review.


3. **Output:** A curated candidate set $B$ of $< 30$ highly relevant prior works.

---

### **Phase 3: Automated Review Verification**

This phase acts as a "Judge" to determine if the reviewer's comments are actually backed by existing literature.

#### **1. Evidence Matching**

For every novelty-related review sentence ($s$), we identify the most relevant papers from our retrieved set ($B$) using **Cosine Similarity** between the embedding of the review comment and the abstracts of the related papers.

#### **2. LLM Judging & Verification**

The LLM evaluates the triple: **Review Sentence ($s$)** + **Target Paper ($a$)** + **Evidence Paper ($b$)**.

**Task A: Statement Classification**

* **Claim (0/1):** Is the sentence an actual assertion about the paper’s novelty?
* **Proof (0/1):** Does the sentence provide evidence or reasoning for a specific claim?

**Task B: Verifiable Scoring**
The Judge assigns a score based on how well the retrieved evidence ($B$) supports the reviewer's sentiment ($s$):

| Score | Label | Definition |
| --- | --- | --- |
| **+2** | **Supported** | The reviewer’s claim is directly backed by the retrieved evidence. |
| **+1** | **Overstated** | A relation exists, but the reviewer's critique is too harsh/unjustified. |
| **0** | **Ambiguous** | The claim is too vague or lacks enough evidence to be verified. |
| **-1** | **Understated** | The reviewer missed very close prior work that exists in the candidates. |
| **-2** | **Unsupported** | The evidence contradicts the reviewer or no evidence was found. |

---

### **Summary of Input/Output Flow**

* **Inputs:** * $S$: Novelty-related review sentences.
* $a$: Abstract/Introduction of the target paper.
* $B$: Abstract/Introduction of the top-$M$ matched related works.


* **Final Output:** A **Classification**, a **Numerical Score**, and a **Short Explanation** detailing why the evidence supports or refutes the specific novelty claim.

---

## Implementation Pipeline: Detailed Workflow

The pipeline consists of three sequential tasks implemented in `task1_extractor.py`, `task2_related_works.py`, and `task3_judge.py`. Below is the detailed input, process, and output for each task.

---

### **Task 1: Extraction**

Extracts structured targets for verifiable novelty checking from the paper and its peer review.

#### **Input**

- **Paper text**: Full paper content, truncated at References (max 200K characters)
- **Review text**: Peer review content (max 60K characters)
- **Paper title** (optional): For disambiguation and fallback extraction

#### **Process**

**Step 1A: Message Construction**

- `build_task1_messages()` prepares a single prompt with PAPER TEXT and REVIEW TEXT
- Text is sanitized and truncated at References

**Step 1B: LLM Extraction**

- Single LLM call with temperature 0.0 (deterministic)
- Extracts both paper and review sections in one pass

**Step 1C: Normalization**

- `normalize_task1_output()` enforces schema, word limits, and verbatim constraints
- Fallback extraction for empty fields (regex-based core task, contributions, novelty claims)
- Citation augmentation via regex (arXiv IDs, DOIs, URLs, bracket citations)

#### **Output**

- **paper**:
    - `core_task`: string ≤20 words
    - `contributions`: list of 1–3 items, each with `name`, `author_claim_text`, `description`, `source_hint`
    - `key_terms`: 5–12 short phrases
    - `must_have_entities`: model/dataset/metric names if any
- **review**:
    - `novelty_claims`: list with `claim_id`, `text`, `stance`, `confidence_lang`, `mentions_prior_work`, `prior_work_strings`, `evidence_expected`
    - `all_citations_raw`: all citation-like strings from the review

→ Input for Task 2 (paper section) and Task 3 (review novelty_claims).

#### **Notes**

- Uses zero-shot prompting
- `strict_review_verbatim` ensures novelty claim text is verbatim from review
- Handles flat vs nested LLM output formats

---

### **Task 2: Related Works Retrieval**

Retrieves candidate prior works via Semantic Scholar using queries derived from Task 1.

#### **Input**

- **task1_output**: Output from Task 1 (uses `paper` section only)
- **paper_year** (optional): For temporal filtering (exclude papers published after target)
- **mode**: `"per_contribution"` (default) or `"fixed"`
- **limit_per_query**: Results per query (default 10)
- **top_k**, **max_total**: Final pool size (default 30)

#### **Process**

**Step 2A: Query Building**

- `build_task2_queries()` builds queries from paper section:
    - **per_contribution**: Core task + each contribution name (N queries)
    - **fixed**: 2 queries (core_task + key_terms; contribution[0] + must_have_entities)

**Step 2B: Semantic Scholar Search**

- Submits each query to Semantic Scholar API
- Retrieves title, abstract, year, venue, authors, externalIds, url, openAccessPdf

**Step 2C: Normalization & Deduplication**

- `_normalize_candidate()`: maps API response to cand_id, title, abstract, year, venue, url, relevance_score
- `_dedup_approx()`: removes near-duplicates by title+abstract similarity (threshold ~0.96)

**Step 2D: Filtering**

- Non-technical filter: removes editorials, CFPs, etc.
- Year filter: excludes papers published after `paper_year` (if set)

**Step 2E: MMR Diversification**

- `_mmr_select()`: Maximal Marginal Relevance to balance relevance and diversity
- Selects top-k candidates for final pool

#### **Output**

- **candidate_pool_top30**: List of up to 30 papers, each with:
    - `cand_id`, `title`, `year`, `venue`, `abstract`, `url`
- **queries**: Metadata for each query (id, query text, status, count)
- **stats**: total_candidates, after_dedup, after_nontechnical_filter, after_year_filter, final

→ Input for Task 3 (related works).

#### **Notes**

- No LLM calls; uses Semantic Scholar API only
- Optional caching via `use_cache` and `cache_dir`
- Rate limiting recommended when batch processing

---

### **Task 3: Judge Verification**

Verifies each review claim against retrieved related works using an LLM Judge.

#### **Input**

- **review_sentences**: List of strings or dicts with `review_sentence_id`/`claim_id` and `text` (from Task 1 novelty_claims)
- **paper_context**: Abstract + Introduction of the target paper (from `extract_abstract_intro_from_text()` or raw)
- **related_works**: List from Task 2 `candidate_pool_top30` (dicts with title, abstract, intro, or text)

#### **Process**

**Step 3A: Normalization**

- `_normalize_review_sentences()`: Ensures consistent `review_sentence_id` and `text`
- `_normalize_related_works()`: Ensures `related_paper_id` and `text` (title + abstract + intro)

**Step 3B: Pair-Wise Verification**

- For each (review_sentence, related_work) pair:
    - `build_task3_messages()`: Constructs prompt with review sentence, paper context, related work
    - LLM generates JSON: classification (claim, proof), score (-2 to +2), label, explanation
    - `_normalize_judge_output()`: Coerces score/label, applies fallback on parse failure

**Step 3C: Aggregation**

- `_aggregate_results()`: Groups by review_sentence_id
- Per sentence: evidence_results, final_score (max/mean/weighted by policy), best_evidence IDs

#### **Output**

- **review_sentences**: Normalized input sentences
- **related_works**: Normalized input related works
- **pair_results**: Per-pair judge output (review_sentence_id, related_paper_id, classification, score, label, explanation)
- **aggregated**: Per-sentence summary with evidence_results, final_score, best_evidence
- **stats**: review_sentences, related_works, pairs_attempted, pairs_completed, pairs_failed
- **errors**: List of failed pairs with error messages

#### **Score Labels**

| Score | Label | Definition |
| --- | --- | --- |
| +2 | SUPPORTED | Reviewer claim aligns with evidence |
| +1 | OVERSTATED | Relation exists but claim is too strong |
| 0 | AMBIGUOUS | Claim too vague or unverifiable |
| -1 | UNDERSTATED | Reviewer missed close prior work |
| -2 | UNSUPPORTED | Evidence contradicts or no evidence found |

#### **Notes**

- `max_related_per_sentence` and `max_pairs` limit LLM calls
- `aggregate_policy`: `"max"` (default), `"mean"`, or `"weighted"`
- Temperature 0.0 for deterministic judgments

---

## Pipeline Architecture (Mermaid)

```mermaid
flowchart TB
    subgraph Inputs [Inputs]
        PaperText["paper_text"]
        ReviewText["review_text"]
    end

    subgraph Task1 [Task 1: Extraction]
        direction TB
        T1Build["build_task1_messages"]
        T1LLM["LLM generate_json"]
        T1Norm["normalize_task1_output"]
        T1Build --> T1LLM --> T1Norm
    end

    subgraph Task1Output [Task 1 Output]
        PaperSection["paper: core_task, contributions, key_terms, must_have_entities"]
        ReviewSection["review: novelty_claims, all_citations_raw"]
    end

    subgraph Task2 [Task 2: Related Works]
        direction TB
        T2Queries["build_task2_queries"]
        T2Search["Semantic Scholar API search"]
        T2Norm["_normalize_candidate"]
        T2Dedup["_dedup_approx"]
        T2Filter["filter non-technical + year"]
        T2MMR["_mmr_select diversify"]
        T2Queries --> T2Search --> T2Norm --> T2Dedup --> T2Filter --> T2MMR
    end

    subgraph Task2Output [Task 2 Output]
        Candidates["candidate_pool_top30"]
    end

    subgraph Task3 [Task 3: Judge Verification]
        direction TB
        T3Norm["_normalize_review_sentences"]
        T3Pairs["For each (sentence, related_work) pair"]
        T3Build["build_task3_messages"]
        T3LLM["LLM generate_json"]
        T3NormOut["_normalize_judge_output"]
        T3Agg["_aggregate_results"]
        T3Norm --> T3Pairs --> T3Build --> T3LLM --> T3NormOut --> T3Agg
    end

    subgraph Task3Output [Task 3 Output]
        PairResults["pair_results"]
        Aggregated["aggregated: final_score, best_evidence"]
    end

    PaperText --> T1Build
    ReviewText --> T1Build
    T1Norm --> PaperSection
    T1Norm --> ReviewSection

    PaperSection --> T2Queries
    T2MMR --> Candidates

    ReviewSection --> T3Norm
    PaperText --> T3Pairs
    Candidates --> T3Pairs
    T3Agg --> PairResults
    T3Agg --> Aggregated
```

### Data Flow Summary

```mermaid
flowchart LR
    A["paper_text + review_text"] --> B["Task 1"]
    B --> C["task1_result"]
    C --> D["Task 2"]
    C --> E["Task 3"]
    D --> F["task2_result"]
    F --> E
    E --> G["task3_result"]
```

### Key File References

| Task | Main function | Output keys |
|------|---------------|-------------|
| Task 1 | `extract_task1()` | `paper`, `review` |
| Task 2 | `retrieve_related_works()` | `candidate_pool_top30`, `queries`, `stats` |
| Task 3 | `run_task3_verification()` | `pair_results`, `aggregated`, `stats`, `errors` |

---