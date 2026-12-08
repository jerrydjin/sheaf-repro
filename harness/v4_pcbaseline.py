"""v4 PC-removal baseline across all 8 Table-2 models (docs/PREREG_v4_pcbaseline.md).

Pure helper functions and constants are importable with numpy/torch/concept_erasure only (no network
at import). Heavy model/dataset/vendor imports stay inside ``run_pcbaseline_seed``.
"""
from __future__ import annotations

import sys
from typing import Any

import numpy as np

from harness.paths import EXPERIMENTS, VENDOR
from harness.real_leace import (
    erase,
    erasure_check,
    fit_leace,
    pair_concept_rows,
)
from harness.v4_config import MODELS_V4, REVISIONS, SEEDS
from harness.v4_controls import (
    edit_direction_diag,
    project_out,
    top_pcs_centered,
)

PREREG_V4_PCBASELINE_FILE = "docs/PREREG_v4_pcbaseline.md"

MODELS_PC = list(MODELS_V4)
SEEDS_PC = {
    "confirmatory": list(SEEDS["confirmatory"]),
    "holdout": list(SEEDS["holdout"]),
}
ARMS_PC = (
    "M_authors",
    "B0",
    "LEACE_pair_full",
    "B0_rm_top1",
    "B0_rm_top2",
    "B0_rm_top1_Ha",
    "B0_rm_top2_Ha",
)
TRANSFORMED_ARMS_PC = (
    "LEACE_pair_full",
    "B0_rm_top1",
    "B0_rm_top2",
    "B0_rm_top1_Ha",
    "B0_rm_top2_Ha",
)


def _unit_vec(v: np.ndarray) -> np.ndarray:
    u = np.asarray(v, dtype=np.float64).reshape(-1)
    n = float(np.linalg.norm(u))
    return u / n if n > 0.0 else u


def top_pcs_and_var_shares(H: np.ndarray, k: int = 2) -> tuple[np.ndarray, list[float]]:
    """Top-``k`` orthonormal principal directions (``d x k``) and variance shares from mean-centred ``H``."""
    H64 = np.asarray(H, dtype=np.float64)
    Hc = H64 - H64.mean(axis=0, keepdims=True)
    pcs = top_pcs_centered(H64, k)
    total_var = float(np.sum(Hc * Hc))
    proj = Hc @ pcs
    shares = [
        float(np.sum(proj[:, i] * proj[:, i]) / total_var) if total_var > 0.0 and i < pcs.shape[1] else 0.0
        for i in range(k)
    ]
    return pcs, shares


def _ensure_vendor_paths() -> None:
    if str(VENDOR) not in sys.path:
        sys.path.insert(0, str(VENDOR))
    if str(EXPERIMENTS) not in sys.path:
        sys.path.insert(0, str(EXPERIMENTS))


def run_pcbaseline_seed(
    lm: Any,
    tok: Any,
    *,
    model: str,
    seed: int,
    dtype_label: str = "fp16",
) -> dict[str, Any]:
    """Run all v4 PC-baseline arms on one preloaded model and seed, paired item by item."""
    _ensure_vendor_paths()
    from utils.retrieval import HeldOutConfig, HeldOutRetrieval

    from harness.encode_model import model_depth, pack_prompt_embeddings
    from harness.v2_run import FROZEN, K, _h0, _lists, _score
    from harness.v2_stats import chance_rate, eval_mask
    from harness.v3_run import encode_lists
    from harness.v4_run import fit_eval_row_hash_overlap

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

    accs: dict[str, float] = {}
    cor: dict[str, np.ndarray] = {}
    edit_diag: dict[str, dict[str, float]] = {}

    # Reference arms: M_authors (H0 20D, edge 128) and B0 (full-dim cosine).
    basis_authors = _h0(H_a, H_b, 128)
    accs["M_authors"], cor["M_authors"], _ = _score(qry, cent, q_ids, c_ids, hard, basis_authors)
    accs["B0"], cor["B0"], _ = _score(qry, cent, q_ids, c_ids, hard, None)

    # Exact v4 primary pair-concept fit rows and geometric directions.
    Xp, zp = pair_concept_rows(facts, data.train_ids, H_a, prompt_to, seed)
    mu_xp = Xp.astype(np.float64).mean(axis=0)
    mean_dir_xp = _unit_vec(mu_xp)
    pcs2_xp, var_shares_xp = top_pcs_and_var_shares(Xp, 2)
    pc1_xp = pcs2_xp[:, 0]
    pcs2_ha, var_shares_ha = top_pcs_and_var_shares(H_a, 2)
    pc1_ha = pcs2_ha[:, 0]

    # LEACE_pair_full (exact v4 primary: pair_concept_rows + fit_leace float64).
    er_pair, dt_pair = fit_leace(Xp, zp)
    q_pair, c_pair = erase(er_pair, qry, dt_pair), erase(er_pair, cent, dt_pair)
    accs["LEACE_pair_full"], cor["LEACE_pair_full"], _ = _score(q_pair, c_pair, q_ids, c_ids, hard, None)
    erasure_pair = erasure_check(Xp, zp, er_pair, dt_pair, probe=False)
    edit_diag["LEACE_pair_full"] = edit_direction_diag(qry, q_pair, mean_dir_xp, pc1_xp)
    fit_dtype_str = str(dt_pair).replace("torch.", "")

    # Principal-direction removal arms (projected out of uncentred queries and centroids).
    for arm, dirs in (
        ("B0_rm_top1", pc1_xp),
        ("B0_rm_top2", pcs2_xp),
        ("B0_rm_top1_Ha", pc1_ha),
        ("B0_rm_top2_Ha", pcs2_ha),
    ):
        qa = project_out(qry, dirs)
        ca = project_out(cent, dirs)
        accs[arm], cor[arm], _ = _score(qa, ca, q_ids, c_ids, hard, None)
        edit_diag[arm] = edit_direction_diag(qry, qa, mean_dir_xp, pc1_xp)

    diagnostics = {
        "abs_cos_pc1_xp_mean_dir_xp": float(abs(np.dot(pc1_xp, mean_dir_xp))),
        "abs_cos_pc1_xp_pc1_ha": float(abs(np.dot(pc1_xp, pc1_ha))),
        "pc1_xp_var_share": float(var_shares_xp[0]),
        "pc2_xp_var_share": float(var_shares_xp[1]),
        "pc1_ha_var_share": float(var_shares_ha[0]),
        "pc2_ha_var_share": float(var_shares_ha[1]),
        "rel_change_queries": {
            arm: float(edit_diag[arm]["rel_change_mean"])
            for arm in TRANSFORMED_ARMS_PC
        },
    }

    # Leakage audit: train/test fact overlap, prompt-text overlap, and row-hash overlap.
    test_prompts = set(data.centroid_prompts) | set(data.query_prompts)
    fit_prompts = {e for i in data.train_ids for e in facts[i]["expressions"]}
    row_hash_overlap = fit_eval_row_hash_overlap(
        [np.asarray(Xp, dtype=np.float32), np.asarray(H_a, dtype=np.float32)],
        [np.asarray(qry, dtype=np.float32), np.asarray(cent, dtype=np.float32)],
    )

    agree_with_b0 = {
        arm: float((cor[arm][ev] == cor["B0"][ev]).mean())
        for arm in ARMS_PC
    }

    return {
        "protocol": "v4_pcbaseline",
        "prereg_file": PREREG_V4_PCBASELINE_FILE,
        "model": model,
        "revision": REVISIONS.get(model),
        "weights_dtype": dtype_label,
        "seed": int(seed),
        "layer": int(layer),
        "n_layers": int(model_depth(lm)),
        "hidden_dim": int(d),
        "n_pair_rows": int(H_a.shape[0]),
        "n_xp_rows": int(Xp.shape[0]),
        "n_eval": int(ev.sum()),
        "n_test_facts": len(data.test_ids),
        "chance": chance_rate(hard),
        "accuracies": {arm: float(accs[arm]) for arm in ARMS_PC},
        "correct": {arm: cor[arm][ev].astype(int).tolist() for arm in ARMS_PC},
        "agree_with_B0": agree_with_b0,
        "erasure": {"LEACE_pair_full": erasure_pair},
        "edit_diag": edit_diag,
        "diagnostics": diagnostics,
        "fit_dtype": fit_dtype_str,
        "fit_dtypes": {"LEACE_pair_full": fit_dtype_str},
        "leakage_audit": {
            "train_test_fact_overlap": len(set(data.train_ids) & set(data.test_ids)),
            "fit_eval_prompt_text_overlap": len(fit_prompts & test_prompts),
            "fit_eval_row_hash_overlap": int(row_hash_overlap),
        },
    }
