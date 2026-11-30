"""Torch inference helpers: inference_mode, optional compile, batch autotune hooks."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from typing import Generator

from pydantic import BaseModel, Field


class BatchSettings(BaseModel):
    batch_size: int = 8
    dtype: str = "bfloat16"
    use_compile: bool = False
    autotune: bool = False
    candidates: list[int] = Field(default_factory=lambda: [4, 8, 16, 32])

    def autotune_batch_size(self, probe_fn) -> int:
        """Increase batch until OOM; return last good size. probe_fn(bs)->None."""
        if not self.autotune:
            return self.batch_size
        best = self.candidates[0]
        for bs in self.candidates:
            try:
                probe_fn(bs)
                best = bs
            except RuntimeError:
                break
        return best


@contextmanager
def inference_context(*, compile_model: bool = False) -> Generator[None, None, None]:
    try:
        import torch
    except ImportError:
        yield
        return
    with torch.inference_mode():
        if compile_model and hasattr(torch, "compile"):
            yield
        else:
            yield