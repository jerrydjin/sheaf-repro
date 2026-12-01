"""LEACE-full baseline on the frozen v2 protocol (diagnostic; does not change the v2 verdict).

Reuses the v2 data split, layer, pooling, k, eps and the per-seed validation-chosen edge dim
recorded in runtime/v2/{confirmatory,holdout}/*.json. Recomputes M, M_authors, B0, B3_full and B3_20
in the same process so every contrast is paired item by item, and checks them against the stored v2
accuracies.

LEACE arms
----------
* ``LEACE_full``     -- the paper's Table 2 ``LEACE_preserved``: exactly
  ``vendor/gluing-lc/experiments/utils/leace.py::fit_leace_eraser(H_a, seed)`` (train pair-A activations,
  z=1, against a seeded row permutation of the same activations, z=0), applied to held-out
  centroids and queries, scored with full-dimension cosine. Primary.
* ``LEACE_20``       -- the paper's ``LEACE_preserved_20d``: top-20 PCs of eraser(H_a) (``top_pcs``).
* ``LEACE_rel_full`` -- sensitivity, NOT the paper's arm: LEACE with one-hot CounterFact relation ids as the
  concept, fit on every train-fact expression (z = relation of the fact). Erases linear relation
  information, which is shared by every candidate in hard same-relation retrieval.
"""
from __future__ import annotations

import hashlib
import sys
from typing import Any, Dict

import numpy as np
import torch

from harness.paths import EXPERIMENTS, VENDOR
from harness.v2_run import (
    K,
    N_BOOT,
    _apply_zca,
    _encode,
    _h0,
    _rows,
    _score,
    _zca_parts,
    config_sha256,
)
from harness.v2_stats import eval_mask, item_bootstrap_diffs, mcnemar_exact

if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))

from concept_erasure import LeaceFitter  # noqa: E402
from utils.leace import fit_leace_eraser, top_pcs  # noqa: E402
from utils.retrieval import HeldOutConfig, HeldOutRetrieval, make_train_pairs  # noqa: E402

BOOT_OFFSETS = {
    "M_minus_LEACE_full": 41,
    "B3_full_minus_LEACE_full": 53,
    "LEACE_full_minus_B0": 67,
    "M_minus_LEACE_rel_full": 71,
    "LEACE_rel_full_minus_B0": 79,
    "B3_full_minus_LEACE_rel_full": 83,
    "M_minus_LEACE_20": 89,
}


def _rowhash(X: np.ndarray) -> set:
    return {hashlib.sha1(np.ascontiguousarray(r).tobytes()).hexdigest() for r in X}


def _eraser_diag(eraser, X: np.ndarray) -> Dict[str, float]:
    t = torch.from_numpy(X.astype(np.float32))
    Y = eraser(t).detach().cpu().numpy()
    D = X - Y
    rel = np.linalg.norm(D, axis=1) / (np.linalg.norm(X, axis=1) + 1e-12)
    s = np.linalg.svd(D - D.mean(0), compute_uv=False)
    return {
        "mean_rel_change": float(rel.mean()),
        "max_rel_change": float(rel.max()),
        "erased_numerical_rank": int((s > 1e-4 * max(float(s[0]), 1e-12)).sum()) if s.size else 0,
    }


def run_leace_seed(*, model: str, seed: int, edge_dim: int, device: str = "cpu") -> Dict[str, Any]:
    cfg = HeldOutConfig(model=model, n_facts=500, seed=seed, edge_dim=128, quantize="none", k=K)
    data = HeldOutRetrieval.from_args(cfg)
    H_a, H_b, cent, qry, layer, d, prompt_to, _, _ = _encode(model, data, seed, False, device)
    facts = data.facts
    q_ids = data.split["query_fact_id"]
    c_ids = data.split["centroid_fact_id"]
    hard = data.hard_restrict
    ev = eval_mask(len(q_ids), hard)

    # --- leakage audit: every fitting row comes from train facts only ---
    train_set, test_set = set(data.train_ids), set(data.test_ids)
    assert not (train_set & test_set), "train/test fact overlap"
    pa, pb = make_train_pairs(facts, data.train_ids)
    train_prompts = {e for i in data.train_ids for e in facts[i]["expressions"]}
    test_prompts = set(data.centroid_prompts) | set(data.query_prompts)
    fit_prompts = set(pa) | set(pb) | train_prompts
    text_overlap = sorted(fit_prompts & test_prompts)
    H_tr = _rows(facts, data.train_ids, prompt_to)
    fit_hash = _rowhash(H_a) | _rowhash(H_tr)
    eval_hash = _rowhash(qry) | _rowhash(cent)
    row_overlap = len(fit_hash & eval_hash)
    test_facts_in_fit = sorted({i for i in data.test_ids for e in facts[i]["expressions"] if e in fit_prompts})

    # --- v2 arms (recomputed for pairing) ---
    mean, W, P, eps = _zca_parts(H_tr, K)
    basis_m = _h0(H_a, H_b, edge_dim)
    basis_authors = basis_m if edge_dim == 128 else _h0(H_a, H_b, 128)
    accs, cor = {}, {}
    for name, basis in (("M", basis_m), ("M_authors", basis_authors), ("B0", None)):
        accs[name], cor[name], _ = _score(qry, cent, q_ids, c_ids, hard, basis)
    qz, cz = _apply_zca(qry, mean, W), _apply_zca(cent, mean, W)
    accs["B3_full"], cor["B3_full"], _ = _score(qz, cz, q_ids, c_ids, hard, None)
    accs["B3_20"], cor["B3_20"], _ = _score(qz, cz, q_ids, c_ids, hard, P)

    # --- paper LEACE (exact upstream call) ---
    H_a_t = torch.from_numpy(H_a.astype(np.float32))
    eraser = fit_leace_eraser(H_a_t, seed)
    ql = eraser(torch.from_numpy(qry.astype(np.float32))).detach().cpu().numpy()
    cl = eraser(torch.from_numpy(cent.astype(np.float32))).detach().cpu().numpy()
    leace_k = top_pcs(eraser(H_a_t).detach().cpu().numpy(), K)
    accs["LEACE_full"], cor["LEACE_full"], _ = _score(ql, cl, q_ids, c_ids, hard, None)
    accs["LEACE_20"], cor["LEACE_20"], _ = _score(ql, cl, q_ids, c_ids, hard, leace_k)
    # concept signal actually present in the paper's labels: class-mean gap of z=1 vs permuted z=0
    perm = np.random.default_rng(seed).permutation(H_a.shape[0])
    gap = float(np.linalg.norm(H_a.mean(0) - H_a[perm].mean(0)) / (np.linalg.norm(H_a.mean(0)) + 1e-12))

    # --- sensitivity: relation-id concept ---
    tr_rel = [facts[i]["relation_id"] for i in data.train_ids for e in facts[i]["expressions"] if e in prompt_to]
    rels = sorted(set(tr_rel))
    Z = torch.zeros(len(tr_rel), len(rels))
    Z[torch.arange(len(tr_rel)), torch.tensor([rels.index(r) for r in tr_rel])] = 1.0
    eraser_rel = LeaceFitter.fit(torch.from_numpy(H_tr), Z).eraser
    qr = eraser_rel(torch.from_numpy(qry.astype(np.float32))).detach().cpu().numpy()
    cr = eraser_rel(torch.from_numpy(cent.astype(np.float32))).detach().cpu().numpy()
    accs["LEACE_rel_full"], cor["LEACE_rel_full"], _ = _score(qr, cr, q_ids, c_ids, hard, None)

    contrasts = {}
    for name, off in BOOT_OFFSETS.items():
        a, b = name.split("_minus_")
        reps = item_bootstrap_diffs(cor[a], cor[b], ev, N_BOOT, 1000 + seed + off)
        contrasts[name] = {
            "seed_mean": float(np.nanmean(reps)),
            "point": float(cor[a][ev].mean() - cor[b][ev].mean()),
            "boot_reps": [float(x) for x in reps],
            "mcnemar": mcnemar_exact(cor[a], cor[b], ev),
        }
    acc_reps = {
        n: [float(x) for x in item_bootstrap_diffs(cor[n], np.zeros_like(cor[n]), ev, N_BOOT, 5000 + seed)]
        for n in ("LEACE_full", "B0", "LEACE_20", "LEACE_rel_full")
    }
    return {
        "protocol": "v2_leace_diagnostic",
        "frozen_sha256": config_sha256(),
        "config_sha256_v2_seed": config_sha256({"model": model, "seed": seed, "random_weights": False, "do_sweep": True}),
        "model": model,
        "seed": seed,
        "layer": int(layer),
        "hidden_dim": int(d),
        "n_eval": int(ev.sum()),
        "edge_dim_used": int(edge_dim),
        "eps": eps,
        "accuracies": accs,
        "contrasts": contrasts,
        "acc_boot_reps": acc_reps,
        "correct": {k: v[ev].astype(int).tolist() for k, v in cor.items()},
        "leace_diag": {
            "paper_eraser_on_queries": _eraser_diag(eraser, qry),
            "paper_labels_class_mean_gap_rel": gap,
            "paper_fit_rows": int(2 * H_a.shape[0]),
            "rel_eraser_on_queries": _eraser_diag(eraser_rel, qry),
            "rel_n_classes": len(rels),
            "rel_fit_rows": int(len(tr_rel)),
            "agree_LEACE_full_vs_B0": float((cor["LEACE_full"][ev] == cor["B0"][ev]).mean()),
        },
        "leakage_audit": {
            "train_test_fact_overlap": len(train_set & test_set),
            "fit_eval_prompt_text_overlap": len(text_overlap),
            "fit_eval_prompt_text_overlap_examples": text_overlap[:5],
            "fit_eval_row_hash_overlap": row_overlap,
            "test_facts_with_fit_prompts": len(test_facts_in_fit),
            "n_fit_rows_paper_leace": int(H_a.shape[0]),
            "n_fit_rows_rel_leace": int(H_tr.shape[0]),
            "passed": len(train_set & test_set) == 0 and len(test_facts_in_fit) == 0,
        },
    }
