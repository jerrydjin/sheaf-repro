"""The v3 aggregator applies the pre-registered per-model rule (docs/PREREG_v3_table2.md)."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("aggregate_v3", ROOT / "scripts" / "aggregate_v3.py")
agg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agg)

from harness.v2_stats import item_bootstrap_diffs, mcnemar_exact  # noqa: E402
from harness.v3_config import ARMS, BOOT_OFFSETS, CONFIRMATORY, HOLDOUT, MODELS, MODELS_V3B  # noqa: E402


def _row(model: str, seed: int, p: dict, n: int = 400) -> dict:
    rng = np.random.default_rng(seed)
    cor = {a: rng.random(n) < p[a] for a in ARMS}
    ev = np.ones(n, dtype=bool)
    contrasts = {}
    for name, off in BOOT_OFFSETS.items():
        a, b = name.split("_minus_")
        contrasts[name] = {
            "point": float(cor[a].mean() - cor[b].mean()),
            "boot_reps": item_bootstrap_diffs(cor[a], cor[b], ev, 200, 1000 + seed + off).tolist(),
            "mcnemar": mcnemar_exact(cor[a], cor[b], ev),
        }
    row = {
        "model": model, "seed": seed, "n_eval": n, "layer": 1, "n_layers": 2, "hidden_dim": 8, "n_train_rows": 10,
        "weights_dtype": "fp16", "chosen_edge_dim": 128,
        "accuracies": {a: float(cor[a].mean()) for a in ARMS},
        "contrasts": contrasts,
        "acc_boot_reps": {a: item_bootstrap_diffs(cor[a], np.zeros(n, bool), ev, 200, 5000 + seed).tolist() for a in ARMS},
        "leakage_audit": {"passed": True},
        "leace_diag": {"max_rel_change_queries": 0.0, "agree_LEACE_full_vs_B0": 1.0},
        "chance": 0.2,
    }
    if seed in range(5):
        sh = {a: rng.random(n) < 0.2 for a in ("M", "B0", "B3_full")}
        row["shuffled_label"] = {
            "chance": 0.2,
            "boot_reps": {a: item_bootstrap_diffs(v, np.zeros(n, bool), ev, 200, 3000 + seed).tolist() for a, v in sh.items()},
        }
    return row


@pytest.fixture
def runtime(tmp_path, monkeypatch):
    monkeypatch.setattr(agg, "RUNTIME", tmp_path)
    monkeypatch.setattr(agg, "figure", lambda summary: None)
    return tmp_path


def _write(runtime: Path, model: str, p_conf: dict, p_hold: dict) -> None:
    for phase, seeds, p in (("confirmatory", CONFIRMATORY, p_conf), ("holdout", HOLDOUT, p_hold)):
        d = runtime / phase
        d.mkdir(exist_ok=True)
        for s in seeds:
            (d / f"{model.replace('/', '_')}__seed{s}.json").write_text(json.dumps(_row(model, s, p)))


WHITENING_WINS = {"M": 0.85, "M_authors": 0.85, "B0": 0.7, "B3_full": 0.98, "B3_20": 0.35, "LEACE_full": 0.7, "LEACE_20": 0.3}
SHEAF_TIES = {**WHITENING_WINS, "B3_full": 0.85}


def test_falsified_needs_both_splits(runtime):
    models = list(MODELS)
    for m in models[:3]:
        _write(runtime, m, WHITENING_WINS, WHITENING_WINS)
    _write(runtime, models[3], WHITENING_WINS, SHEAF_TIES)
    agg.main()
    s = json.loads((runtime / "summary.json").read_text())
    labels = [s["models"][m]["verdict"]["label"] for m in models]
    assert labels == ["falsified", "falsified", "falsified", "inconclusive"]
    assert s["verdict_v3"] == "falsified"


def test_not_falsified_when_whitening_does_not_win(runtime):
    for m in MODELS:
        _write(runtime, m, SHEAF_TIES, SHEAF_TIES)
    agg.main()
    s = json.loads((runtime / "summary.json").read_text())
    assert {e["verdict"]["label"] for e in s["models"].values()} == {"not_falsified"}
    assert s["verdict_v3"] == "inconclusive"
    assert s["supported_reachable"] is False


def test_incomplete_model_is_inconclusive(runtime):
    m = next(iter(MODELS))
    d = runtime / "confirmatory"
    d.mkdir()
    (d / "x__seed0.json").write_text(json.dumps(_row(m, 0, WHITENING_WINS)))
    agg.main()
    s = json.loads((runtime / "summary.json").read_text())
    assert s["models"][m]["verdict"]["label"] == "inconclusive"
    assert s["verdict_v3"] == "inconclusive"


def test_v3b_models_without_files_are_not_run_and_stay_out_of_the_rule(runtime):
    gemma = "google/gemma-2-9b"
    _write(runtime, gemma, WHITENING_WINS, WHITENING_WINS)
    agg.main("v3b", runtime=runtime)
    s = json.loads((runtime / "summary.json").read_text())
    assert list(s["models"]) == [gemma]
    assert {m["model"]: m["status"] for m in s["not_run"]} == {
        "meta-llama/Llama-2-7b-hf": "not_run_no_access",
        "meta-llama/Meta-Llama-3-8B": "not_run_no_access",
    }
    assert s["models"][gemma]["verdict"]["label"] == "falsified"
    assert s["verdict_v3b"] == "consistent_with_v3"
    assert len(s["holm_confirmatory"]) == 3
    assert s["combined_table2"]["n_run"] == 6 and s["combined_table2"]["n_falsified"] == 6
    assert set(s["combined_table2"]["not_run"]) == {"Llama-2-7B", "Llama-3-8B"}
    assert s["models"][gemma]["paper"] == MODELS_V3B[gemma]["paper"]


def test_v3b_mixed_and_contradicting(runtime):
    gemma, l2 = "google/gemma-2-9b", "meta-llama/Llama-2-7b-hf"
    _write(runtime, gemma, WHITENING_WINS, WHITENING_WINS)
    _write(runtime, l2, SHEAF_TIES, SHEAF_TIES)
    agg.main("v3b", runtime=runtime)
    assert json.loads((runtime / "summary.json").read_text())["verdict_v3b"] == "mixed"
    _write(runtime, gemma, SHEAF_TIES, SHEAF_TIES)
    agg.main("v3b", runtime=runtime)
    assert json.loads((runtime / "summary.json").read_text())["verdict_v3b"] == "contradicts_v3"
    agg.main("v3")  # leave the module in v3 mode for any later test
