"""A LEACE baseline that actually erases, for the v4 pre-registration (docs/PREREG_v4_real_leace.md).

The paper's Table 2 eraser (``vendor/gluing-lc/experiments/utils/leace.py::fit_leace_eraser``) labels the
train pair-A rows z = 1 and a row permutation of the same rows z = 0. Both classes hold the same rows, so
the concept is empty and ``concept-erasure`` returns the identity (docs/LEACE.md).

The paper's other LEACE table (``retrieval.py::LeaceTemplated`` via ``fit_pair_eraser``) shows the
intended construction: z = 1 for paraphrase-pair members, z = 0 for the *first paraphrase of a random
fact*. ``fit_pair_concept_eraser`` applies exactly that construction to the held-out CounterFact train
facts: positives are the train pair-A rows (``make_train_pairs``), negatives are expression 0 (the bare
CounterFact prompt plus answer) of a seeded random draw of train facts, with replacement, as
``random_first_paraphrases`` does. The two classes then differ in distribution, so the eraser is a real,
non-identity LEACE projection fitted with the reference ``concept_erasure.LeaceFitter``.

Two descriptive sensitivity concepts are also fitted on every train-fact expression:
``canonical`` (expression 0 vs every other expression, binary) and ``relation`` (one-hot CounterFact
relation id, as ``harness/leace_v2.py``).

``erasure_check`` verifies the LEACE guarantees on the fit rows (amendment A1 of
``docs/PREREG_v4_real_leace.md``): after erasure the class-conditional means coincide
(relative class-mean gap ~0, equivalently ``Cov(X, z) = 0``), and a standardised L2
logistic probe trained on the erased fit rows has training log-loss >= constant
log-loss - 1e-3 (a diagnostic implied by the first condition).
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import torch
from concept_erasure import LeaceFitter


def fit_leace(X: np.ndarray, Z: np.ndarray, float64: bool = True):
    """Fit ``LeaceFitter`` on ``X`` (n, d) and concept ``Z`` (n,) binary or (n, k) one-hot.

    v4 fits in float64 (amendment A2 of docs/PREREG_v4_real_leace.md): in float32 the pseudo-inverse
    whitening drops low-variance directions on GPT-2 activations and the concept is not fully erased
    (fit-row probe log-loss 0.659 vs constant 0.693 on the smoke seed). ``float64=False`` gives the
    original float32-first behaviour: float32, then float64 only if torch's CPU ``eigh`` fails.
    Returns ``(eraser, dtype)``.
    """
    z = torch.from_numpy(np.asarray(Z, dtype=np.float32))
    if float64:
        return LeaceFitter.fit(torch.from_numpy(X.astype(np.float64)), z.double()).eraser, torch.float64
    try:
        return LeaceFitter.fit(torch.from_numpy(X.astype(np.float32)), z).eraser, torch.float32
    except RuntimeError as exc:
        if "eigh" not in str(exc) and "illegal value" not in str(exc):
            raise
        return LeaceFitter.fit(torch.from_numpy(X.astype(np.float64)), z.double()).eraser, torch.float64


def erase(eraser, X: np.ndarray, dtype) -> np.ndarray:
    t = torch.from_numpy(X.astype(np.float64 if dtype == torch.float64 else np.float32))
    return eraser(t).detach().cpu().numpy().astype(np.float32)


def one_hot(labels: Sequence) -> tuple[np.ndarray, list]:
    classes = sorted(set(labels))
    Z = np.zeros((len(labels), len(classes)), dtype=np.float32)
    Z[np.arange(len(labels)), [classes.index(x) for x in labels]] = 1.0
    return Z, classes


def pair_concept_rows(
    facts: list, train_ids: Sequence[int], H_a: np.ndarray, prompt_to: dict[str, np.ndarray], seed: int
) -> tuple[np.ndarray, np.ndarray]:
    """Fit rows and binary labels for the primary concept (paper's ``fit_pair_eraser`` construction).

    z = 1: the ``n`` train pair-A rows. z = 0: expression 0 of ``n`` train facts drawn uniformly with
    replacement by ``np.random.default_rng(seed)``.
    """
    n = H_a.shape[0]
    rng = np.random.default_rng(seed)
    ids = list(train_ids)
    draws = rng.integers(0, len(ids), size=n)
    neg = np.stack([prompt_to[facts[ids[int(j)]]["expressions"][0]] for j in draws]).astype(np.float32)
    X = np.concatenate([H_a.astype(np.float32), neg], axis=0)
    z = np.concatenate([np.ones(n), np.zeros(n)]).astype(np.float32)
    return X, z


def canonical_concept_rows(facts, train_ids, prompt_to) -> tuple[np.ndarray, np.ndarray]:
    """Every train-fact expression; z = 1 for expression 0, z = 0 otherwise."""
    rows, z = [], []
    for i in train_ids:
        for j, e in enumerate(facts[i]["expressions"]):
            if e in prompt_to:
                rows.append(prompt_to[e])
                z.append(1.0 if j == 0 else 0.0)
    return np.stack(rows).astype(np.float32), np.asarray(z, dtype=np.float32)


def relation_concept_rows(facts, train_ids, prompt_to) -> tuple[np.ndarray, np.ndarray, int]:
    """Every train-fact expression; one-hot relation id."""
    rows, rel = [], []
    for i in train_ids:
        for e in facts[i]["expressions"]:
            if e in prompt_to:
                rows.append(prompt_to[e])
                rel.append(facts[i]["relation_id"])
    Z, classes = one_hot(rel)
    return np.stack(rows).astype(np.float32), Z, len(classes)


def _as_onehot(Z: np.ndarray) -> np.ndarray:
    Z = np.asarray(Z, dtype=np.float64)
    if Z.ndim == 1:
        return np.stack([1.0 - Z, Z], axis=1)
    return Z


def class_mean_gap(X: np.ndarray, Z: np.ndarray) -> float:
    """max_c ||mean(X | c) - mean(X)|| / mean ||x||; zero iff Cov(X, onehot(Z)) = 0."""
    Zo = _as_onehot(Z)
    X = X.astype(np.float64)
    mu = X.mean(0)
    scale = float(np.linalg.norm(X, axis=1).mean()) + 1e-12
    gaps = [np.linalg.norm(X[Zo[:, c] > 0.5].mean(0) - mu) for c in range(Zo.shape[1]) if (Zo[:, c] > 0.5).any()]
    return float(max(gaps) / scale)


def cross_cov_max(X: np.ndarray, Z: np.ndarray) -> float:
    """max |Cov(X, Z)| entry, Z one-hot (binary z expanded)."""
    Zo = _as_onehot(Z)
    Xc = X.astype(np.float64) - X.mean(0)
    Zc = Zo - Zo.mean(0)
    return float(np.abs(Xc.T @ Zc / max(len(X) - 1, 1)).max())


def probe_accuracy(X: np.ndarray, z: np.ndarray, seed: int = 0, folds: int = 5) -> float:
    """Stratified k-fold CV accuracy of a standardised L2 logistic probe (binary z)."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold, cross_val_score
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    clf = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=1000))
    cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
    return float(cross_val_score(clf, X.astype(np.float64), z.astype(int), cv=cv).mean())


def probe_train_logloss(X: np.ndarray, z: np.ndarray) -> tuple[float, float, float]:
    """Fit a standardised L2 logistic probe on all rows; return (train log-loss, constant log-loss, train acc).

    LEACE's guarantee is linear guardedness on the fit distribution (Belrose et al. 2023, Thm 3.1): when
    Cov(X, z) = 0, no linear predictor beats the best constant under any convex loss. On the fit rows the
    probe's training log-loss is therefore at least the constant predictor's (up to optimiser tolerance).
    """
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import log_loss
    from sklearn.preprocessing import StandardScaler

    Xs = StandardScaler().fit_transform(X.astype(np.float64))
    y = z.astype(int)
    clf = LogisticRegression(C=1.0, max_iter=2000).fit(Xs, y)
    p = clf.predict_proba(Xs)[:, 1]
    const = float(log_loss(y, np.full(len(y), y.mean()), labels=[0, 1]))
    return float(log_loss(y, p, labels=[0, 1])), const, float(((p > 0.5) == y).mean())


def erasure_check(X: np.ndarray, Z: np.ndarray, eraser, dtype, probe: bool = False, seed: int = 0) -> dict:
    Xe = erase(eraser, X, dtype)
    rel = np.linalg.norm(X - Xe, axis=1) / (np.linalg.norm(X, axis=1) + 1e-12)
    out = {
        "n_rows": int(len(X)),
        "class_mean_gap_rel_before": class_mean_gap(X, Z),
        "class_mean_gap_rel_after": class_mean_gap(Xe, Z),
        "cross_cov_max_before": cross_cov_max(X, Z),
        "cross_cov_max_after": cross_cov_max(Xe, Z),
        "mean_rel_change_fit_rows": float(rel.mean()),
    }
    if probe:
        z = np.asarray(Z)
        lb, const, ab = probe_train_logloss(X, z)
        la, _, aa = probe_train_logloss(Xe, z)
        out.update(
            probe_train_logloss_before=lb, probe_train_logloss_after=la, probe_const_logloss=const,
            probe_train_acc_before=ab, probe_train_acc_after=aa,
            probe_chance=float(max(z.mean(), 1 - z.mean())),
            # Diagnostic only: in-sample-fitted erasure makes held-out CV folds anti-correlated when d is
            # comparable to n (accuracy far below 0.5), so this number is not a guardedness test.
            probe_cv_acc_before=probe_accuracy(X, z, seed), probe_cv_acc_after=probe_accuracy(Xe, z, seed),
        )
    return out
