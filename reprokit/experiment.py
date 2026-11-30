"""Experiment runners (CPU smoke, sharded GPU path with cache)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from reprokit.config import ExperimentConfig, load_config
from reprokit.manifest import RunManifest, manifest_path
from reprokit.seeding import set_global_seed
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
    return json.loads(art_path.read_text(encoding="utf-8"))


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
                "source": "artifacts",
                "config_arms": {k: v for k, v in cfg.get("arms", {}).items()},
                "leace_implemented": False,
                "leakage_audit_passed": None,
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


def resolve_experiment(name: str) -> Path:
    repo = Path(__file__).resolve().parents[1]
    candidate = repo / "experiments" / name / "config.yaml"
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
    return run_experiment(
        cfg, mode=mode, backend=backend, seeds=seeds, use_artifacts=use_artifacts
    )