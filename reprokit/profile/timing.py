"""Per-stage timing for manifests."""

from __future__ import annotations

import time
from collections.abc import Generator
from contextlib import contextmanager


class StageTimer:
    def __init__(self) -> None:
        self.stages: list[tuple[str, float]] = []

    @contextmanager
    def stage(self, name: str) -> Generator[None, None, None]:
        t0 = time.perf_counter()
        try:
            yield
        finally:
            self.stages.append((name, time.perf_counter() - t0))
