"""Local CPU backend."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class CpuBackend:
    name: str = "cpu"

    def run(self, fn: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        return fn()