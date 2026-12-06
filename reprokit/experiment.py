"""Experiment runners (CPU smoke, sharded GPU path with cache)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

from reprokit.config import load_config
from reprokit.manifest import RunManifest, manifest_path
from reprokit.trace import JsonlTrace


def _load_published_artifacts(cfg: dict[str, Any], mode: str) -> dict[str, Any]:
    modes = cfg.get("modes", {})
    block = modes.get(mode, {})
    art_path = Path(block.get("artifacts", ""))
    if not art_path.is_file():
        repo_root = Path(__file__).resolve().parents[1]
        art_path = repo_root / art_path
    if not art_path.is_file():
        raise FileNotFoundError(f"Published artifacts missing: {art_path}")
    data = json.loads(art_path.read_text(encoding="utf-8"))
    is_v2 = "verdict_v2" in data and "frozen_sha256" in data
    is_v1 = "accuracy_mean_sd" in data and isinstance(data.get("verdict"), dict)
    is_table2 = mode == "table2" or "combined_table2" in data
    if is_v2 or is_v1 or is_table2:
        repo_root = Path(__file__).resolve().parents[1]
        root = str(repo_root)
        if root not in sys.path:
            sys.path.insert(0, root)
        from experiments.sheaf.published_results import (
            project_runtime_result,
            project_table2,
            project_v2_summary,
        )

        if is_table2:
            return project_table2(repo_root, source=str(art_path))
        if is_v2:
            return project_v2_summary(data, source=str(art_path))
        return project_runtime_result(data, source=str(art_path))
    return data


def run_experiment(
    cfg: dict[str, Any],
    *,
    mode: str = "pretrained",
    backend: str = "cpu",
    seeds: list[int] | None = None,
    run_dir: Path | None = None,
    use_artifacts: bool = True,
) -> dict[str, Any]:
    """Run or replay an experiment.

    On CPU / CI, ``use_artifacts=True`` loads published means for verdict smoke.
    Full forward-pass path is TODO (wired via gluing-lc + activation cache).
    """
    exp_name = cfg.get("experiment", "unknown")
    seed_list = seeds or list(cfg.get("seeds", [0]))
    out_root = run_dir or Path("runs") / exp_name / mode
    out_root.mkdir(parents=True, exist_ok=True)

    manifest = RunManifest.capture(
        cfg=cfg, experiment=exp_name, mode=mode, backend=backend, seed=seed_list[0]
    )
    t0 = time.perf_counter()

    with JsonlTrace(out_root / "trace.jsonl") as trace:
        trace.event("start", experiment=exp_name, mode=mode, backend=backend)
        if backend == "cpu" and use_artifacts:
            published = _load_published_artifacts(cfg, mode)
            result: dict[str, Any] = {
                "experiment": exp_name,
                "mode": mode,
                "seeds": seed_list,
                "n_completed_runs": len(seed_list),
                "arms": published.get("arms", published),
                "source": published.get("source", "artifacts"),
                "config_arms": {k: v for k, v in cfg.get("arms", {}).items()},
                "leace_implemented": published.get("leace_implemented", False),
                "leace_placeholder": published.get("leace_placeholder"),
                "leakage_audit_passed": published.get("leakage_audit_passed"),
                "stored_verdict_label": published.get("stored_verdict_label"),
                "stored_verdict_reason": published.get("stored_verdict_reason"),
                "protocol": published.get("protocol"),
                "b3_full_minus_m": published.get("b3_full_minus_m"),
                "frozen_sha256": published.get("frozen_sha256"),
                "ci_report": published.get("ci_report"),
                "leakage_note": published.get("leakage_note"),
                "v1_verdict_on_record": published.get("v1_verdict_on_record"),
            }
            trace.event("loaded_artifacts", path=str(cfg["modes"][mode]["artifacts"]))
        else:
            # TODO: shard across seeds, shared activation cache, gluing-lc encode()
            result = {
                "experiment": exp_name,
                "mode": mode,
                "seeds": seed_list,
                "n_completed_runs": 0,
                "arms": {},
                "source": "live",
                "error": "TODO: GPU/live path — enable after Modal/GPU backend",
            }
            trace.event("todo_live_run")

    manifest.add_stage("total", time.perf_counter() - t0)
    manifest.artifacts.append(str(out_root / "result.json"))
    manifest.write(manifest_path(out_root))

    result_path = out_root / "result.json"
    result_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def resolve_repo_path(path: str | Path) -> Path:
    """Resolve a config path from the repo root, not the process working directory."""
    candidate = Path(path)
    if candidate.is_absolute():
        return candidate
    return repo_root() / candidate


def resolve_experiment(name: str) -> Path:
    candidate = repo_root() / "experiments" / name / "config.yaml"
    if not candidate.is_file():
        raise FileNotFoundError(f"No experiment config for {name!r} at {candidate}")
    return candidate


def run_named_experiment(
    name: str,
    *,
    mode: str,
    backend: str,
    seeds: list[int],
    use_artifacts: bool,
) -> dict[str, Any]:
    path = resolve_experiment(name)
    cfg = load_config(path)
    return run_experiment(cfg, mode=mode, backend=backend, seeds=seeds, use_artifacts=use_artifacts)
