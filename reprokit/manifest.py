"""Run manifests: git SHA, config hash, env, per-stage timings."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import orjson
from pydantic import BaseModel, Field


def _git_sha() -> str | None:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True
        ).strip()
        return out or None
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def config_hash(cfg: dict[str, Any]) -> str:
    blob = orjson.dumps(cfg, option=orjson.OPT_SORT_KEYS)
    return hashlib.sha256(blob).hexdigest()[:16]


class StageTiming(BaseModel):
    name: str
    seconds: float


class RunManifest(BaseModel):
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    git_sha: str | None = None
    config_hash: str
    experiment: str
    mode: str
    seed: int | None = None
    backend: str = "cpu"
    python: str = Field(default_factory=lambda: sys.version.split()[0])
    platform: str = Field(default_factory=lambda: platform.platform())
    env: dict[str, str] = Field(default_factory=dict)
    stages: list[StageTiming] = Field(default_factory=list)
    artifacts: list[str] = Field(default_factory=list)

    @classmethod
    def capture(
        cls,
        *,
        cfg: dict[str, Any],
        experiment: str,
        mode: str,
        backend: str,
        seed: int | None = None,
        extra_env: dict[str, str] | None = None,
    ) -> RunManifest:
        env = {k: os.environ.get(k, "") for k in ("CUDA_VISIBLE_DEVICES", "OMP_NUM_THREADS")}
        if extra_env:
            env.update(extra_env)
        return cls(
            git_sha=_git_sha(),
            config_hash=config_hash(cfg),
            experiment=experiment,
            mode=mode,
            seed=seed,
            backend=backend,
            env=env,
        )

    def write(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(orjson.dumps(self.model_dump(), option=orjson.OPT_INDENT_2))

    def add_stage(self, name: str, seconds: float) -> None:
        self.stages.append(StageTiming(name=name, seconds=seconds))


def manifest_path(run_dir: Path, name: str = "manifest.json") -> Path:
    return run_dir / name