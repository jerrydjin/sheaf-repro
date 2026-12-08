#!/usr/bin/env python3
"""Thin wrapper: run sheaf falsification experiment via reprokit."""

from __future__ import annotations

import argparse
from pathlib import Path

from reprokit.config import load_config
from reprokit.experiment import resolve_repo_path, run_experiment
from reprokit.verdict import evaluate_verdict


def _default_config() -> Path:
    return Path(__file__).resolve().parent / "config.yaml"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=_default_config(),
        help="Experiment YAML (default: experiments/sheaf/config.yaml)",
    )
    parser.add_argument(
        "--mode",
        choices=("v2", "table2", "pretrained", "random_weights"),
        default="v2",
        help="v2, table2 (eight stored Table 2 contrasts), pretrained, or random_weights",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Load config and print plan without executing",
    )
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    if args.dry_run:
        print(f"Would run experiment={cfg.get('experiment')} mode={args.mode}")
        return 0

    result = run_experiment(cfg, mode=args.mode)
    verdict_path = resolve_repo_path(cfg["reprokit"]["verdict"])
    verdict = evaluate_verdict(verdict_path, result)
    print(verdict.summary)
    if result.get("stored_verdict_label"):
        return 0
    return 0 if verdict.ok or verdict.label == "inconclusive" else 1


if __name__ == "__main__":
    raise SystemExit(main())
