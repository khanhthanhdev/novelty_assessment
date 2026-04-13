# Giải thích Chi tiết: Pipeline & Metric Novelty Assessment

---

## 🏗️ Tổng quan Kiến trúc

Pipeline có **3 task** chạy tuần tự cho mỗi bài báo, mục tiêu là **tự động kiểm chứng** các claim về novelty trong peer review có được hỗ trợ bởi tài liệu khoa học hay không.

```
Paper text + Review text
        │
   ┌────▼─────────────────────┐
   │  Task 1  (LLM)           │   Trích xuất structured info
   │  task1_result.json       │
   └────┬─────────────────────┘
        │
   ┌────▼─────────────────────┐
   │  Task 2  (No LLM)        │   Tìm related works từ Semantic Scholar
   │  task2_result.json       │
   └────┬─────────────────────┘
        │
   ┌────▼─────────────────────┐
   │  Task 3  (LLM Judge)     │   Chấm điểm từng claim × related paper
   │  task3_result.json       │
   └────┬─────────────────────┘
        │
   ┌────▼─────────────────────┐
   │  Comparison              │   Human vs. SEA/LLM
   │  comparison.json + .csv  │
   └──────────────────────────┘
```

---

## 📋 Task 1: Extraction (Trích xuất)

### Input
| Nguồn | Giới hạn |
|-------|---------|
| Paper text (toàn bộ paper, cắt ở References) | tối đa 200,000 ký tự |
| Review text (nội dung peer review) | tối đa 60,000 ký tự |

### Process
LLM được gọi **một lần duy nhất** để trả về JSON với **2 phần bắt buộc**:

#### Phần `"paper"` — trích từ paper
```json
{
  "paper": {
    "core_task": "visual question answering for medical images",
    "contributions": [
      {
        "name": "attention-based cross-modal fusion module",
        "author_claim_text": "verbatim quote từ paper (≤40 từ)",
        "description": "normalized paraphrase (≤60 từ)",
        "source_hint": "Abstract"
      }
    ],
    "key_terms": ["cross-modal fusion", "visual grounding", "VQA"],
    "must_have_entities": ["GPT-4", "VQA-v2", "BLEU-4"]
  }
}
```

#### Phần `"review"` — trích từ review
```json
{
  "review": {
    "novelty_claims": [
      {
        "claim_id": "C1",
        "text": "The proposed method is very similar to prior work by Smith et al. (2023).",
        "stance": "not_novel",
        "confidence_lang": "high",
        "mentions_prior_work": true,
        "prior_work_strings": ["Smith et al. 2023"],
        "evidence_expected": "method_similarity"
      }
    ],
    "all_citations_raw": ["Smith et al. 2023", "arxiv:2301.12345"]
  }
}
```

### Các giá trị `stance`
| Giá trị | Ý nghĩa |
|---------|---------|
| `not_novel` | Reviewer cho rằng paper không có gì mới |
| `somewhat_novel` | Có chút mới nhưng không nhiều |
| `novel` | Reviewer đánh giá tích cực về novelty |
| `unclear` | Không rõ ràng |

> ⚠️ **Lưu ý quan trọng**: Human reviews ICLR có **3–7 reviews ghép lại** cho mỗi paper; LLM reviews chỉ có **1 review**. Khi so sánh số lượng claims, human được chuẩn hóa bằng cách chia cho số reviews/paper.

---

## 🔍 Task 2: Related Works Retrieval (Tìm tài liệu liên quan)

### Process

**Bước 1 — Tạo queries từ Task 1:**
```
Query_i = core_task  +  contribution_i
```
Ví dụ:
```
Q1 = "visual question answering" + "attention-based cross-modal fusion"
Q2 = "visual question answering" + "contrastive pretraining objective"
```

**Bước 2 — Tìm kiếm Semantic Scholar (không dùng LLM):**
- Top 10 kết quả / query
- Lọc theo năm: chỉ lấy papers **trước năm** paper đang được review
- Loại bỏ trùng lặp theo title similarity + canonical ID
- Loại bỏ chính paper đang được review

**Bước 3 — Build candidate pool:**
| Loại | Số candidates |
|------|--------------|
| Core task | Top-50 |
| Mỗi contribution | Top-10 |
| **Tổng sau dedup** | **~30 papers/paper** |

### Output
`task2_result.json` → trường `candidate_pool_top30`

---

## ⚖️ Task 3: Judge — Phán xét (Bước quan trọng nhất)

### Ý tưởng cốt lõi
LLM đóng vai **"Thẩm phán trung lập"** để đánh giá từng cặp:

> **Review sentence S** + **Paper Abstract/Intro** + **Related paper B** → **Điểm & Nhãn**

Mỗi review sentence được so sánh với **tất cả ~30 related papers** → tổng cộng ~30 LLM calls/sentence.

### Thang điểm 5 mức (LABEL_SCORE_MAP)

| Score | Label | Ý nghĩa chi tiết |
|:-----:|-------|-----------------|
| **+2** | **SUPPORTED** | Claim của reviewer **đúng và được hỗ trợ** bởi evidence — reviewer nói "không novel" và đúng vì B thực sự rất giống |
| **+1** | **OVERSTATED** | Reviewer **phê quá mạnh** — có liên quan nhưng không đến mức "không novel"; paper vẫn có đóng góp |
| **0** | **AMBIGUOUS** | Claim **quá mơ hồ** hoặc không đủ evidence để kết luận |
| **-1** | **UNDERSTATED** | Reviewer **bỏ sót** prior work rất gần đang có trong candidates — nên phê mạnh hơn |
| **-2** | **UNSUPPORTED** | Evidence **mâu thuẫn** với reviewer hoặc không tìm được evidence nào |

### Input mỗi LLM call
```
Review sentence (ID=S_001):
"The proposed method is very similar to prior work by Smith et al."

Paper being reviewed (Abstract + Introduction):   [≤12,000 ký tự]
Related work (ID=B_003):                          [≤8,000 ký tự]
  Title: "Attention-based Fusion for VQA"
  Abstract: ...

[Instruction prompt yêu cầu output JSON schema]
```

### Output mỗi LLM call
```json
{
  "review_sentence_id": "S_001",
  "related_paper_id": "B_003",
  "classification": {"claim": 1, "proof": 0},
  "score": 2,
  "label": "SUPPORTED",
  "explanation": "B_003 proposes an identical attention-based fusion mechanism..."
}
```

| Trường | Giá trị | Ý nghĩa |
|--------|---------|---------|
| `classification.claim` | 0/1 | Câu review có phải assertion về novelty không? |
| `classification.proof` | 0/1 | Câu review có đưa ra evidence/reasoning không? |
| `score` | −2 đến +2 | Điểm số |
| `label` | 5 nhãn | Label tương ứng với score |
| `explanation` | text | Giải thích ngắn lý do chọn label đó |

---

## 📊 Cách Tính Điểm Cuối Cùng

### Bước 1: Aggregate pair scores → final_score per sentence

Mỗi review sentence có **~30 scores** (1 score/related paper). Cần gộp thành **1 final_score**:

| Policy | Công thức | Khi nào dùng |
|--------|-----------|-------------|
| `max` *(default)* | `max(s_1, s_2, ..., s_30)` | Chỉ cần **1 paper** support là đủ |
| `mean` | `mean(s_1, ..., s_30)` | Xét trung bình tất cả evidence |
| `weighted` | `Σ(s_i × (1+\|s_i\|)) / Σ(1+\|s_i\|)` | Ưu tiên các scores có magnitude cao |

> **Lý do dùng `max`**: Nếu bất kỳ related paper nào support claim → claim được coi là SUPPORTED. Thiên về "nới lỏng" — chỉ cần tìm được 1 paper liên quan là đủ.

### Bước 2: Aggregate sentence scores → paper-level scores

```python
# Từ list final_score của tất cả review sentences trong 1 paper:
mean_score = sum(final_scores) / len(final_scores)
max_score  = max(final_scores)
```

### Bước 3: So sánh Human vs. SEA

```python
diff_mean = mean_score_sea - mean_score_human   # > 0: SEA "tốt" hơn
diff_max  = max_score_sea  - max_score_human
```

---

## 🔬 Metric Đánh giá (Benchmark)

### Phase 1 — Extraction Quality

So sánh claims LLM trích xuất với **ground-truth human annotations**:

| Metric | Công thức | Ý nghĩa |
|--------|-----------|---------|
| **ROUGE-L F1** | LCS-based P/R/F1 | Overlap token giữa claim trích xuất và claim tham chiếu |
| **Precision** | TP / (TP + FP) | % claims LLM trích xuất là đúng |
| **Recall** | TP / (TP + FN) | % claims thực tế được tìm thấy |
| **F1** | 2·P·R / (P+R) | Harmonic mean của P và R |

**Matching**: Dùng Hungarian algorithm (optimal bipartite matching) để ghép cặp LLM claims với GT claims sao cho tổng ROUGE-L lớn nhất. Match được chấp nhận nếu ROUGE-L ≥ 0.5.

```
LLM claims:  [C1_pred, C2_pred, C3_pred]
GT claims:   [C1_gt,   C2_gt            ]
             → tìm matching tốt nhất → TP, FP, FN → P, R, F1
```

### Phase 2 — Retrieval Quality

| Metric | Công thức | Ý nghĩa |
|--------|-----------|---------|
| **Recall@K** | \|found_in_topK ∩ relevant\| / \|relevant\| | Tỷ lệ tìm thấy papers liên quan trong top-K |
| **MRR** | 1 / rank_first_relevant | Xếp hạng paper liên quan đầu tiên |
| **NDCG@K** | DCG@K / IDCG@K | Xét cả relevance graded (0/1/2) và vị trí xếp hạng |

```
DCG@K  = Σ(i=1..K)  relevance_i / log2(i+1)
NDCG@K = DCG@K / IDCG@K     (IDCG = ideal ordering)
```

**Jaccard@K** *(dùng khi so sánh 2 model)*:
```
J@K = |topK_A ∩ topK_B| / |topK_A ∪ topK_B|
```
→ Đo % overlap trong candidate list giữa 2 nguồn (Human/Gemini/Granite/SEA).

### Phase 3 — Verification Quality

#### Metrics so sánh với ground truth
| Metric | Ý nghĩa |
|--------|---------|
| **Micro-F1** | F1 tính trên toàn bộ predictions, weighted by class frequency |
| **Macro-F1** | Trung bình F1 của từng class trong 5 classes |
| **Accuracy** | % predictions khớp chính xác với ground truth |
| **MAE** | Mean Absolute Error giữa numeric scores |

#### Metrics so sánh inter-rater agreement (4 nguồn: Human/Gemini/Granite/SEA)
| Metric | Công thức | Ý nghĩa |
|--------|-----------|---------|
| **Cohen's Kappa** (pairwise) | κ = (P_o − P_e) / (1 − P_e) | Agreement giữa 2 rater, loại bỏ phần ngẫu nhiên |
| **Fleiss' Kappa** (multi-rater) | Mở rộng Cohen's cho nhiều rater | 4 nguồn cùng lúc |
| **Krippendorff's Alpha** (ordinal) | Tính cả ordinal distance | SUPPORTED vs OVERSTATED "gần" hơn SUPPORTED vs UNSUPPORTED |
| **Pearson r** | Tương quan tuyến tính | Correlation giữa numeric scores |
| **Spearman ρ** | Tương quan hạng | Rank-order correlation |
| **Jensen-Shannon Divergence** | JSD(P\|\|Q) | Khoảng cách giữa 2 phân phối stance labels |

#### Thang đánh giá Cohen's Kappa
```
κ < 0.20   : Slight    (gần như ngẫu nhiên)
0.21–0.40  : Fair
0.41–0.60  : Moderate
0.61–0.80  : Substantial
0.81–1.00  : Almost perfect
```

---

## 📈 Kết quả Thực nghiệm (5,570 papers ICLR 2024)

### Phase 1: Claim Volume (sau khi chuẩn hóa)

| Nguồn | Claims/review (mean) | % "novel" stance |
|-------|---------------------|-----------------|
| Human | **1.43** | 46.1% |
| SEA-S | 3.48 | 67.6% |
| Gemini | 4.10 | **86.0%** |
| Granite | 3.16 | **90.2%** |

### Phase 3: Verification Scores

| Nguồn | Mean Score | % SUPPORTED |
|-------|-----------|-------------|
| Human | **+1.07** | 28% |
| SEA-S | +1.38 | 52% |
| Gemini | +1.69 | 80% |
| Granite | **+1.77** | 85% |

### Inter-rater Agreement (Kappa)

| Cặp | Cohen's κ | Pearson r | Accuracy |
|-----|-----------|-----------|---------|
| Gemini vs Granite | **0.279** | **0.450** | **77.8%** |
| Human vs SEA | 0.104 | 0.274 | 43.1% |
| Human vs Gemini | 0.074 | 0.297 | 36.0% |
| Human vs Granite | 0.071 | 0.280 | 34.7% |
| Fleiss' κ (4 rater) | **0.070** | — | — |
| Krippendorff's α | **0.202** | — | — |

> ⚠️ Ngưỡng "fair agreement" là κ ≥ 0.21. Chỉ có Gemini–Granite vượt ngưỡng này. Human–LLM chỉ đạt "slight agreement".

---

## 💡 Tóm tắt Luồng Tính Điểm End-to-End

```
Review text
    │
    ▼ Task 1 (LLM)
Claim C_1, C_2, ..., C_n  ← verbatim sentences từ review
    │
    ▼ Task 2 (Semantic Scholar)
Related papers B_1, B_2, ..., B_30  ← candidate pool
    │
    ▼ Task 3 (LLM Judge) — cho mỗi cặp (C_i, B_j)
score(C_i, B_j) ∈ {−2, −1, 0, +1, +2}
    │
    ▼ Aggregate (policy = max)
final_score(C_i) = max over j of score(C_i, B_j)
    │
    ▼ Paper-level
mean_score_paper = mean(final_score(C_1), ..., final_score(C_n))
max_score_paper  = max(final_score(C_1),  ..., final_score(C_n))
    │
    ▼ Comparison
diff_mean = mean_score_SEA − mean_score_Human
diff_max  = max_score_SEA  − max_score_Human
Pearson r(mean_scores_human, mean_scores_sea)  across all papers
```

---

## 🔑 Phát hiện Chính

| # | Finding | Bằng chứng |
|---|---------|------------|
| 1 | **LLM không thể thay thế human reviewer** cho novelty assessment | Kappa Human–LLM = 0.07–0.10, gần như ngẫu nhiên |
| 2 | **LLM có "novelty-positive bias"** — luôn nói novel hơn thực tế | 68–90% claims được LLM gán "novel" vs 46% của human |
| 3 | **LLM đồng thuận với nhau hơn** là đồng thuận với human | Gemini–Granite κ=0.279, Human–LLM κ=0.07–0.10 |
| 4 | **Pipeline structural components là robust** | Core-task ROUGE-L > 0.73; Retrieval Jaccard ~0.37–0.43 |
| 5 | **SEA-S gần human nhất** trong số các LLMs | JSD(human,SEA)=0.053 vs JSD(human,Gemini)=0.144 |
| 6 | **Human reviewer chọn lọc hơn** | 1.43 claims/review vs 3.16–4.10 của LLM |

---

## 📐 Đề xuất: Normalized Metrics [0, 1]

### Vấn đề với scale hiện tại

| Metric gốc | Range | Vấn đề |
|-----------|-------|--------|
| `mean_score` | [-2, +2] | "1.07 có tốt không?" — không có reference point |
| `diff_mean` | [-4, +4] | "+0.40 là nhiều hay ít?" — không rõ magnitude |
| `max_score` | [-2, +2] | Luôn cao (đa số = +2) → không phân biệt được |

### 3 Metric mới, tất cả ∈ [0, 1]

#### 1. NS — Normalized Score
```
NS = (mean_score + 2) / 4
```

| mean_score | NS | Diễn giải |
|:----------:|:---:|-----------|
| -2 | **0.00** | Tất cả claims UNSUPPORTED |
| -1 | **0.25** | Tất cả claims UNDERSTATED |
| 0 | **0.50** | Tất cả claims AMBIGUOUS ← điểm giữa tự nhiên |
| +1 | **0.75** | Tất cả claims OVERSTATED |
| +2 | **1.00** | Tất cả claims SUPPORTED |

> Điểm 0.5 là anchor quan trọng: NS < 0.5 = reviewer sai nhiều hơn đúng; NS > 0.5 = reviewer có evidence support.

#### 2. SR — Support Rate
```
SR = count(final_score >= +1) / n_claims   ∈ [0, 1]
```
% claims được gán OVERSTATED hoặc SUPPORTED — đo "bao nhiêu % reviewer có cơ sở".

#### 3. SSR — Strict Support Rate
```
SSR = count(final_score == +2) / n_claims   ∈ [0, 1]
```
% claims được gán SUPPORTED hoàn toàn — đo "bao nhiêu % reviewer hoàn toàn đúng".

#### 4. Agreement NS (cho Human vs. LLM comparison)
```
Agreement = 1 - |NS_human - NS_sea|   ∈ [0, 1]
```
1 = hai nguồn identical, 0 = maximum divergence.

---

### Kết quả Thực tế sau khi Normalize (42 papers ICLR 2024 — iclr2024_lite)

#### Trước normalize (khó đọc):
```
Avg mean score – Human : +1.0627
Avg mean score – SEA   : +1.4660
Diff mean (SEA-Human)  : +0.4033    ← "nhiều hay ít?"
```

#### Sau normalize (dễ đọc):
```
Metric       Human     SEA    Diff (SEA-H)
──────────────────────────────────────────
NS           0.7657   0.8665    +0.1008    ← SEA cao hơn ~10%
SR           0.6575   0.8168    +0.1593    ← SEA: 82% claims có support vs Human: 66%
SSR          0.4125   0.6572    +0.2447    ← SEA: 66% fully supported vs Human: 41%
Agreement    0.8118             ← 81% similarity → khá gần nhưng chưa đủ
```

#### Diễn giải rõ ràng hơn:
| Nhận xét | Giải thích |
|----------|-----------|
| NS_human = **0.77** | 77% thang điểm → human reviewer có evidence support tốt |
| NS_sea = **0.87** | 87% thang điểm → SEA optimistic hơn human 10 điểm phần trăm |
| SR_human = **65.8%** | 66% claims của human được at least OVERSTATED (có cơ sở phần nào) |
| SSR gap = **+0.24** | SEA có 24% nhiều claims được fully SUPPORTED hơn human — bias rõ ràng |
| Agreement = **0.81** | Hai nguồn có 81% similarity về NS — chưa đủ để thay thế nhau |

### So sánh toàn cục (5,570 papers) sau normalize:

| Nguồn | mean_score (raw) | **NS [0,1]** | Diễn giải |
|-------|:----------------:|:------------:|-----------|
| Human | +1.07 | **0.768** | 77% thang điểm — selective, discriminating |
| SEA-S | +1.38 | **0.845** | 85% — gần human nhất trong các LLM |
| Gemini | +1.69 | **0.923** | 92% — rất optimistic |
| Granite | +1.77 | **0.943** | 94% — optimistic nhất |

> Với NS, ta thấy ngay: Human và SEA cách nhau ~8%, còn Gemini/Granite cách Human ~16–18%. Khoảng cách này hoàn toàn không rõ ràng khi nhìn vào mean_score thô.

### Implementation

Các metric này được implement trong `run_human_vs_sea_pipeline.py`:

```python
def _normalize_score(mean_score: float) -> float:
    """NS = (mean_score + 2) / 4, clipped to [0, 1]"""
    return round(max(0.0, min(1.0, (mean_score + 2.0) / 4.0)), 4)

def _support_rate(scores: List[float], threshold: float = 1.0) -> float:
    """SR (threshold=1.0) hoặc SSR (threshold=2.0)"""
    if not scores:
        return 0.0
    return round(sum(1.0 for s in scores if s >= threshold) / len(scores), 4)
```

Output được thêm vào cả `comparison.json` (trong key `"normalized"`) lẫn `comparison_per_paper.csv` (các cột `ns_human`, `ns_sea`, `sr_human`, `sr_sea`, `ssr_human`, `ssr_sea`, `agreement_ns`).

---

## 🧮 Ví dụ Tính Final Score — Dữ liệu Thực (Paper `06mzMua9Rw`)

> Paper: **"Few-shot Sim-to-Real RL with dynamics mismatch (FOOD algorithm)"**  
> Nguồn dữ liệu: `output/iclr2024_lite/`

---

### Bước 1 — Task 1: Trích xuất claims

**Human review** (3–7 reviews ghép lại) → LLM trích xuất ra **5 claims**:

| ID | Câu review (verbatim) | Stance |
|----|-----------------------|--------|
| C1 | *"The approach is novel to my knowledge."* | `novel` |
| C2 | *"Overall, the technical contribution is not strong enough."* | `not_novel` |
| C3 | *"The theoretical part mainly follows derivations from previous paper, such as TRPO. So there is no novel contribution to theory in RL."* | `not_novel` |
| C4 | *"Reviewers express concerns about its novelty, clarity in presentation, and the extent of experimental validation."* | `unclear` |
| C5 | *"Reviewer mwPX made a key point about labeling this a trust region method, which was not satisfactorily addressed by authors."* | `unclear` |

**SEA-S review** (1 LLM-generated review) → trích xuất ra **5 claims**:

| ID | Câu review (verbatim) | Stance |
|----|-----------------------|--------|
| C1 | *"The novelty of the approach is questioned, as it seems to be a straightforward extension of existing methods, such as those proposed by Touati et al. (2020)."* | `not_novel` |
| C2 | *"The paper's contribution is seen as limited, with the main innovation being the integration of regularization terms from imitation learning into trust region optimization."* | `not_novel` |
| C3 | *"The proposed method is novel and theoretically justified, with a focus on regularization terms that are compatible with imitation learning."* | `novel` |
| C4 | *"The paper presents a novel approach to addressing the simulator-to-real transfer problem in RL, which is a significant challenge in the field."* | `novel` |
| C5 | *"How does the proposed method compare to other existing methods, such as those proposed by Touati et al. (2020)?"* | `unclear` |

---

### Bước 2 — Task 2: Tìm related works

Semantic Scholar trả về **1 related paper** (candidate pool):

```
B1 = d7be1a58...
Title: "A Conservative Approach for Few-Shot Transfer in Off-Dynamics RL"
Abstract: "...propose an innovative approach inspired by Imitation Learning
           and Conservative RL... introduces a penalty to regulate trajectories..."
```

> **Lưu ý**: Paper này có hình thức rất giống với paper đang review (cũng dùng IL + Trust Region cho Sim-to-Real RL)

---

### Bước 3 — Task 3: LLM Judge chấm từng cặp (C_i × B_j)

#### Human claims × B1

| Claim | Review sentence (tóm tắt) | Score | Label | Lý do Judge |
|-------|--------------------------|:-----:|-------|-------------|
| C1 | *"approach is novel"* | **+1** | OVERSTATED | Reviewer nói novel nhưng B1 rất giống → phê nhẹ hơn thực tế |
| C2 | *"contribution not strong enough"* | **0** | AMBIGUOUS | Không đủ context để confirm |
| C3 | *"no novel contribution to theory in RL"* | **+1** | OVERSTATED | B1 cũng dùng IL+TRPO nhưng paper vẫn có justify riêng → phê quá mạnh |
| C4 | *"concerns about novelty and validation"* | **+2** | SUPPORTED | B1 trực tiếp support concern về novelty |
| C5 | *"trust region labeling not addressed"* | **0** | AMBIGUOUS | Không rõ aspect nào chưa được address |

#### SEA claims × B1

| Claim | Review sentence (tóm tắt) | Score | Label | Lý do Judge |
|-------|--------------------------|:-----:|-------|-------------|
| C1 | *"straightforward extension of Touati et al."* | **+1** | OVERSTATED | Có liên quan nhưng "straightforward" là quá mạnh |
| C2 | *"contribution limited, IL + trust region"* | **+1** | OVERSTATED | Đúng về mô tả nhưng "limited" là overstatement |
| C3 | *"method is novel and theoretically justified"* | **+2** | SUPPORTED | B1 xác nhận approach này là innovative |
| C4 | *"novel approach to sim-to-real problem"* | **+2** | SUPPORTED | B1 mô tả cùng vấn đề và propose innovative approach |
| C5 | *"how does method compare to Touati et al.?"* | **+2** | SUPPORTED | B1 so sánh với existing baselines |

---

### Bước 4 — Aggregate: Từ pair scores → final_score

Trong ví dụ này chỉ có **1 related paper** → `max` của 1 giá trị = chính giá trị đó.  
Trường hợp bình thường (30 papers): `final_score = max(score_B1, score_B2, ..., score_B30)`

```
policy = "max"  →  final_score(C_i) = max score từ tất cả related papers
```

#### Human — final_score mỗi câu:

| Claim | Scores từ tất cả B_j | final_score (max) |
|-------|---------------------|:-----------------:|
| C1 | [+1] | **1.0** |
| C2 | [0] | **0.0** |
| C3 | [+1] | **1.0** |
| C4 | [+2] | **2.0** |
| C5 | [0] | **0.0** |

#### SEA — final_score mỗi câu:

| Claim | Scores từ tất cả B_j | final_score (max) |
|-------|---------------------|:-----------------:|
| C1 | [+1] | **1.0** |
| C2 | [+1] | **1.0** |
| C3 | [+2] | **2.0** |
| C4 | [+2] | **2.0** |
| C5 | [+2] | **2.0** |

---

### Bước 5 — Paper-level scores

```
                   Human                         SEA
─────────────────────────────   ──────────────────────────────────
final_scores = [1, 0, 1, 2, 0]  final_scores = [1, 1, 2, 2, 2]

mean_score = (1+0+1+2+0)/5       mean_score = (1+1+2+2+2)/5
           = 4/5                             = 8/5
           = 0.8                             = 1.6

max_score  = max(1,0,1,2,0)      max_score  = max(1,1,2,2,2)
           = 2.0                             = 2.0
```

---

### Bước 6 — Comparison (Human vs. SEA)

```
diff_mean = mean_SEA - mean_Human = 1.6 - 0.8 = +0.8
diff_max  = max_SEA  - max_Human  = 2.0 - 2.0 = 0.0
```

**Xác nhận với file thực `comparison_per_paper.csv`:**
```csv
paper_id,  n_claims_human, mean_score_human, max_score_human, n_claims_sea, mean_score_sea, max_score_sea, diff_mean_sea, diff_max_sea
06mzMua9Rw,      5,             0.8,             2.0,              5,           1.6,           2.0,           +0.8,          0.0
```
✅ Kết quả khớp chính xác!

---

### 📌 Đọc kết quả: Ý nghĩa thực tế

```
diff_mean = +0.8  (SEA cao hơn Human 0.8 điểm)
```

| Nhận xét | Giải thích |
|----------|-----------|
| **SEA mean cao hơn** | SEA reviewer gán nhãn "novel" cho nhiều claim hơn (C3, C4, C5 đều SUPPORTED) → SEA optimistic hơn |
| **Human mean thấp hơn** | Human reviewer phân tán hơn: có OVERSTATED, AMBIGUOUS → discriminating hơn |
| **max_score bằng nhau** | Cả hai đều có ít nhất 1 claim đạt SUPPORTED (+2) |
| **diff_mean = +0.8** | Điển hình của "novelty-positive bias" trong LLM — SEA cho điểm cao hơn human |

---

### 🔄 Nếu có nhiều related papers (trường hợp thực tế)

Giả sử claim C3 được so sánh với **4 related papers**:

```
B1: score = +1  (OVERSTATED)
B2: score = +2  (SUPPORTED)    ← paper này rất giống
B3: score =  0  (AMBIGUOUS)
B4: score = -1  (UNDERSTATED)

─────────────────────────────────────────
policy = "max"      →  final_score = max(+1, +2, 0, -1) = +2  ← chỉ cần 1 paper support
policy = "mean"     →  final_score = mean(+1, +2, 0, -1) = +0.5
policy = "weighted" →  final_score = (+1×2 + +2×3 + 0×1 + -1×2) / (2+3+1+2) = 6/8 = +0.75
```

> **Tại sao `max` được dùng mặc định**: Triết lý của pipeline là "**chứng minh có tồn tại** prior work tương tự là đủ". Nếu ít nhất 1 trong 30 papers support claim → claim được coi là verified. Điều này hơi thiên về liberal nhưng phù hợp với mục tiêu *evidence-grounded novelty checking*.