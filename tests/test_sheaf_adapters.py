"""CPU checks: adapters import, and one stored result number is reproduced."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from experiments.sheaf.arms import (
    ARM_METHODS,
    LEACE_PRESERVED_DIAGNOSTIC_NOT_RUN,
    apply_b2,
)
from experiments.sheaf.leakage_audit import run_leakage_audit
from harness.arms import TrainStats
from reprokit.config import load_config
from reprokit.experiment import run_experiment
from reprokit.verdict import evaluate_verdict

REPO = Path(__file__).resolve().parents[1]


def test_adapters_load_and_reproduce_stored_b2_mean(tmp_path: Path) -> None:
    cfg = load_config(REPO / "experiments" / "sheaf" / "config.yaml")
    art = Path(cfg["modes"]["pretrained"]["artifacts"])
    if not art.is_file():
        art = REPO / art
    raw = json.loads(art.read_text(encoding="utf-8"))
    stored_b2 = raw["accuracy_mean_sd"]["B2_mean"]

    assert art.name == "whitening_harness_20261130T090037Z.json"
    assert "LEACE" not in art.read_text(encoding="utf-8")
    assert ARM_METHODS["B2"] == "per_dim_zscore"

    result = run_experiment(
        cfg,
        mode="pretrained",
        backend="cpu",
        seeds=[0],
        run_dir=tmp_path / "run",
        use_artifacts=True,
    )
    assert result["arms"]["B2"]["source_fraction"] == stored_b2
    assert result["protocol"] == "v1"
    assert result["stored_verdict_label"] == raw["verdict"]["verdict"] == "inconclusive"
    assert result["leace_implemented"] is False
    assert result["leace_placeholder"] == LEACE_PRESERVED_DIAGNOSTIC_NOT_RUN["name"]
    assert LEACE_PRESERVED_DIAGNOSTIC_NOT_RUN["stored_accuracy"] is None

    stats = TrainStats(
        mean=np.array([2.0, 4.0], dtype=np.float32),
        std=np.array([1.0, 2.0], dtype=np.float32),
        zca_W=np.eye(2, dtype=np.float32),
        eps_chosen=0.0,
        eps_grid={},
    )
    rows = np.array([[1.0, 3.0], [3.0, 5.0]], dtype=np.float32)
    got = apply_b2(rows, stats)
    np.testing.assert_allclose(got, (rows - stats.mean) / stats.std)

    audit = run_leakage_audit(
        facts=[{"expressions": ["a", "b"]}, {"expressions": ["x"]}],
        train_ids=[0],
        test_ids=[1],
        prompt_to_row={"a": None, "x": None},
        rows_used_for_fit=["a", "b"],
    )
    assert audit["leakage_audit_passed"] is True
    assert run_leakage_audit()["leakage_audit_passed"] is None

    verdict = evaluate_verdict(REPO / "experiments" / "sheaf" / "verdict_prereg.yaml", result)
    assert verdict.label == "inconclusive"
    assert verdict.summary.startswith("Verdict v1:")


def test_v2_replay_prints_falsified_and_stored_gpt2_contrast(tmp_path: Path) -> None:
    cfg = load_config(REPO / "experiments" / "sheaf" / "config.yaml")
    art = Path(cfg["modes"]["v2"]["artifacts"])
    if not art.is_file():
        art = REPO / art
    raw = json.loads(art.read_text(encoding="utf-8"))
    stored = raw["models"]["gpt2"]["contrasts"]["B3_full_minus_M"]
    assert raw["frozen_sha256"] == cfg["modes"]["v2"]["frozen_sha256"]
    assert raw["frozen_sha256"].startswith("12956d382d43")
    assert "leakage" not in art.read_text(encoding="utf-8").lower()

    result = run_experiment(
        cfg,
        mode="v2",
        backend="cpu",
        seeds=[0],
        run_dir=tmp_path / "v2",
        use_artifacts=True,
    )
    got = result["b3_full_minus_m"]["confirmatory"]["gpt2"]
    assert got["estimate"] == stored["estimate"]
    assert got["ci95"] == stored["ci95"]
    assert result["protocol"] == "v2"
    assert result["stored_verdict_label"] == "falsified"
    assert result["v1_verdict_on_record"] == "inconclusive"
    assert result["leakage_audit_passed"] is None
    assert "left unset" in result["leakage_note"]

    verdict = evaluate_verdict(REPO / "experiments" / "sheaf" / "verdict_prereg.yaml", result)
    assert verdict.label == "falsified"
    assert verdict.summary.startswith("Verdict v2: falsified")
    assert "11.09" in verdict.summary
    assert "holdout gpt2: 11.00" in verdict.summary


def test_table2_replay_reads_eight_stored_contrasts(tmp_path: Path) -> None:
    cfg = load_config(REPO / "experiments" / "sheaf" / "config.yaml")
    result = run_experiment(
        cfg,
        mode="table2",
        backend="cpu",
        seeds=[0],
        run_dir=tmp_path / "table2",
        use_artifacts=True,
    )
    rows = result["b3_full_minus_m"]
    assert list(rows) == [
        "GPT-2",
        "Phi-2",
        "Mistral-7B",
        "OLMo-2-7B",
        "Qwen-2.5-7B",
        "Gemma-2-9B",
        "Llama-2-7B",
        "Llama-3-8B",
    ]
    assert round(rows["GPT-2"]["confirmatory"]["estimate_pp"], 2) == 11.09
    assert round(rows["Phi-2"]["confirmatory"]["estimate_pp"], 2) == 14.51
    assert round(rows["Gemma-2-9B"]["confirmatory"]["estimate_pp"], 2) == 18.02
    assert round(rows["Qwen-2.5-7B"]["holdout"]["estimate_pp"], 2) == 21.20
    verdict = evaluate_verdict(REPO / "experiments" / "sheaf" / "verdict_prereg.yaml", result)
    assert verdict.label == "replayed"
    assert "confirmatory Phi-2: 14.51" in verdict.summary
    assert "holdout Qwen-2.5-7B: 21.20" in verdict.summary


def test_config_and_table2_work_outside_the_repo(tmp_path: Path, monkeypatch) -> None:
    from typer.testing import CliRunner

    from experiments.sheaf.run import main
    from reprokit.cli import app
    from reprokit.experiment import resolve_experiment, resolve_repo_path

    monkeypatch.chdir(tmp_path)
    cfg_path = resolve_experiment("sheaf")
    assert cfg_path == REPO / "experiments" / "sheaf" / "config.yaml"
    assert resolve_repo_path("experiments/sheaf/verdict_prereg.yaml").is_file()

    replay = CliRunner().invoke(
        app, ["run", "sheaf", "--backend", "cpu", "--mode", "v2", "--seeds", "0"]
    )
    assert replay.exit_code == 0, replay.output
    assert "falsified" in replay.output

    live = CliRunner().invoke(
        app, ["run", "sheaf", "--backend", "cpu", "--live", "--mode", "v2", "--seeds", "0"]
    )
    assert live.exit_code != 0
    assert "error" in live.output

    assert main(["--mode", "table2"]) == 0


def test_live_placeholder_is_not_inconclusive(tmp_path: Path) -> None:
    from reprokit.experiment import resolve_repo_path

    cfg = load_config(REPO / "experiments" / "sheaf" / "config.yaml")
    result = run_experiment(
        cfg,
        mode="v2",
        backend="modal",
        seeds=[0],
        run_dir=tmp_path / "live",
        use_artifacts=False,
    )
    assert result["arms"] == {}
    assert "stored_verdict_label" not in result
    verdict = evaluate_verdict(resolve_repo_path(cfg["reprokit"]["verdict"]), result)
    assert verdict.label == "error"
    assert verdict.ok is False
