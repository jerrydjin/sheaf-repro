"""Single-seed protocol: encode, arms, diagnostics, bootstrap."""
from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import numpy as np
import torch

from harness.arms import TrainStats, fit_train_stats, score_full_state, score_sheaf_m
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
from utils.model_io import n_layers, pooled_hidden_states  # noqa: E402
from utils.retrieval import HeldOutConfig, HeldOutRetrieval, encode, make_train_pairs  # noqa: E402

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


def encode_gpt2(cfg: HarnessConfig, data: HeldOutRetrieval):
    pair_a, pair_b = make_train_pairs(data.facts, data.train_ids)
    train_exprs = [p for i in data.train_ids for p in data.facts[i]["expressions"]]
    lists = [pair_a, pair_b, train_exprs, data.centroid_prompts, data.query_prompts]
    tensors, layer, d = encode(cfg, lists, **FP32_POOL)
    H_a, H_b, H_tr, cent_t, qry_t = [t.numpy() for t in tensors]
    all_prompts = train_exprs + data.centroid_prompts + data.query_prompts
    H_stack = np.concatenate([H_tr, cent_t, qry_t], axis=0)
    prompt_to_row = {p: H_stack[i] for i, p in enumerate(all_prompts)}
    return H_a, H_b, cent_t, qry_t, layer, d, prompt_to_row


def encode_random_gpt2(cfg: HarnessConfig, data: HeldOutRetrieval, device: str):
    from transformers import AutoTokenizer, GPT2Config, GPT2LMHeadModel

    tok = AutoTokenizer.from_pretrained("gpt2")
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = GPT2LMHeadModel(GPT2Config.from_pretrained("gpt2"))
    model.eval().to(device)
    layer = int(cfg.layer_frac * n_layers(model))
    pair_a, pair_b = make_train_pairs(data.facts, data.train_ids)
    train_exprs = [p for i in data.train_ids for p in data.facts[i]["expressions"]]
    lists = [pair_a, pair_b, train_exprs, data.centroid_prompts, data.query_prompts]
    outs = [
        pooled_hidden_states(model, tok, t, layer, batch_size=cfg.batch_size, **FP32_POOL).numpy()
        for t in lists
    ]
    all_prompts = train_exprs + data.centroid_prompts + data.query_prompts
    H_stack = np.concatenate(outs[2:], axis=0)
    prompt_to_row = {p: H_stack[i] for i, p in enumerate(all_prompts)}
    hidden = int(model.config.hidden_size)
    del model
    torch.cuda.empty_cache()
    return outs[0], outs[1], outs[3], outs[4], layer, hidden, prompt_to_row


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

    if random_weights:
        H_a, H_b, cent, qry, layer, d, prompt_to_row = encode_random_gpt2(cfg, data, dev)
    else:
        H_a, H_b, cent, qry, layer, d, prompt_to_row = encode_gpt2(cfg, data)

    H_tr = _train_matrix_from_prompts(data.facts, data.train_ids, prompt_to_row)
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
    results["random_weights_control"] = random_weights
    return results