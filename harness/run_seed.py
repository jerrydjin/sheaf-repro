"""Single-seed protocol: encode, arms, diagnostics, bootstrap."""
from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import numpy as np
import torch

from harness.arms import (
    TrainStats,
    fit_train_stats,
    score_b3_eps_grid,
    score_full_state,
    score_sheaf_m,
    subsample_train_matrix,
)
from harness.encode_model import encode_pretrained_lists, encode_random_model, pack_prompt_embeddings
from harness.wpca import wpca20_basis
from harness.leace_arm import score_leace_preserved
from harness.leakage_audit import audit_train_stats_source
from harness.diagnostics import build_centroid_matrix, dim_contribution_shares, drop_top_variance_dims
from harness.paths import EXPERIMENTS, VENDOR
from harness.retrieval_ext import retrieval_with_basis_masks
from harness.stats import bootstrap_ci, mcnemar

if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))

from sheafint import fit_h0_pca  # noqa: E402
from utils.datasets import build_centroid_query_split, hard_restrict_by_relation  # noqa: E402
from utils.retrieval import HeldOutConfig, HeldOutRetrieval, make_train_pairs  # noqa: E402

FP32_POOL = dict(max_length=64, fp32_pool=True)


@dataclass
class HarnessConfig(HeldOutConfig):
    quantize: str = "none"


def _train_matrix_from_prompts(facts, train_ids, prompt_to_row) -> np.ndarray:
    rows = []
    for fid in train_ids:
        for expr in facts[fid]["expressions"]:
            if expr in prompt_to_row:
                rows.append(prompt_to_row[expr])
    return np.stack(rows, axis=0).astype(np.float32)


def _train_split_for_eps(facts, train_ids, prompt_to_row, seed: int):
    split = build_centroid_query_split(facts, train_ids, seed=seed + 17)
    q = np.stack([prompt_to_row[p] for p in split["query_prompts"]])
    c = np.stack([prompt_to_row[p] for p in split["centroid_prompts"]])
    hard = hard_restrict_by_relation(facts, train_ids, split["query_relation_id"])
    return q, c, np.array(split["query_fact_id"]), np.array(split["centroid_fact_id"]), hard


def _text_lists(data: HeldOutRetrieval):
    pair_a, pair_b = make_train_pairs(data.facts, data.train_ids)
    train_exprs = [p for i in data.train_ids for p in data.facts[i]["expressions"]]
    return [pair_a, pair_b, train_exprs, data.centroid_prompts, data.query_prompts], train_exprs


def encode_run(cfg: HarnessConfig, data: HeldOutRetrieval, device: str, random_weights: bool, layer_index=None):
    lists, train_exprs = _text_lists(data)
    if random_weights:
        outs, layer, d = encode_random_model(
            cfg.model, lists, cfg.layer_frac, layer_index, cfg.batch_size, device
        )
    else:
        outs, layer, d = encode_pretrained_lists(
            cfg.model, lists, cfg.layer_frac, layer_index, cfg.batch_size
        )
    prompt_to_row = pack_prompt_embeddings(
        data.facts, data.train_ids, data, outs[2], outs[3], outs[4]
    )
    return outs[0], outs[1], outs[3], outs[4], layer, d, prompt_to_row


def run_one_seed(
    *,
    model: str = "gpt2",
    seed: int = 0,
    n_facts: int = 500,
    k: int = 20,
    edge_dim: int = 128,
    random_weights: bool = False,
    device: Optional[str] = None,
    bootstrap_samples: int = 1000,
    layer_index: Optional[int] = None,
    whitening_train_frac: float = 1.0,
    include_wpca20: bool = False,
    include_eps_test_grid: bool = False,
) -> Dict[str, Any]:
    cfg = HarnessConfig(
        model=model,
        n_facts=n_facts,
        edge_dim=edge_dim,
        seed=seed,
        k=k,
        quantize="none",
    )
    data = HeldOutRetrieval.from_args(cfg)
    dev = device or ("cuda" if torch.cuda.is_available() else "cpu")

    H_a, H_b, cent, qry, layer, d, prompt_to_row = encode_run(
        cfg, data, dev, random_weights, layer_index
    )

    H_tr = subsample_train_matrix(
        data.facts, data.train_ids, prompt_to_row, whitening_train_frac, seed
    )
    fit_prompts = [
        expr
        for fid in data.train_ids
        for expr in data.facts[fid]["expressions"]
        if expr in prompt_to_row
    ]
    leakage_audit = audit_train_stats_source(
        data.facts, data.train_ids, data.test_ids, prompt_to_row, fit_prompts
    )
    eps_ctx = _train_split_for_eps(data.facts, data.train_ids, prompt_to_row, seed)
    q_eps, c_eps, q_ids, c_ids, hard_tr = eps_ctx
    stats = fit_train_stats(H_tr, select_eps_on=(q_eps, c_eps, q_ids, c_ids, hard_tr))

    h0 = fit_h0_pca(torch.from_numpy(H_a), torch.from_numpy(H_b), k=k, edge_dim=edge_dim)
    q_fact = data.split["query_fact_id"]
    c_fact = data.split["centroid_fact_id"]
    hard = data.hard_restrict

    arms = ["M", "B0", "B1", "B2", "B3"]
    results: Dict[str, Any] = {
        "seed": seed,
        "layer": layer,
        "hidden_dim": d,
        "n_test_queries": int(len(q_fact)),
        "eps_chosen": float(stats.eps_chosen),
        "eps_grid_train_acc": stats.eps_grid,
        "whitening_leakage_audit": leakage_audit,
        "whitening_train_frac": whitening_train_frac,
    }
    masks: Dict[str, np.ndarray] = {}

    for arm in arms:
        if arm == "M":
            acc, mask = score_sheaf_m(qry, cent, q_fact, c_fact, hard, h0)
        else:
            acc, mask = score_full_state(qry, cent, q_fact, c_fact, hard, arm, stats)
        mean, lo, hi = bootstrap_ci(mask, n_resamples=bootstrap_samples, seed=seed + 99)
        results[arm] = {"accuracy": acc, "bootstrap_mean": mean, "ci_95_low": lo, "ci_95_high": hi}
        masks[arm] = mask

    results["mcnemar_M_vs_B3"] = mcnemar(masks["M"], masks["B3"])

    cent_mat, _ = build_centroid_matrix(cent, c_fact, q_fact)
    query_idx = np.arange(len(q_fact))
    results["diagnostics"] = {
        "B0_dim_shares": dim_contribution_shares(qry, cent_mat, query_idx),
        "B0_drop_top_var_dims": {
            f"drop_{kd}": drop_top_variance_dims(
                qry, cent, c_fact, q_fact, hard, H_tr.var(axis=0), kd,
            )
            for kd in (1, 5, 10)
        },
    }
    pca20 = np.linalg.svd(H_tr - H_tr.mean(0), full_matrices=False)[2][:k].T
    acc_pca, _ = retrieval_with_basis_masks(qry, cent, pca20, c_fact, q_fact, hard)
    rng = np.random.default_rng(seed + 7)
    rand20, _ = np.linalg.qr(rng.standard_normal((d, k)).astype(np.float32))
    acc_rand, _ = retrieval_with_basis_masks(qry, cent, rand20, c_fact, q_fact, hard)
    results["diagnostics"]["PCA_20"] = float(acc_pca)
    results["diagnostics"]["Rand_20"] = float(acc_rand)
    if include_wpca20:
        basis, wmean = wpca20_basis(H_tr, k=k)
        Q = (qry - wmean) @ basis
        C = (cent - wmean) @ basis
        acc_w, _ = retrieval_with_basis_masks(Q, C, None, c_fact, q_fact, hard)
        results["B3_WPCA20"] = {"accuracy": float(acc_w)}

    if include_eps_test_grid:
        results["B3_eps_test_grid"] = score_b3_eps_grid(
            qry, cent, q_fact, c_fact, hard, H_tr, eps_ctx
        )

    try:
        acc_leace, _ = score_leace_preserved(H_a, qry, cent, q_fact, c_fact, hard, seed)
        results["LEACE_preserved_diagnostic"] = {"accuracy": float(acc_leace)}
    except Exception as exc:  # diagnostic only; never replaces B2
        results["LEACE_preserved_diagnostic"] = {"error": str(exc)}

    results["random_weights_control"] = random_weights
    results["model"] = model
    results["arm_notes"] = {
        "B2": "per-dim z-score (pre-registration). Not LEACE.",
        "LEACE_preserved_diagnostic": "train-only LEACE eraser; not a verdict arm",
    }
    return results