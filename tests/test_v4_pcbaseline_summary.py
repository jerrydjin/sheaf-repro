"""Verify runtime/v4_pcbaseline/summary.json against raw per-seed JSONs (CPU-only)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from harness.v4_config import MAX_CLASS_MEAN_GAP_AFTER, MODELS_V4, SEEDS
from scripts.aggregate_v4_pcbaseline import (
    PRIMARY_CONTRAST,
    apply_pc_rule,
    label_model_both_splits,
)

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "runtime" / "v4_pcbaseline"
SUMMARY_PATH = RUNTIME / "summary.json"
PHASES = ("confirmatory", "holdout")

pytestmark = pytest.mark.skipif(
    not SUMMARY_PATH.exists(),
    reason="runtime/v4_pcbaseline/summary.json is absent",
)


def _load_summary() -> dict[str, Any]:
    return json.loads(SUMMARY_PATH.read_text())


def _is_valid(row: dict[str, Any]) -> bool:
    e = row.get("erasure", {}).get("LEACE_pair_full")
    if not e:
        return False
    gap = e.get("class_mean_gap_rel_after")
    return gap is not None and np.isfinite(gap) and float(gap) < MAX_CLASS_MEAN_GAP_AFTER


def _load_raw_phase(phase: str, allowed_models: list[str]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {m: [] for m in allowed_models}
    phase_dir = RUNTIME / phase
    if not phase_dir.exists():
        return out
    allowed_seeds = set(SEEDS[phase])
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


def test_per_model_arm_means_primary_contrast_and_8model_mean_match_raw():
    summary = _load_summary()
    models = summary["models"]
    arms = summary["arms"]
    assert list(models) == list(MODELS_V4)

    for phase in PHASES:
        raw_by_model = _load_raw_phase(phase, models)
        valid_model_primary_means: list[float] = []

        for model in models:
            rows = raw_by_model[model]
            ok = [r for r in rows if _is_valid(r)]
            blk = summary[phase]["models"][model]
            assert blk["n_seeds_run"] == len(rows)
            assert blk["n_seeds_valid"] == len(ok)
            if not ok:
                continue

            for arm in arms:
                mean_from_acc = 100.0 * float(np.mean([float(r["accuracies"][arm]) for r in ok]))
                mean_from_cor = 100.0 * float(
                    np.mean([float(np.asarray(r["correct"][arm], dtype=np.float64).mean()) for r in ok])
                )
                stored_mean = float(blk["accuracy_pct"][arm]["mean"])
                assert abs(mean_from_acc - stored_mean) < 1e-6, (
                    f"{model} {phase} {arm}: acc mean {mean_from_acc} != {stored_mean}"
                )
                assert abs(mean_from_cor - stored_mean) < 1e-6, (
                    f"{model} {phase} {arm}: correct mean {mean_from_cor} != {stored_mean}"
                )

            # Recompute observed primary contrast (M_authors - B0_rm_top1) from both accuracies and correct arrays.
            diff_from_acc = float(
                np.mean([100.0 * (float(r["accuracies"]["M_authors"]) - float(r["accuracies"]["B0_rm_top1"])) for r in ok])
            )
            diff_from_cor = float(
                np.mean(
                    [
                        100.0
                        * float(
                            (
                                np.asarray(r["correct"]["M_authors"], dtype=np.int64)
                                - np.asarray(r["correct"]["B0_rm_top1"], dtype=np.int64)
                            ).mean()
                        )
                        for r in ok
                    ]
                )
            )
            stored_prim = float(blk["contrasts_pp"][PRIMARY_CONTRAST]["estimate"])
            assert abs(diff_from_acc - stored_prim) < 1e-6, (
                f"{model} {phase} primary: acc diff {diff_from_acc} != {stored_prim}"
            )
            assert abs(diff_from_cor - stored_prim) < 1e-6, (
                f"{model} {phase} primary: correct diff {diff_from_cor} != {stored_prim}"
            )

            if not blk["missing"]:
                valid_model_primary_means.append(diff_from_acc)

        if valid_model_primary_means:
            expected_8m = float(np.mean(valid_model_primary_means))
            stored_8m = float(summary[phase]["mean_primary_pp"]["estimate"])
            assert abs(expected_8m - stored_8m) < 1e-6, (
                f"{phase} 8-model mean primary: {expected_8m} != {stored_8m}"
            )


def test_correct_arrays_match_stored_accuracies():
    raw_rows = _all_raw_rows()
    assert raw_rows, "Expected at least one raw per-seed JSON when summary.json exists"
    for phase, path, row in raw_rows:
        accs = row["accuracies"]
        cor = row["correct"]
        assert set(accs.keys()) == set(cor.keys()), f"{path.name}: arm mismatch"
        for arm, acc in accs.items():
            arr = np.asarray(cor[arm], dtype=np.float64)
            assert arr.size > 0, f"{path.name} {arm}: empty correct array"
            assert arr.size == int(row["n_eval"]), f"{path.name} {arm}: len(correct) != n_eval"
            assert abs(float(arr.mean()) - float(acc)) < 1e-12, (
                f"{phase} {path.name} {arm}: mean(correct)={arr.mean()} != acc={acc}"
            )


def test_leakage_counters_zero():
    summary = _load_summary()
    for k, val in summary["leakage_audit_totals"].items():
        assert val == 0, f"summary leakage_audit_totals[{k!r}] == {val}"
    for phase, path, row in _all_raw_rows():
        audit = row["leakage_audit"]
        for k, val in audit.items():
            assert val == 0, f"{phase} {path.name}: leakage_audit[{k!r}] == {val}"


def test_stored_verdict_and_labels_match_rule():
    summary = _load_summary()
    expected_verdict = apply_pc_rule(
        summary["confirmatory"].get("mean_primary_pp"),
        summary["holdout"].get("mean_primary_pp"),
        bool(summary["complete"]),
    )
    assert summary["verdict"] == expected_verdict

    for contrast, entry in summary["per_model_labels"].items():
        for m in summary["models"]:
            cb = summary["confirmatory"]["models"][m]
            hb = summary["holdout"]["models"][m]
            c_missing = bool(cb.get("missing", True))
            h_missing = bool(hb.get("missing", True))
            c_stat = None if c_missing else cb.get("contrasts_pp", {}).get(contrast)
            h_stat = None if h_missing else hb.get("contrasts_pp", {}).get(contrast)
            assert entry["models"][m] == label_model_both_splits(
                c_stat, h_stat, conf_missing=c_missing, hold_missing=h_missing
            )
