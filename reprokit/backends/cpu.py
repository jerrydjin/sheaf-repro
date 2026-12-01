"""Local CPU backend."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass
class CpuBackend:
    name: str = "cpu"

    def run(self, fn: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        return fn()
