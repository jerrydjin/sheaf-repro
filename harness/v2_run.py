"""One v2 seed: authors' M, validation-chosen M, fixed-ε B3 full and B3-20."""
from __future__ import annotations

import hashlib
import json
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from harness.arms import zca_matrix
from harness.encode_model import encode_pretrained_lists, encode_random_model, pack_prompt_embeddings
from harness.paths import EXPERIMENTS, VENDOR
from harness.retrieval_ext import retrieval_with_basis_masks
from harness.v2_stats import (
    accuracy_on,
    chance_rate,
    eval_mask,
    item_bootstrap_diffs,
    mcnemar_exact,
)

if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))

from sheafint import fit_h0_pca  # noqa: E402
from utils.datasets import build_centroid_query_split, hard_restrict_by_relation  # noqa: E402
from utils.retrieval import HeldOutConfig, HeldOutRetrieval, make_train_pairs  # noqa: E402

PREREG_COMMIT = "e538e902e8ede4a576880632dab4c8306b904f01"
EDGE_DIMS = (32, 64, 128, 256)
K = 20
EPS_FRAC = 1e-2
N_BOOT = 2000

FROZEN = {
    "prereg_commit": PREREG_COMMIT,
    "edge_dims": list(EDGE_DIMS),
    "k": K,
    "eps_frac": EPS_FRAC,
    "val_frac_of_train": 0.30,
    "val_perm_offset": 17,
    "n_facts": 500,
    "train_frac": 0.70,
    "layer_frac": 0.67,
    "item_bootstrap": N_BOOT,
    "pooling": "mean",
    "dtype": "fp32",
    "distractors": "same-relation",
    "b3_tuning": "none; eps = 1e-2 * tr(Sigma)/d",
}


def config_sha256(extra: Optional[Dict] = None) -> str:
    payload = dict(FROZEN)
    if extra:
        payload.update(extra)
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def _lists(data: HeldOutRetrieval):
    pair_a, pair_b = make_train_pairs(data.facts, data.train_ids)
    train_exprs = [p for i in data.train_ids for p in data.facts[i]["expressions"]]
    return [pair_a, pair_b, train_exprs, data.centroid_prompts, data.query_prompts]


def _encode(model, data, seed, random_weights, device):
    lists = _lists(data)
    cfg_layer = 0.67
    if random_weights:
        outs, layer, d = encode_random_model(model, lists, cfg_layer, None, 8, device)
    else:
        outs, layer, d = encode_pretrained_lists(model, lists, cfg_layer, None, 8)
    prompt_to = pack_prompt_embeddings(data.facts, data.train_ids, data, outs[2], outs[3], outs[4])
    return outs[0], outs[1], outs[3], outs[4], layer, d, prompt_to, lists[0], lists[1]


def _rows(facts, ids, prompt_to) -> np.ndarray:
    rows = []
    for fid in ids:
        for expr in facts[fid]["expressions"]:
            if expr in prompt_to:
                rows.append(prompt_to[expr])
    return np.stack(rows).astype(np.float32)


def _pairs_from_prompts(prompts_a, prompts_b, prompt_to, H_a, H_b):
    """Train-pair matrices are already aligned with make_train_pairs order."""
    return H_a, H_b


def _subset_pairs(facts, ids, prompt_to) -> Tuple[np.ndarray, np.ndarray]:
    a, b = make_train_pairs(facts, ids)
    return (
        np.stack([prompt_to[p] for p in a]).astype(np.float32),
        np.stack([prompt_to[p] for p in b]).astype(np.float32),
    )


def _split_embeddings(facts, ids, prompt_to, seed):
    split = build_centroid_query_split(facts, ids, seed=seed)
    q = np.stack([prompt_to[p] for p in split["query_prompts"]]).astype(np.float32)
    c = np.stack([prompt_to[p] for p in split["centroid_prompts"]]).astype(np.float32)
    hard = hard_restrict_by_relation(facts, ids, split["query_relation_id"])
    return q, c, np.array(split["query_fact_id"]), np.array(split["centroid_fact_id"]), hard


def _score(q, c, q_ids, c_ids, hard, basis=None):
    acc, correct = retrieval_with_basis_masks(q, c, basis, c_ids, q_ids, restrict_to=hard)
    ev = eval_mask(len(q_ids), hard)
    return acc, correct, ev


def _zca_parts(train_X: np.ndarray, k: int = 20):
    mean = train_X.mean(axis=0)
    centered = train_X - mean
    n = max(centered.shape[0] - 1, 1)
    cov = (centered.T @ centered) / n
    eps = EPS_FRAC * float(np.trace(cov)) / cov.shape[0]
    W = zca_matrix(cov, eps).astype(np.float32)
    Z = centered @ W
    _, _, vt = np.linalg.svd(Z, full_matrices=False)
    P = vt[:k].T.astype(np.float32)
    return mean.astype(np.float32), W, P, float(eps)


def _apply_zca(X, mean, W):
    return (X - mean) @ W


def _h0(H_a, H_b, edge_dim: int) -> np.ndarray:
    return fit_h0_pca(torch.from_numpy(H_a), torch.from_numpy(H_b), k=K, edge_dim=edge_dim)


def _choose_edge(facts, train_ids, prompt_to, seed) -> Dict[str, Any]:
    rng = np.random.default_rng(seed + 17)
    perm = rng.permutation(np.array(train_ids))
    n_val = max(1, int(round(0.30 * len(perm))))
    val_ids = [int(x) for x in perm[:n_val]]
    fit_ids = [int(x) for x in perm[n_val:]]
    H_a, H_b = _subset_pairs(facts, fit_ids, prompt_to)
    vq, vc, vqid, vcid, vhard = _split_embeddings(facts, val_ids, prompt_to, seed + 17)
    scores = {}
    for edge in EDGE_DIMS:
        basis = _h0(H_a, H_b, edge)
        acc, _, ev = _score(vq, vc, vqid, vcid, vhard, basis)
        scores[str(edge)] = acc
    best = max(scores.values())
    tied = [e for e in EDGE_DIMS if scores[str(e)] == best]
    chosen = 128 if 128 in tied else min(tied)
    return {"val_scores": scores, "chosen_edge_dim": int(chosen), "n_fit_facts": len(fit_ids), "n_val_facts": len(val_ids)}


def _contrast(name, correct_a, correct_b, ev, seed):
    reps = item_bootstrap_diffs(correct_a, correct_b, ev, N_BOOT, 1000 + seed)
    mc = mcnemar_exact(correct_a, correct_b, ev)
    return {
        "name": name,
        "seed_mean": float(np.nanmean(reps)),
        "boot_reps": [float(x) for x in reps],
        "mcnemar": mc,
    }


def run_v2_seed(
    *,
    model: str,
    seed: int,
    random_weights: bool = False,
    n_facts: int = 500,
    do_sweep: bool = True,
    do_shuffle: bool = False,
    device: str = "cpu",
) -> Dict[str, Any]:
    cfg = HeldOutConfig(model=model, n_facts=n_facts, seed=seed, edge_dim=128, quantize="none", k=K)
    data = HeldOutRetrieval.from_args(cfg)
    H_a, H_b, cent, qry, layer, d, prompt_to, _, _ = _encode(model, data, seed, random_weights, device)
    facts = data.facts
    q_ids = data.split["query_fact_id"]
    c_ids = data.split["centroid_fact_id"]
    hard = data.hard_restrict
    ev = eval_mask(len(q_ids), hard)

    sweep = None
    if do_sweep and not random_weights:
        sweep = _choose_edge(facts, data.train_ids, prompt_to, seed)
        edge = sweep["chosen_edge_dim"]
    else:
        edge = 128

    H_tr = _rows(facts, data.train_ids, prompt_to)
    mean, W, P, eps = _zca_parts(H_tr, K)
    basis_m = _h0(H_a, H_b, edge)
    basis_authors = basis_m if edge == 128 else _h0(H_a, H_b, 128)

    arms_correct = {}
    accs = {}
    for name, basis, Xq, Xc in (
        ("M", basis_m, qry, cent),
        ("M_authors", basis_authors, qry, cent),
        ("B0", None, qry, cent),
    ):
        acc, correct, _ = _score(Xq, Xc, q_ids, c_ids, hard, basis)
        arms_correct[name] = correct
        accs[name] = acc

    qz, cz = _apply_zca(qry, mean, W), _apply_zca(cent, mean, W)
    acc, correct, _ = _score(qz, cz, q_ids, c_ids, hard, None)
    arms_correct["B3_full"] = correct
    accs["B3_full"] = acc
    acc, correct, _ = _score(qz, cz, q_ids, c_ids, hard, P)
    arms_correct["B3_20"] = correct
    accs["B3_20"] = acc

    contrasts = {
        "M_minus_B3_20": _contrast("M_minus_B3_20", arms_correct["M"], arms_correct["B3_20"], ev, seed),
        "B3_full_minus_M": _contrast("B3_full_minus_M", arms_correct["B3_full"], arms_correct["M"], ev, seed + 17),
        "M_minus_B0": _contrast("M_minus_B0", arms_correct["M"], arms_correct["B0"], ev, seed + 29),
    }
    # Drop bulky reps from a side channel? Keep them; aggregator needs them.
    out: Dict[str, Any] = {
        "protocol": "v2",
        "config_sha256": config_sha256({"model": model, "seed": seed, "random_weights": random_weights, "do_sweep": do_sweep and not random_weights}),
        "frozen_sha256": config_sha256(),
        "model": model,
        "seed": seed,
        "random_weights": random_weights,
        "layer": int(layer),
        "hidden_dim": int(d),
        "n_eval": int(ev.sum()),
        "accuracies": accs,
        "chosen_edge_dim": int(edge),
        "sweep": sweep,
        "eps": eps,
        "contrasts": contrasts,
        "chance": chance_rate(hard),
    }
    if do_shuffle:
        rng = np.random.default_rng(seed + 99)
        relations = list(data.split["query_relation_id"])
        shuffled = np.array(q_ids, copy=True)
        for rel in set(relations):
            idx = [i for i, r in enumerate(relations) if r == rel]
            shuffled[idx] = rng.permutation(shuffled[idx])
        sh_acc = {}
        for name, basis, Xq, Xc in (
            ("M", basis_m, qry, cent),
            ("B0", None, qry, cent),
            ("B3_full", None, qz, cz),
            ("B3_20", P, qz, cz),
        ):
            acc, correct, _ = _score(Xq, Xc, shuffled, c_ids, hard, basis)
            sh_acc[name] = {"accuracy": acc, "boot_mean_reps": [float(x) for x in item_bootstrap_diffs(correct, np.zeros_like(correct), ev, N_BOOT, 3000 + seed)]}
        out["shuffled_label"] = {"accuracies": {k: v["accuracy"] for k, v in sh_acc.items()}, "boot_reps": {k: v["boot_mean_reps"] for k, v in sh_acc.items()}, "chance": out["chance"]}
    return out


def positive_control(seed: int = 0) -> Dict[str, Any]:
    """Planted 20D signal, one 25× noise coordinate. Oracle subspace vs raw cosine."""
    rng = np.random.default_rng(seed)
    n_facts, n_par, d, k = 80, 4, 64, 20
    codes = rng.normal(size=(n_facts, k)).astype(np.float32)
    codes /= np.linalg.norm(codes, axis=1, keepdims=True) + 1e-8
    n = n_facts * n_par
    X = np.zeros((n, d), np.float32)
    labels = np.repeat(np.arange(n_facts), n_par)
    for i, f in enumerate(labels):
        X[i, 1 : 1 + k] = codes[f] + 0.05 * rng.normal(size=k).astype(np.float32)
        X[i, 0] = 25.0 * float(rng.normal())
    cent_idx = np.array([i for i in range(n) if (i % n_par) < 2])
    qry_idx = np.array([i for i in range(n) if (i % n_par) >= 2])
    cent, qry = X[cent_idx], X[qry_idx]
    c_ids, q_ids = labels[cent_idx], labels[qry_idx]
    hard = [list(range(n_facts)) for _ in range(len(q_ids))]
    oracle = np.zeros((d, k), np.float32)
    oracle[1 : 1 + k, :] = np.eye(k, dtype=np.float32)
    acc_o, cor_o, ev = _score(qry, cent, q_ids, c_ids, hard, oracle)
    acc_r, cor_r, _ = _score(qry, cent, q_ids, c_ids, hard, None)
    reps = item_bootstrap_diffs(cor_o, cor_r, ev, N_BOOT, 1000 + seed)
    return {
        "protocol": "v2_positive_control",
        "config_sha256": config_sha256({"control": "planted20", "seed": seed}),
        "frozen_sha256": config_sha256(),
        "accuracies": {"oracle20": acc_o, "raw": acc_r},
        "contrast_oracle_minus_raw": {"seed_mean": float(np.nanmean(reps)), "boot_reps": [float(x) for x in reps]},
        "n_eval": int(ev.sum()),
    }