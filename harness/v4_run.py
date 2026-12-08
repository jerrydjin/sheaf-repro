"""One v4 seed on a preloaded model: the paper's H0 arm against a LEACE that erases.

Pre-registration: docs/PREREG_v4_real_leace.md. Encoding, split, scorer, pooling and the H0 arm
(``M_authors``, edge dim 128, k = 20) are the v3 code path (harness/v3_run.py). The validation edge-dim
sweep and the ZCA arms are not rerun: Table 2's H0 column is ``M_authors``.
"""
from __future__ import annotations

import sys
from typing import Any

import numpy as np

from harness.encode_model import model_depth, pack_prompt_embeddings
from harness.paths import EXPERIMENTS, VENDOR
from harness.real_leace import (
    canonical_concept_rows,
    erase,
    erasure_check,
    fit_leace,
    pair_concept_rows,
    relation_concept_rows,
)
from harness.v2_run import FROZEN, N_BOOT, K, _h0, _lists, _score
from harness.v2_stats import chance_rate, eval_mask, item_bootstrap_diffs, mcnemar_exact
from harness.v3_run import _rowhash, encode_lists, fit_paper_leace
from harness.v4_config import ARMS_V4, BOOT_OFFSETS_V4, REVISIONS

if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))

from utils.leace import top_pcs  # noqa: E402
from utils.retrieval import HeldOutConfig, HeldOutRetrieval  # noqa: E402

PREREG_V4_FILE = "docs/PREREG_v4_real_leace.md"


def fit_eval_row_hash_overlap(fit_matrices: list[np.ndarray], eval_matrices: list[np.ndarray]) -> int:
    """Count exact activation-row hash overlaps between fit and evaluated matrices (as in v2/v3)."""
    fit_hashes: set[str] = set()
    for mat in fit_matrices:
        fit_hashes |= _rowhash(mat)
    eval_hashes: set[str] = set()
    for mat in eval_matrices:
        eval_hashes |= _rowhash(mat)
    return len(fit_hashes & eval_hashes)


def run_v4_seed(lm, tok, *, model: str, seed: int, dtype_label: str = "fp16") -> dict[str, Any]:
    cfg = HeldOutConfig(model=model, n_facts=FROZEN["n_facts"], seed=seed, edge_dim=128, quantize="none", k=K)
    data = HeldOutRetrieval.from_args(cfg)
    outs, layer, d = encode_lists(lm, tok, _lists(data))
    H_a, H_b, cent, qry = outs[0], outs[1], outs[3], outs[4]
    prompt_to = pack_prompt_embeddings(data.facts, data.train_ids, data, outs[2], outs[3], outs[4])
    facts = data.facts
    q_ids = data.split["query_fact_id"]
    c_ids = data.split["centroid_fact_id"]
    hard = data.hard_restrict
    ev = eval_mask(len(q_ids), hard)
    test_prompts = set(data.centroid_prompts) | set(data.query_prompts)
    fit_prompts = {e for i in data.train_ids for e in facts[i]["expressions"]}

    accs: dict[str, float] = {}
    cor: dict[str, np.ndarray] = {}
    basis_authors = _h0(H_a, H_b, 128)
    for name, basis in (("M_authors", basis_authors), ("B0", None)):
        accs[name], cor[name], _ = _score(qry, cent, q_ids, c_ids, hard, basis)

    # The paper's arm (identity eraser), kept for parity with v3.
    eraser_p, dt_p = fit_paper_leace(H_a, seed)
    accs["LEACE_full"], cor["LEACE_full"], _ = _score(
        erase(eraser_p, qry, dt_p), erase(eraser_p, cent, dt_p), q_ids, c_ids, hard, None)

    diag: dict[str, Any] = {}
    # Primary: the paper's fit_pair_eraser construction on the held-out train facts.
    Xp, zp = pair_concept_rows(facts, data.train_ids, H_a, prompt_to, seed)
    eraser, dt = fit_leace(Xp, zp)
    ql, cl = erase(eraser, qry, dt), erase(eraser, cent, dt)
    accs["LEACE_pair_full"], cor["LEACE_pair_full"], _ = _score(ql, cl, q_ids, c_ids, hard, None)
    leace_k = top_pcs(erase(eraser, H_a, dt), K)
    accs["LEACE_pair_20"], cor["LEACE_pair_20"], _ = _score(ql, cl, q_ids, c_ids, hard, leace_k)
    rel = np.linalg.norm(qry - ql, axis=1) / (np.linalg.norm(qry, axis=1) + 1e-12)
    diag["pair"] = {
        **erasure_check(Xp, zp, eraser, dt, probe=True, seed=seed),
        "fit_dtype": str(dt).replace("torch.", ""),
        "mean_rel_change_queries": float(rel.mean()),
        "agree_with_B0": float((cor["LEACE_pair_full"][ev] == cor["B0"][ev]).mean()),
    }

    # Sensitivity: canonical-vs-other and relation, on every train-fact expression.
    fit_matrices = [Xp]
    for tag, arm, (X, Z) in (
        ("canon", "LEACE_canon_full", canonical_concept_rows(facts, data.train_ids, prompt_to)),
        ("rel", "LEACE_rel_full", relation_concept_rows(facts, data.train_ids, prompt_to)[:2]),
    ):
        fit_matrices.append(X)
        er, dte = fit_leace(X, Z)
        qe, ce = erase(er, qry, dte), erase(er, cent, dte)
        accs[arm], cor[arm], _ = _score(qe, ce, q_ids, c_ids, hard, None)
        r = np.linalg.norm(qry - qe, axis=1) / (np.linalg.norm(qry, axis=1) + 1e-12)
        diag[tag] = {**erasure_check(X, Z, er, dte), "fit_dtype": str(dte).replace("torch.", ""),
                     "mean_rel_change_queries": float(r.mean())}

    contrasts = {}
    for name, off in BOOT_OFFSETS_V4.items():
        a, b = name.split("_minus_")
        reps = item_bootstrap_diffs(cor[a], cor[b], ev, N_BOOT, 1000 + seed + off)
        contrasts[name] = {
            "point": float(cor[a][ev].mean() - cor[b][ev].mean()),
            "boot_reps": [float(x) for x in reps],
            "mcnemar": mcnemar_exact(cor[a], cor[b], ev),
        }
    acc_reps = {
        n: [float(x) for x in item_bootstrap_diffs(cor[n], np.zeros_like(cor[n]), ev, N_BOOT, 7000 + seed + i)]
        for i, n in enumerate(ARMS_V4)
    }
    return {
        "protocol": "v4_real_leace",
        "prereg_file": PREREG_V4_FILE,
        "model": model,
        "revision": REVISIONS.get(model),
        "weights_dtype": dtype_label,
        "seed": seed,
        "layer": int(layer),
        "n_layers": int(model_depth(lm)),
        "hidden_dim": int(d),
        "n_pair_rows": int(H_a.shape[0]),
        "n_eval": int(ev.sum()),
        "n_test_facts": len(data.test_ids),
        "accuracies": accs,
        "contrasts": contrasts,
        "acc_boot_reps": acc_reps,
        "correct": {k: v[ev].astype(int).tolist() for k, v in cor.items()},
        "chance": chance_rate(hard),
        "erasure": diag,
        "leakage_audit": {
            "train_test_fact_overlap": len(set(data.train_ids) & set(data.test_ids)),
            "fit_eval_prompt_text_overlap": len(fit_prompts & test_prompts),
            "fit_eval_row_hash_overlap": fit_eval_row_hash_overlap(fit_matrices, [qry, cent]),
        },
    }
