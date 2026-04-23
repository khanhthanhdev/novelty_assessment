# NeurIPS 2026 novelty assessment paper plan

Goal
- Turn the existing OpenNovelty codebase and benchmark artifacts into a NeurIPS-style paper centered on evidence-grounded novelty assessment for peer review.

Current grounded context
- Repository framing in `README.md`: OpenNovelty is an LLM-powered pipeline for transparent, evidence-grounded, verifiable scholarly novelty assessment.
- Existing method draft in `docs/neurips2026/methodology.tex` describes a 3-task pipeline: extraction, retrieval, judging.
- Existing result drafts in `docs/neurips2026/results_detailed.tex` and `docs/neurips2026/experiments_results_all_in_one_detailed.tex` contain benchmark numbers across five conference splits.
- Large-scale benchmark in `results/benchmark_comparison.json` covers 5,570 papers for the older 4-source comparison and shows systematic novelty-positive bias in LLM reviews.
- Multi-conference balanced benchmark drafts report 199 papers/conference across ICLR 2024, ICLR 2025, ICLR 2026, ICML 2025, and NeurIPS 2025.
- Aggregation ablation in `ablation_aggregation.json` shows `max` inflates support metrics relative to `top3_relevance`.

Recommended one-sentence contribution
- We introduce an evidence-grounded pipeline for auditing novelty judgments in peer review and show that current LLM reviewers align with humans only weakly while systematically overstating novelty.

Primary paper narrative
1. Problem: novelty judgments matter in peer review but are difficult to verify and often unsupported.
2. Method: decompose novelty assessment into extraction, retrieval, and claim-evidence verification with traceable evidence.
3. Benchmark: compare human and LLM review sources across conferences using claim-level agreement and evidence overlap.
4. Main finding: LLM reviewers are more optimistic about novelty than humans, even when retrieval and task understanding are similar.
5. Methodological finding: conservative aggregation (`top3_relevance`) avoids optimistic inflation from `max` aggregation.

Section plan
1. Title / abstract / introduction
2. Related work
   - automated peer review
   - scholarly retrieval / scientific fact verification
   - novelty and contribution assessment
3. Method
   - Task 1 extraction
   - Task 2 retrieval
   - Task 3 pairwise judging
   - policy-aware aggregation
   - coverage diagnostics
4. Experimental setup
   - datasets and conference splits
   - review sources
   - metrics
5. Results
   - human-vs-model alignment
   - conference heterogeneity
   - stage-wise diagnostics
   - coverage vs decisiveness
   - aggregation ablation
6. Discussion and limitations
7. Broader impact
8. Appendix

Files to create or refine next
- `docs/neurips2026/experiment_log.md`
- `docs/neurips2026/paper_blueprint.md`
- eventually a full NeurIPS paper source directory with main tex + bibliography

Validation checklist
- Every number in the draft must trace to one of:
  - `results/benchmark_comparison.json`
  - `ablation_aggregation.json`
  - `docs/neurips2026/results_detailed.tex`
  - `docs/neurips2026/experiments_results_all_in_one_detailed.tex`
- Do not add citations until verified programmatically.
- Keep the contribution focused on auditing novelty judgments, not claiming a solved measure of novelty itself.

Immediate next drafting tasks
1. Build an experiment log from the existing artifacts.
2. Write a paper blueprint with title candidates, abstract draft, introduction story, figures, and section claims.
3. Then verify related work and convert the blueprint into LaTeX sections.
