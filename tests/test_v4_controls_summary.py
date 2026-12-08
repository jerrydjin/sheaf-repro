"""Verify runtime/v4_controls/summary.json against raw per-seed JSONs (CPU-only)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "runtime" / "v4_controls"
SUMMARY_PATH = RUNTIME / "summary.json"
PHASES = ("confirmatory", "holdout")
SEEDS_CONTROLS = {"confirmatory": list(range(5)), "holdout": list(range(100, 105))}

pytestmark = pytest.mark.skipif(
    not SUMMARY_PATH.exists(),
    reason="runtime/v4_controls/summary.json is absent",
)


def _load_summary() -> dict[str, Any]:
    return json.loads(SUMMARY_PATH.read_text())


def _load_raw_phase(phase: str, allowed_models: list[str]) -> dict[str, list[dict[str, Any]]]:
    """Load raw per-seed JSONs from runtime/v4_controls/<phase>/, grouped by model."""
    out: dict[str, list[dict[str, Any]]] = {m: [] for m in allowed_models}
    phase_dir = RUNTIME / phase
    if not phase_dir.exists():
        return out
    allowed_seeds = set(SEEDS_CONTROLS[phase])
    for path in sorted(phase_dir.glob("*.json")):
        row = json.loads(path.read_text())
        model = row.get("model")
        if model in out and row.get("seed") in allowed_seeds:
            out[model].append(row)
    for rows in out.values():
        rows.sort(key=lambda r: int(r["seed"]))
    return out


def _all_raw_rows() -> list[tuple[str, Path, dict[str, Any]]]:
    rows: list[tuple[str, Path, dict[str, Any]]] = []
    for phase in PHASES:
        phase_dir = RUNTIME / phase
        if not phase_dir.exists():
            continue
        for path in sorted(phase_dir.glob("*.json")):
            rows.append((phase, path, json.loads(path.read_text())))
    return rows


def test_per_arm_means_and_key_contrasts_match_raw_files():
    summary = _load_summary()
    models = summary["models"]
    arms = summary["arms"]

    for phase in PHASES:
        raw_by_model = _load_raw_phase(phase, models)
        for model in models:
            rows = raw_by_model[model]
            blk = summary[phase]["models"][model]
            assert blk["n_seeds_run"] == len(rows)
            assert blk["seeds"] == [int(r["seed"]) for r in rows]
            if not rows:
                continue

            # Per-arm mean accuracy (%) independently recomputed from both `accuracies` and `correct`.
            for arm in arms:
                mean_from_acc = 100.0 * float(np.mean([float(r["accuracies"][arm]) for r in rows]))
                mean_from_cor = 100.0 * float(
                    np.mean([float(np.asarray(r["correct"][arm], dtype=np.float64).mean()) for r in rows])
                )
                summary_mean = float(blk["accuracy_pct"][arm]["mean"])
                assert abs(mean_from_acc - summary_mean) < 1e-6, (
                    f"{model} {phase} {arm}: acc mean {mean_from_acc} != {summary_mean}"
                )
                assert abs(mean_from_cor - summary_mean) < 1e-6, (
                    f"{model} {phase} {arm}: correct mean {mean_from_cor} != {summary_mean}"
                )

            # Observed means of (LEACE_pair_full - B0) and (M_authors - LEACE_pair_full) in pp.
            for cname, (a, b) in (
                ("LEACE_pair_full_minus_B0", ("LEACE_pair_full", "B0")),
                ("M_authors_minus_LEACE_pair_full", ("M_authors", "LEACE_pair_full")),
            ):
                diff_from_acc = float(
                    np.mean([100.0 * (float(r["accuracies"][a]) - float(r["accuracies"][b])) for r in rows])
                )
                diff_from_cor = float(
                    np.mean(
                        [
                            100.0
                            * float(
                                (
                                    np.asarray(r["correct"][a], dtype=np.int64)
                                    - np.asarray(r["correct"][b], dtype=np.int64)
                                ).mean()
                            )
                            for r in rows
                        ]
                    )
                )
                summary_est = float(blk["contrasts_pp"][cname]["estimate_pp"])
                assert abs(diff_from_acc - summary_est) < 1e-6, (
                    f"{model} {phase} {cname}: acc diff {diff_from_acc} != {summary_est}"
                )
                assert abs(diff_from_cor - summary_est) < 1e-6, (
                    f"{model} {phase} {cname}: correct diff {diff_from_cor} != {summary_est}"
                )


def test_correct_arrays_match_stored_accuracies():
    raw_rows = _all_raw_rows()
    assert raw_rows, "Expected at least one raw per-seed JSON when summary.json exists"
    for phase, path, row in raw_rows:
        accs = row["accuracies"]
        cor = row["correct"]
        assert set(accs.keys()) == set(cor.keys()), f"{path}: arm mismatch between accuracies and correct"
        for arm, acc in accs.items():
            arr = np.asarray(cor[arm], dtype=np.float64)
            assert arr.size > 0, f"{path} {arm}: empty correct array"
            assert arr.size == int(row["n_eval"]), f"{path} {arm}: len(correct) != n_eval"
            assert abs(float(arr.mean()) - float(acc)) < 1e-12, (
                f"{phase} {path.name} {arm}: mean(correct)={arr.mean()} != acc={acc}"
            )


def test_leakage_erasure_and_fit_dtypes():
    raw_rows = _all_raw_rows()
    assert raw_rows, "Expected at least one raw per-seed JSON when summary.json exists"
    for phase, path, row in raw_rows:
        # All fit_eval_* leakage_audit counters must be 0.
        audit = row["leakage_audit"]
        fit_eval_keys = [k for k in audit if k.startswith("fit_eval_")]
        assert fit_eval_keys, f"{path.name}: no fit_eval_* keys in leakage_audit"
        for k in fit_eval_keys:
            assert audit[k] == 0, f"{phase} {path.name}: leakage_audit[{k!r}] == {audit[k]}"

        # Per-seed erasure class_mean_gap_rel_after < 1e-3 for every LEACE-type arm.
        leace_arms = [a for a in row["accuracies"] if a.startswith("LEACE_")]
        assert leace_arms, f"{path.name}: no LEACE-type arms found"
        erasure = row["erasure"]
        for arm in leace_arms:
            assert arm in erasure, f"{phase} {path.name}: missing erasure entry for {arm}"
            gap_after = float(erasure[arm]["class_mean_gap_rel_after"])
            assert gap_after < 1e-3, (
                f"{phase} {path.name} {arm}: class_mean_gap_rel_after={gap_after} >= 1e-3"
            )

        # Primary eraser must be fit in float64.
        assert row["fit_dtypes"]["LEACE_pair_full"] == "float64", (
            f"{phase} {path.name}: fit_dtypes['LEACE_pair_full']={row['fit_dtypes'].get('LEACE_pair_full')!r}"
        )
