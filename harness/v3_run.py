"""One v3 seed on a preloaded model: the v2 arms plus the paper's LEACE arms, all paired.

Pre-registration: docs/PREREG_v3_table2.md (commit PREREG_V3_COMMIT). The arm definitions, bootstrap
offsets, and pooling are the v2 ones (harness/v2_run.py) and the paper's LEACE call
(vendor/gluing-lc/experiments/utils/leace.py). The only structural change from v2 is that the model is
loaded once per container, with a pinned revision, and reused across seeds.
"""
from __future__ import annotations

import hashlib
import json
import sys
from typing import Any, Dict, List, Optional

import numpy as np
import torch

from harness.paths import EXPERIMENTS, VENDOR
from harness.v2_run import (
    FROZEN,
    K,
    N_BOOT,
    _apply_zca,
    _choose_edge,
    _h0,
    _lists,
    _rows,
    _score,
    _zca_parts,
)
from harness.v2_stats import chance_rate, eval_mask, item_bootstrap_diffs, mcnemar_exact
from harness.encode_model import model_depth, pack_prompt_embeddings

if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))
if str(EXPERIMENTS) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS))

from utils.leace import fit_leace_eraser, top_pcs  # noqa: E402
from utils.model_io import pooled_hidden_states  # noqa: E402
from utils.retrieval import HeldOutConfig, HeldOutRetrieval, make_train_pairs  # noqa: E402

from harness.v3_config import (  # noqa: E402
    ARMS,
    BOOT_OFFSETS,
    CONFIRMATORY,
    HOLDOUT,
    ALL_MODELS,
    MODELS,
    MODELS_V3B,
    PAPER_SEED,
    PREREG_V3B_FILE_COMMIT,
    PREREG_V3_COMMIT,
    SHUFFLE_SEEDS,
)

FROZEN_V3 = {
    **{k: v for k, v in FROZEN.items() if k not in ("prereg_commit", "dtype")},
    "protocol": "v3_table2",
    "prereg_v2_commit": FROZEN["prereg_commit"],
    "prereg_v3_commit": PREREG_V3_COMMIT,
    "weights_dtype": "fp16",
    "pool_dtype": "fp32",
    "max_length": 64,
    "batch_size": 8,
    "models": {m: v["revision"] for m, v in MODELS.items()},
    "confirmatory_seeds": CONFIRMATORY,
    "holdout_seeds": HOLDOUT,
    "paper_seed": PAPER_SEED,
    "boot_offsets": BOOT_OFFSETS,
}


class NonFiniteActivations(RuntimeError):
    """Raised when pooled activations contain NaN or inf (the pre-registered bf16 trigger)."""


def _protocol_extra(model: str) -> Dict:
    """v3b models carry the v3b addendum in their frozen config; v3 models keep the exact v3 config."""
    if model in MODELS_V3B:
        return {"protocol": "v3b_gated", "prereg_v3b_file_commit": PREREG_V3B_FILE_COMMIT, "revision": MODELS_V3B[model]["revision"]}
    return {}


def config_sha256(extra: Optional[Dict] = None) -> str:
    payload = dict(FROZEN_V3)
    if extra:
        payload.update(extra)
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def load_model(name: str, revision: Optional[str], dtype: torch.dtype = torch.float16):
    """The v2 loader (vendor utils/model_io.load_causal_model, quantize='none') with a pinned revision."""
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(name, revision=revision)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    lm = AutoModelForCausalLM.from_pretrained(name, revision=revision, device_map="auto", torch_dtype=dtype)
    lm.train(False)
    return lm, tok


def _rowhash(X: np.ndarray) -> set:
    return {hashlib.sha1(np.ascontiguousarray(r).tobytes()).hexdigest() for r in X}


def encode_lists(lm, tok, lists: List[List[str]]) -> tuple[List[np.ndarray], int, int]:
    depth = model_depth(lm)
    layer = int(FROZEN["layer_frac"] * depth)
    outs = [
        pooled_hidden_states(lm, tok, t, layer, batch_size=8, max_length=64, fp32_pool=True).numpy()
        for t in lists
    ]
    bad = int(sum((~np.isfinite(o)).sum() for o in outs))
    if bad:
        raise NonFiniteActivations(f"{bad} non-finite pooled values at layer {layer}")
    return outs, layer, int(lm.config.hidden_size)


def fit_paper_leace(H_a: np.ndarray, seed: int):
    """The paper's call, ``fit_leace_eraser(H_a, seed)``, in float32 as upstream.

    torch 2.5.1's CPU ``linalg.eigh`` (MKL ssyevd) fails with "Argument 8 has illegal value" once the
    float32 workspace size stops being exactly representable (hidden size above about 2,900, so the 7B
    models). Only then is the same call repeated in float64. The dtype used is recorded per seed.
    """
    try:
        return fit_leace_eraser(torch.from_numpy(H_a.astype(np.float32)), seed), torch.float32
    except RuntimeError as exc:
        if "eigh" not in str(exc) and "illegal value" not in str(exc):
            raise
        return fit_leace_eraser(torch.from_numpy(H_a.astype(np.float64)), seed), torch.float64


def _erase(eraser, X: np.ndarray, dtype) -> np.ndarray:
    t = torch.from_numpy(X.astype(np.float64 if dtype == torch.float64 else np.float32))
    return eraser(t).detach().cpu().numpy().astype(np.float32)


def run_v3_seed(lm, tok, *, model: str, seed: int, dtype_label: str = "fp16") -> Dict[str, Any]:
    cfg = HeldOutConfig(model=model, n_facts=FROZEN["n_facts"], seed=seed, edge_dim=128, quantize="none", k=K)
    data = HeldOutRetrieval.from_args(cfg)
    lists = _lists(data)
    outs, layer, d = encode_lists(lm, tok, lists)
    H_a, H_b, cent, qry = outs[0], outs[1], outs[3], outs[4]
    prompt_to = pack_prompt_embeddings(data.facts, data.train_ids, data, outs[2], outs[3], outs[4])
    facts = data.facts
    q_ids = data.split["query_fact_id"]
    c_ids = data.split["centroid_fact_id"]
    hard = data.hard_restrict
    ev = eval_mask(len(q_ids), hard)

    # Leakage audit: every fitting row comes from train facts only.
    train_set, test_set = set(data.train_ids), set(data.test_ids)
    pa, pb = make_train_pairs(facts, data.train_ids)
    fit_prompts = set(pa) | set(pb) | {e for i in data.train_ids for e in facts[i]["expressions"]}
    test_prompts = set(data.centroid_prompts) | set(data.query_prompts)
    H_tr = _rows(facts, data.train_ids, prompt_to)
    row_overlap = len((_rowhash(H_a) | _rowhash(H_tr)) & (_rowhash(qry) | _rowhash(cent)))
    audit = {
        "train_test_fact_overlap": len(train_set & test_set),
        "fit_eval_prompt_text_overlap": len(fit_prompts & test_prompts),
        "fit_eval_row_hash_overlap": row_overlap,
    }
    audit["passed"] = all(v == 0 for v in audit.values())

    sweep = _choose_edge(facts, data.train_ids, prompt_to, seed)
    edge = sweep["chosen_edge_dim"]
    mean, W, P, eps = _zca_parts(H_tr, K)
    basis_m = _h0(H_a, H_b, edge)
    basis_authors = basis_m if edge == 128 else _h0(H_a, H_b, 128)

    accs: Dict[str, float] = {}
    cor: Dict[str, np.ndarray] = {}
    for name, basis in (("M", basis_m), ("M_authors", basis_authors), ("B0", None)):
        accs[name], cor[name], _ = _score(qry, cent, q_ids, c_ids, hard, basis)
    qz, cz = _apply_zca(qry, mean, W), _apply_zca(cent, mean, W)
    accs["B3_full"], cor["B3_full"], _ = _score(qz, cz, q_ids, c_ids, hard, None)
    accs["B3_20"], cor["B3_20"], _ = _score(qz, cz, q_ids, c_ids, hard, P)

    eraser, leace_dtype = fit_paper_leace(H_a, seed)
    ql = _erase(eraser, qry, leace_dtype)
    cl = _erase(eraser, cent, leace_dtype)
    leace_k = top_pcs(_erase(eraser, H_a, leace_dtype), K)
    accs["LEACE_full"], cor["LEACE_full"], _ = _score(ql, cl, q_ids, c_ids, hard, None)
    accs["LEACE_20"], cor["LEACE_20"], _ = _score(ql, cl, q_ids, c_ids, hard, leace_k)
    rel = np.linalg.norm(qry - ql, axis=1) / (np.linalg.norm(qry, axis=1) + 1e-12)

    contrasts = {}
    for name, off in BOOT_OFFSETS.items():
        a, b = name.split("_minus_")
        reps = item_bootstrap_diffs(cor[a], cor[b], ev, N_BOOT, 1000 + seed + off)
        contrasts[name] = {
            "point": float(cor[a][ev].mean() - cor[b][ev].mean()),
            "seed_mean": float(np.nanmean(reps)),
            "boot_reps": [float(x) for x in reps],
            "mcnemar": mcnemar_exact(cor[a], cor[b], ev),
        }
    acc_reps = {
        n: [float(x) for x in item_bootstrap_diffs(cor[n], np.zeros_like(cor[n]), ev, N_BOOT, 5000 + seed + i)]
        for i, n in enumerate(ARMS)
    }

    out: Dict[str, Any] = {
        "protocol": "v3b_gated" if model in MODELS_V3B else "v3_table2",
        "prereg_v3_commit": PREREG_V3_COMMIT,
        "prereg_v3b_file_commit": PREREG_V3B_FILE_COMMIT if model in MODELS_V3B else None,
        "attn_implementation": getattr(lm.config, "_attn_implementation", None),
        "config_sha256": config_sha256({"model": model, "seed": seed, "weights_dtype": dtype_label, **_protocol_extra(model)}),
        "frozen_sha256": config_sha256(_protocol_extra(model)),
        "model": model,
        "label": ALL_MODELS.get(model, {}).get("label", model),
        "revision": ALL_MODELS.get(model, {}).get("revision"),
        "weights_dtype": dtype_label,
        "seed": seed,
        "layer": int(layer),
        "n_layers": int(model_depth(lm)),
        "hidden_dim": int(d),
        "n_train_rows": int(H_tr.shape[0]),
        "n_pair_rows": int(H_a.shape[0]),
        "n_eval": int(ev.sum()),
        "n_test_facts": len(data.test_ids),
        "accuracies": accs,
        "chosen_edge_dim": int(edge),
        "sweep": sweep,
        "eps": eps,
        "contrasts": contrasts,
        "acc_boot_reps": acc_reps,
        "correct": {k: v[ev].astype(int).tolist() for k, v in cor.items()},
        "chance": chance_rate(hard),
        "leace_diag": {
            "mean_rel_change_queries": float(rel.mean()),
            "max_rel_change_queries": float(rel.max()),
            "agree_LEACE_full_vs_B0": float((cor["LEACE_full"][ev] == cor["B0"][ev]).mean()),
            "fit_dtype": "float64" if leace_dtype == torch.float64 else "float32",
        },
        "leakage_audit": audit,
    }
    if seed in SHUFFLE_SEEDS:
        rng = np.random.default_rng(seed + 99)
        relations = list(data.split["query_relation_id"])
        shuffled = np.array(q_ids, copy=True)
        for r in set(relations):
            idx = [i for i, x in enumerate(relations) if x == r]
            shuffled[idx] = rng.permutation(shuffled[idx])
        sh = {}
        for name, basis, Xq, Xc in (
            ("M", basis_m, qry, cent),
            ("B0", None, qry, cent),
            ("B3_full", None, qz, cz),
            ("B3_20", P, qz, cz),
            ("LEACE_full", None, ql, cl),
        ):
            acc, correct, _ = _score(Xq, Xc, shuffled, c_ids, hard, basis)
            sh[name] = {
                "accuracy": acc,
                "boot_reps": [float(x) for x in item_bootstrap_diffs(correct, np.zeros_like(correct), ev, N_BOOT, 3000 + seed)],
            }
        out["shuffled_label"] = {
            "accuracies": {k: v["accuracy"] for k, v in sh.items()},
            "boot_reps": {k: v["boot_reps"] for k, v in sh.items()},
            "chance": out["chance"],
        }
    return out
