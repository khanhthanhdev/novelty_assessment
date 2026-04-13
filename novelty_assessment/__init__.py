"""
Novelty assessment utilities (review-aware workflows).

This package is intentionally small and self-contained so it can be used without
importing the full Phase 1–4 pipeline.

Submodules
----------
task1_extractor – Task 1: paper+review → structured extraction (LLM).
task2_related_works – Task 2: related-works retrieval (Semantic Scholar).
task3_judge – Task 3: review-claim verification (LLM Judge).
"""
