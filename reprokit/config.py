"""Load experiment and harness configs (Pydantic v2)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class ArmConfig(BaseModel):
    description: str = ""
    method: str


class ReprokitPaths(BaseModel):
    verdict: str
    exploratory: str | None = None


class ExperimentConfig(BaseModel):
    experiment: str
    paper: str | None = None
    arms: dict[str, ArmConfig]
    seeds: list[int] = Field(default_factory=lambda: [0, 1, 2, 3, 4])
    n_facts: int = 512
    modes: dict[str, Any] = Field(default_factory=dict)
    reprokit: ReprokitPaths

    model_config = {"extra": "allow"}


def load_yaml(path: Path | str) -> dict[str, Any]:
    with Path(path).open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_config(path: Path | str) -> dict[str, Any]:
    """Load raw experiment dict (backward-compatible with run.py)."""
    return load_yaml(path)


def load_experiment_config(path: Path | str) -> ExperimentConfig:
    return ExperimentConfig.model_validate(load_yaml(path))
