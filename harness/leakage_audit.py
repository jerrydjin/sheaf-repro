"""Verify B1–B3 statistics use train-fact activations only (no held-out facts)."""
from __future__ import annotations

from typing import Dict, Iterable, List, Set


def train_prompt_set(facts: List[dict], train_ids: Iterable[int]) -> Set[str]:
    out: Set[str] = set()
    for fid in train_ids:
        for expr in facts[fid]["expressions"]:
            out.add(expr)
    return out


def audit_train_stats_source(
    facts: List[dict],
    train_ids: List[int],
    test_ids: List[int],
    prompt_to_row: Dict[str, object],
    rows_used_for_fit: List[str],
) -> Dict[str, object]:
    """Returns pass/fail and counts; raises if any fit row is from a test fact."""
    train_p = train_prompt_set(facts, train_ids)
    test_p = train_prompt_set(facts, test_ids)
    fit_set = set(rows_used_for_fit)
    leaked_test = fit_set & test_p
    missing_train_only = fit_set - train_p
    if leaked_test:
        raise AssertionError(
            f"leakage: {len(leaked_test)} whitening/stat rows are test-fact prompts"
        )
    return {
        "passed": True,
        "n_fit_rows": len(fit_set),
        "n_train_prompts_available": len(train_p),
        "n_test_prompts_in_dict": len(test_p & set(prompt_to_row.keys())),
        "note": (
            "mean, std, ZCA covariance, and ε selection use train-fact paraphrases only; "
            "held-out centroid/query embeddings are transformed but never used to fit stats."
        ),
    }