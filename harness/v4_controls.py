"""v4 explanatory controls (docs/PREREG_v4_controls.md).

Pure helper functions are importable with torch/numpy/sklearn/concept_erasure only (no network at
import). Heavy model/dataset/vendor imports stay inside ``run_controls_seed`` and ``run_templated``.
"""
from __future__ import annotations

import json
import sys
import types
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import torch
from concept_erasure import LeaceFitter

from harness.paths import EXPERIMENTS, VENDOR
from harness.real_leace import (
    canonical_concept_rows,
    class_mean_gap,
    erase,
    erasure_check,
    fit_leace,
    pair_concept_rows,
)

PREREG_V4_CONTROLS_FILE = "docs/PREREG_v4_controls.md"
MODELS_CONTROLS = ("gpt2", "meta-llama/Llama-2-7b-hf")
SEEDS_CONTROLS = {"confirmatory": list(range(5)), "holdout": list(range(100, 105))}

ARMS_CONTROLS = (
    "M_authors",
    "B0",
    "LEACE_pair_full",
    "LEACE_pair_orth",
    "LEACE_pair_noaffine",
    "B0_centered",
    "B0_rm_top1",
    "B0_rm_top2",
    "B0_rm_mean_dir",
    "B0_rm_random1",
    "LEACE_para_only",
    "LEACE_pair_authors_n200",
    "LEACE_canon_full",
)

NO_CONCEPT_ARMS = (
    "B0_centered",
    "B0_rm_top1",
    "B0_rm_top2",
    "B0_rm_mean_dir",
    "B0_rm_random1",
)

LEACE_ARMS = (
    "LEACE_pair_full",
    "LEACE_pair_orth",
    "LEACE_pair_noaffine",
    "LEACE_para_only",
    "LEACE_pair_authors_n200",
    "LEACE_canon_full",
)


def fit_leace_variant(
    X: np.ndarray,
    Z: np.ndarray,
    method: str = "leace",
    affine: bool = True,
) -> tuple[Any, torch.dtype]:
    """Fit ``concept_erasure.LeaceFitter`` in float64 with explicit ``method`` and ``affine``."""
    X64 = torch.from_numpy(np.asarray(X, dtype=np.float64))
    z64 = torch.from_numpy(np.asarray(Z, dtype=np.float64))
    eraser = LeaceFitter.fit(X64, z64, method=method, affine=affine).eraser
    return eraser, torch.float64


def project_out(X: np.ndarray, V: np.ndarray) -> np.ndarray:
    """Project rows of ``X`` onto the orthogonal complement of the orthonormalised columns of ``V``."""
    arr = np.asarray(X)
    out_dtype = np.float32 if arr.dtype == np.float32 else np.float64
    X64 = arr.astype(np.float64, copy=False)
    V64 = np.asarray(V, dtype=np.float64)
    if V64.ndim == 1:
        V64 = V64[:, None]
    if V64.size == 0 or V64.shape[1] == 0:
        return X64.astype(out_dtype, copy=True)
    U, s, _ = np.linalg.svd(V64, full_matrices=False)
    if s.size == 0 or s[0] <= 0.0:
        return X64.astype(out_dtype, copy=True)
    keep = s > 1e-12 * s[0]
    Q = U[:, keep]
    proj = X64 - (X64 @ Q) @ Q.T
    return proj.astype(out_dtype)


def top_pcs_centered(H: np.ndarray, k: int) -> np.ndarray:
    """Top-``k`` orthonormal principal directions (``d x k``) from the SVD of mean-centred ``H``."""
    H64 = np.asarray(H, dtype=np.float64)
    Hc = H64 - H64.mean(axis=0, keepdims=True)
    _, _, Vt = np.linalg.svd(Hc, full_matrices=False)
    return Vt[:k].T.copy()


def para_only_rows(
    facts: Sequence[dict[str, Any]],
    train_ids: Sequence[int],
    prompt_to: dict[str, np.ndarray],
) -> tuple[np.ndarray, np.ndarray]:
    """Non-overlapping paraphrase-only rows: z=1 for expressions[1,2], z=0 for expressions[0].

    Each row is used at most once; prompts missing from ``prompt_to`` are skipped.
    """
    rows: list[np.ndarray] = []
    labels: list[float] = []
    for fid in train_ids:
        exprs = facts[fid]["expressions"]
        for j in (0, 1, 2):
            if j < len(exprs):
                prompt = exprs[j]
                if prompt in prompt_to:
                    rows.append(prompt_to[prompt])
                    labels.append(0.0 if j == 0 else 1.0)
    return np.stack(rows).astype(np.float32), np.asarray(labels, dtype=np.float32)


def _unit_vec(v: np.ndarray) -> np.ndarray:
    u = np.asarray(v, dtype=np.float64).reshape(-1)
    n = float(np.linalg.norm(u))
    return u / n if n > 0.0 else u


def edit_direction_diag(
    Q: np.ndarray,
    Q_erased: np.ndarray,
    mean_dir: np.ndarray,
    pc1: np.ndarray,
) -> dict[str, float]:
    """Dominant edit direction diagnostics from ``Q - Q_erased``."""
    Q64 = np.asarray(Q, dtype=np.float64)
    Qe64 = np.asarray(Q_erased, dtype=np.float64)
    diff = Q64 - Qe64
    rel = np.linalg.norm(diff, axis=1) / (np.linalg.norm(Q64, axis=1) + 1e-12)
    _, s, Vt = np.linalg.svd(diff, full_matrices=False)
    sv1 = float(s[0]) if s.size > 0 else 0.0
    sv2 = float(s[1]) if s.size > 1 else 0.0
    sv2_over_sv1 = float(sv2 / sv1) if sv1 > 0.0 else 0.0
    if sv1 > 0.0:
        v1 = Vt[0]
        abs_cos_mean = float(abs(np.dot(v1, _unit_vec(mean_dir))))
        abs_cos_pc1 = float(abs(np.dot(v1, _unit_vec(pc1))))
    else:
        abs_cos_mean = 0.0
        abs_cos_pc1 = 0.0
    return {
        "rel_change_mean": float(rel.mean()),
        "sv1": sv1,
        "sv2": sv2,
        "sv2_over_sv1": sv2_over_sv1,
        "abs_cos_mean_dir": abs_cos_mean,
        "abs_cos_pc1": abs_cos_pc1,
    }


def heldout_rows(
    data: Any,
    facts: Sequence[dict[str, Any]],
    qry: np.ndarray,
    cent: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Collect held-out test rows ``(X, expr_index, fact_group)`` from centroids and queries."""
    rows: list[np.ndarray] = []
    expr_idx: list[int] = []
    groups: list[int] = []
    for prompts, fids, mat in (
        (data.centroid_prompts, data.split["centroid_fact_id"], cent),
        (data.query_prompts, data.split["query_fact_id"], qry),
    ):
        for idx, (prompt, fid) in enumerate(zip(prompts, fids)):
            fid_int = int(fid)
            exprs = facts[fid_int]["expressions"]
            try:
                e_idx = exprs.index(prompt)
            except ValueError:
                continue
            rows.append(mat[idx])
            expr_idx.append(e_idx)
            groups.append(fid_int)
    if not rows:
        d = qry.shape[1] if qry.ndim == 2 else 0
        return (
            np.empty((0, d), dtype=np.float32),
            np.empty(0, dtype=np.int64),
            np.empty(0, dtype=np.int64),
        )
    return (
        np.stack(rows).astype(np.float32),
        np.asarray(expr_idx, dtype=np.int64),
        np.asarray(groups, dtype=np.int64),
    )


def _group_cv_auc(X: np.ndarray, y: np.ndarray, group: np.ndarray, n_splits: int = 5) -> float | None:
    """Pooled 5-fold GroupKFold ROC-AUC of a standardised L2 logistic probe; None on degenerate folds."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import GroupKFold
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    y_arr = np.asarray(y, dtype=int)
    g_arr = np.asarray(group)
    if len(y_arr) == 0 or len(np.unique(y_arr)) < 2 or len(np.unique(g_arr)) < n_splits:
        return None
    X64 = np.asarray(X, dtype=np.float64)
    oof = np.empty(len(y_arr), dtype=np.float64)
    gkf = GroupKFold(n_splits=n_splits)
    for tr, te in gkf.split(X64, y_arr, g_arr):
        if len(np.unique(y_arr[tr])) < 2 or len(np.unique(y_arr[te])) < 2:
            return None
        clf = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000))
        clf.fit(X64[tr], y_arr[tr])
        oof[te] = clf.predict_proba(X64[te])[:, 1]
    return float(roc_auc_score(y_arr, oof))


def heldout_erasure(
    X_h: np.ndarray,
    labels: np.ndarray,
    group: np.ndarray,
    eraser: Any,
    dtype: torch.dtype,
) -> dict[str, Any]:
    """Out-of-sample erasure check on held-out test rows."""
    y = np.asarray(labels, dtype=np.float32)
    n_rows = int(len(X_h))
    n_pos = int(np.sum(y > 0.5))
    if n_rows == 0:
        return {
            "class_mean_gap_before": None,
            "class_mean_gap_after": None,
            "cv_auc_before": None,
            "cv_auc_after": None,
            "n_rows": 0,
            "n_pos": 0,
        }
    X_e = erase(eraser, X_h, dtype)
    return {
        "class_mean_gap_before": class_mean_gap(X_h, y),
        "class_mean_gap_after": class_mean_gap(X_e, y),
        "cv_auc_before": _group_cv_auc(X_h, y, group),
        "cv_auc_after": _group_cv_auc(X_e, y, group),
        "n_rows": n_rows,
        "n_pos": n_pos,
    }


def _ensure_vendor_paths() -> None:
    if str(VENDOR) not in sys.path:
        sys.path.insert(0, str(VENDOR))
    if str(EXPERIMENTS) not in sys.path:
        sys.path.insert(0, str(EXPERIMENTS))


def _fit_authors_pair_n200(
    H_a: np.ndarray,
    facts: Sequence[dict[str, Any]],
    train_ids: Sequence[int],
    prompt_to: dict[str, np.ndarray],
) -> tuple[Any, torch.dtype, np.ndarray, np.ndarray]:
    """Authors' unchanged fit_pair_eraser + random_first_paraphrases on first 200 rows of H_a."""
    _ensure_vendor_paths()
    from utils.leace import fit_pair_eraser, random_first_paraphrases  # noqa: E402

    n_pos = min(200, int(H_a.shape[0]))
    pos_np = H_a[:n_pos].astype(np.float32)
    positives = torch.from_numpy(pos_np)
    E0 = np.stack([prompt_to[facts[i]["expressions"][0]] for i in train_ids]).astype(np.float32)
    negatives = random_first_paraphrases(E0, len(train_ids), 1, n_pos)
    try:
        eraser = fit_pair_eraser(positives, negatives)
        dt = torch.float32
    except RuntimeError as exc:
        if "eigh" not in str(exc) and "illegal value" not in str(exc):
            raise
        eraser = fit_pair_eraser(positives.double(), negatives.double())
        dt = torch.float64
    X_fit = np.concatenate([pos_np, negatives.detach().cpu().numpy().astype(np.float32)], axis=0)
    z_fit = np.concatenate([np.ones(n_pos), np.zeros(n_pos)]).astype(np.float32)
    return eraser, dt, X_fit, z_fit


def run_controls_seed(
    lm: Any,
    tok: Any,
    *,
    model: str,
    seed: int,
    dtype_label: str = "fp16",
) -> dict[str, Any]:
    """Run all v4 control arms on one preloaded model and seed, paired item by item."""
    _ensure_vendor_paths()
    from utils.retrieval import HeldOutConfig, HeldOutRetrieval

    from harness.encode_model import model_depth, pack_prompt_embeddings
    from harness.v2_run import FROZEN, K, _h0, _lists, _score
    from harness.v2_stats import chance_rate, eval_mask
    from harness.v3_run import _rowhash, encode_lists
    from harness.v4_config import REVISIONS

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
    erasure_diag: dict[str, Any] = {}
    edit_diag: dict[str, Any] = {}
    fit_dtypes: dict[str, str] = {}

    # Reference arms: M_authors and B0.
    basis_authors = _h0(H_a, H_b, 128)
    accs["M_authors"], cor["M_authors"], _ = _score(qry, cent, q_ids, c_ids, hard, basis_authors)
    accs["B0"], cor["B0"], _ = _score(qry, cent, q_ids, c_ids, hard, None)

    # Primary pair-concept fit rows and geometric reference directions.
    Xp, zp = pair_concept_rows(facts, data.train_ids, H_a, prompt_to, seed)
    mu_p = Xp.astype(np.float64).mean(axis=0)
    mean_dir = _unit_vec(mu_p)
    pcs2 = top_pcs_centered(H_a, 2)
    pc1 = pcs2[:, 0]
    rand_dir = _unit_vec(np.random.default_rng(seed + 9000).standard_normal(d))

    # LEACE_pair_full (exact v4 primary arm).
    er_pair, dt_pair = fit_leace(Xp, zp)
    q_pair, c_pair = erase(er_pair, qry, dt_pair), erase(er_pair, cent, dt_pair)
    accs["LEACE_pair_full"], cor["LEACE_pair_full"], _ = _score(q_pair, c_pair, q_ids, c_ids, hard, None)
    erasure_diag["LEACE_pair_full"] = erasure_check(Xp, zp, er_pair, dt_pair, probe=False)
    edit_diag["LEACE_pair_full"] = edit_direction_diag(qry, q_pair, mean_dir, pc1)
    fit_dtypes["LEACE_pair_full"] = str(dt_pair).replace("torch.", "")

    # C1: LEACE_pair_orth.
    er_orth, dt_orth = fit_leace_variant(Xp, zp, method="orth", affine=True)
    q_orth, c_orth = erase(er_orth, qry, dt_orth), erase(er_orth, cent, dt_orth)
    accs["LEACE_pair_orth"], cor["LEACE_pair_orth"], _ = _score(q_orth, c_orth, q_ids, c_ids, hard, None)
    erasure_diag["LEACE_pair_orth"] = erasure_check(Xp, zp, er_orth, dt_orth, probe=False)
    edit_diag["LEACE_pair_orth"] = edit_direction_diag(qry, q_orth, mean_dir, pc1)
    fit_dtypes["LEACE_pair_orth"] = str(dt_orth).replace("torch.", "")

    # C2: LEACE_pair_noaffine.
    er_noaff, dt_noaff = fit_leace_variant(Xp, zp, method="leace", affine=False)
    q_noaff, c_noaff = erase(er_noaff, qry, dt_noaff), erase(er_noaff, cent, dt_noaff)
    accs["LEACE_pair_noaffine"], cor["LEACE_pair_noaffine"], _ = _score(q_noaff, c_noaff, q_ids, c_ids, hard, None)
    erasure_diag["LEACE_pair_noaffine"] = erasure_check(Xp, zp, er_noaff, dt_noaff, probe=False)
    edit_diag["LEACE_pair_noaffine"] = edit_direction_diag(qry, q_noaff, mean_dir, pc1)
    fit_dtypes["LEACE_pair_noaffine"] = str(dt_noaff).replace("torch.", "")

    # C3: B0_centered.
    q_cent = (qry.astype(np.float64) - mu_p).astype(np.float32)
    c_cent = (cent.astype(np.float64) - mu_p).astype(np.float32)
    accs["B0_centered"], cor["B0_centered"], _ = _score(q_cent, c_cent, q_ids, c_ids, hard, None)
    edit_diag["B0_centered"] = edit_direction_diag(qry, q_cent, mean_dir, pc1)

    # C4 & C5: no-concept direction-removal arms (applied to uncentred queries and centroids).
    for arm, dirs in (
        ("B0_rm_top1", pc1),
        ("B0_rm_top2", pcs2),
        ("B0_rm_mean_dir", mean_dir),
        ("B0_rm_random1", rand_dir),
    ):
        qa = project_out(qry, dirs)
        ca = project_out(cent, dirs)
        accs[arm], cor[arm], _ = _score(qa, ca, q_ids, c_ids, hard, None)
        edit_diag[arm] = edit_direction_diag(qry, qa, mean_dir, pc1)

    # C6: LEACE_para_only.
    X_para, z_para = para_only_rows(facts, data.train_ids, prompt_to)
    er_para, dt_para = fit_leace(X_para, z_para)
    q_para, c_para = erase(er_para, qry, dt_para), erase(er_para, cent, dt_para)
    accs["LEACE_para_only"], cor["LEACE_para_only"], _ = _score(q_para, c_para, q_ids, c_ids, hard, None)
    erasure_diag["LEACE_para_only"] = erasure_check(X_para, z_para, er_para, dt_para, probe=False)
    edit_diag["LEACE_para_only"] = edit_direction_diag(qry, q_para, mean_dir, pc1)
    fit_dtypes["LEACE_para_only"] = str(dt_para).replace("torch.", "")

    # C7: LEACE_pair_authors_n200.
    er_n200, dt_n200, X_n200, z_n200 = _fit_authors_pair_n200(H_a, facts, data.train_ids, prompt_to)
    q_n200, c_n200 = erase(er_n200, qry, dt_n200), erase(er_n200, cent, dt_n200)
    accs["LEACE_pair_authors_n200"], cor["LEACE_pair_authors_n200"], _ = _score(
        q_n200, c_n200, q_ids, c_ids, hard, None
    )
    erasure_diag["LEACE_pair_authors_n200"] = erasure_check(X_n200, z_n200, er_n200, dt_n200, probe=False)
    edit_diag["LEACE_pair_authors_n200"] = edit_direction_diag(qry, q_n200, mean_dir, pc1)
    fit_dtypes["LEACE_pair_authors_n200"] = str(dt_n200).replace("torch.", "")

    # C8: LEACE_canon_full.
    X_canon, z_canon = canonical_concept_rows(facts, data.train_ids, prompt_to)
    er_canon, dt_canon = fit_leace(X_canon, z_canon)
    q_canon, c_canon = erase(er_canon, qry, dt_canon), erase(er_canon, cent, dt_canon)
    accs["LEACE_canon_full"], cor["LEACE_canon_full"], _ = _score(q_canon, c_canon, q_ids, c_ids, hard, None)
    erasure_diag["LEACE_canon_full"] = erasure_check(X_canon, z_canon, er_canon, dt_canon, probe=False)
    edit_diag["LEACE_canon_full"] = edit_direction_diag(qry, q_canon, mean_dir, pc1)
    fit_dtypes["LEACE_canon_full"] = str(dt_canon).replace("torch.", "")

    # Held-out erasure diagnostics (out-of-sample on held-out test-fact prompts).
    X_h, expr_idx, fact_group = heldout_rows(data, facts, qry, cent)
    mask_para = np.isin(expr_idx, [0, 1, 2])
    X_h_para = X_h[mask_para]
    y_h_para = np.isin(expr_idx[mask_para], [1, 2]).astype(np.float32)
    g_h_para = fact_group[mask_para]
    y_h_canon = (expr_idx == 0).astype(np.float32)

    ho_erasure = {
        "LEACE_pair_full": heldout_erasure(X_h_para, y_h_para, g_h_para, er_pair, dt_pair),
        "LEACE_para_only": heldout_erasure(X_h_para, y_h_para, g_h_para, er_para, dt_para),
        "LEACE_canon_full": heldout_erasure(X_h, y_h_canon, fact_group, er_canon, dt_canon),
    }

    # Leakage audit: fact overlap, prompt-text overlap, and float32 row-hash overlap across all fit matrices.
    test_prompts = set(data.centroid_prompts) | set(data.query_prompts)
    fit_prompts = {e for i in data.train_ids for e in facts[i]["expressions"]}
    fit_hashes: set[str] = set()
    for mat in (H_a, H_b, Xp, X_para, X_n200, X_canon):
        fit_hashes |= _rowhash(np.asarray(mat, dtype=np.float32))
    eval_hashes = _rowhash(np.asarray(qry, dtype=np.float32)) | _rowhash(np.asarray(cent, dtype=np.float32))

    agree_with_b0 = {
        arm: float((cor[arm][ev] == cor["B0"][ev]).mean())
        for arm in ARMS_CONTROLS
    }

    return {
        "protocol": "v4_controls",
        "prereg_file": PREREG_V4_CONTROLS_FILE,
        "model": model,
        "revision": REVISIONS.get(model),
        "weights_dtype": dtype_label,
        "seed": int(seed),
        "layer": int(layer),
        "n_layers": int(model_depth(lm)),
        "hidden_dim": int(d),
        "n_pair_rows": int(H_a.shape[0]),
        "n_eval": int(ev.sum()),
        "n_test_facts": len(data.test_ids),
        "chance": chance_rate(hard),
        "accuracies": {arm: float(accs[arm]) for arm in ARMS_CONTROLS},
        "correct": {arm: cor[arm][ev].astype(int).tolist() for arm in ARMS_CONTROLS},
        "agree_with_B0": agree_with_b0,
        "erasure": erasure_diag,
        "edit_diag": edit_diag,
        "heldout_erasure": ho_erasure,
        "fit_dtypes": fit_dtypes,
        "leakage_audit": {
            "train_test_fact_overlap": len(set(data.train_ids) & set(data.test_ids)),
            "fit_eval_prompt_text_overlap": len(fit_prompts & test_prompts),
            "fit_eval_row_hash_overlap": len(fit_hashes & eval_hashes),
        },
    }


def _import_vendor_retrieval():
    """Import ``vendor/gluing-lc/experiments/retrieval.py`` robustly.

    If an optional baseline library unused by ``LeaceTemplated`` is missing in a minimal environment,
    insert a harmless stub module for that exact name only.
    """
    _ensure_vendor_paths()
    optional_unused = {"sentence_transformers", "simcse"}
    for _ in range(len(optional_unused) + 1):
        try:
            import retrieval  # type: ignore[import-not-found]

            return retrieval
        except ModuleNotFoundError as exc:
            missing = exc.name
            if missing in optional_unused and missing not in sys.modules:
                # Optional baseline dependency unused by LeaceTemplated.
                sys.modules[missing] = types.ModuleType(missing)
                continue
            raise
    import retrieval  # type: ignore[import-not-found]

    return retrieval


def run_templated(model: str, output_dir: str | Path) -> dict[str, Any]:
    """Run the authors' unchanged ``LeaceTemplated`` experiment and return the written JSON."""
    retrieval = _import_vendor_retrieval()
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    before = set(out_dir.glob("*.json"))
    retrieval.LeaceTemplated(model=model, output_dir=str(out_dir)).run()
    after = set(out_dir.glob("*.json"))
    candidates = list(after - before) or list(after)
    if not candidates:
        raise FileNotFoundError(f"LeaceTemplated did not write a JSON file in {out_dir}")
    newest = max(candidates, key=lambda p: p.stat().st_mtime)
    return json.loads(newest.read_text())
