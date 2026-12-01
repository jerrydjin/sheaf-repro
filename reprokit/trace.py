"""JSONL structured traces for experiment steps."""

from __future__ import annotations

from pathlib import Path
from typing import Any, TextIO

import orjson


class JsonlTrace:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fh: TextIO | None = None

    def __enter__(self) -> JsonlTrace:
        self._fh = self.path.open("a", encoding="utf-8")
        return self

    def __exit__(self, *exc: object) -> None:
        if self._fh:
            self._fh.close()
            self._fh = None

    def event(self, kind: str, **payload: Any) -> None:
        if self._fh is None:
            raise RuntimeError("JsonlTrace not open")
        row = {"kind": kind, **payload}
        self._fh.write(orjson.dumps(row).decode() + "\n")
        self._fh.flush()
