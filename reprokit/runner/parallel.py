"""Parallel, sharded, resumable runs (idempotent checkpoints)."""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RunShard:
    seed: int
    shard_id: int


def _checkpoint_path(root: Path, shard: RunShard) -> Path:
    return root / "checkpoints" / f"seed{shard.seed}_shard{shard.shard_id}.json"


def shard_done(root: Path, shard: RunShard) -> bool:
    return _checkpoint_path(root, shard).is_file()


def write_checkpoint(root: Path, shard: RunShard, payload: dict[str, Any]) -> None:
    path = _checkpoint_path(root, shard)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_checkpoint(root: Path, shard: RunShard) -> dict[str, Any] | None:
    path = _checkpoint_path(root, shard)
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def run_sharded(
    shards: list[RunShard],
    worker: Callable[[RunShard], dict[str, Any]],
    *,
    run_dir: Path,
    max_workers: int | None = None,
) -> list[dict[str, Any]]:
    """Process-pool over shards; skip completed checkpoints (idempotent)."""
    if max_workers is None:
        max_workers = max(1, (os.cpu_count() or 2) - 1)
    pending = [s for s in shards if not shard_done(run_dir, s)]
    results: list[dict[str, Any]] = []
    for s in shards:
        prev = load_checkpoint(run_dir, s)
        if prev is not None:
            results.append(prev)

    if not pending:
        return results

    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        futs = {pool.submit(worker, s): s for s in pending}
        for fut in as_completed(futs):
            shard = futs[fut]
            payload = fut.result()
            write_checkpoint(run_dir, shard, payload)
            results.append(payload)
    return results
