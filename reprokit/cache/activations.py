"""Content-addressed activation/embedding cache (mmap safetensors)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Literal

import numpy as np
from platformdirs import user_cache_dir
from safetensors import safe_open
from safetensors.numpy import save_file

try:
    import pyarrow.ipc as ipc

    _HAS_ARROW = True
except ImportError:
    _HAS_ARROW = False

DTypeStr = Literal["float32", "float16", "bfloat16"]


def cache_key(
    *,
    model: str,
    revision: str,
    layer: int,
    inputs_digest: str,
    dtype: DTypeStr,
) -> str:
    payload = json.dumps(
        {
            "model": model,
            "revision": revision,
            "layer": layer,
            "inputs": inputs_digest,
            "dtype": dtype,
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def inputs_digest(texts: list[str]) -> str:
    h = hashlib.sha256()
    for t in texts:
        h.update(t.encode())
        h.update(b"\0")
    return h.hexdigest()


class ActivationCache:
    """Disk cache under XDG_CACHE_HOME/reprokit/activations."""

    def __init__(self, root: Path | None = None) -> None:
        base = Path(user_cache_dir("reprokit", "jerrydjin")) if root is None else root
        self.root = base / "activations"
        self.root.mkdir(parents=True, exist_ok=True)

    def path_for(self, key: str, fmt: Literal["safetensors", "arrow"] = "safetensors") -> Path:
        sub = self.root / key[:2]
        sub.mkdir(parents=True, exist_ok=True)
        ext = "safetensors" if fmt == "safetensors" else "arrow"
        return sub / f"{key}.{ext}"

    def has(self, key: str) -> bool:
        return self.path_for(key).is_file() or self.path_for(key, "arrow").is_file()

    def store_numpy(self, key: str, tensor: np.ndarray, meta: dict[str, Any] | None = None) -> Path:
        path = self.path_for(key)
        payload: dict[str, np.ndarray] = {"activations": np.ascontiguousarray(tensor)}
        if meta:
            meta_str = {k: str(v) for k, v in meta.items()}
            save_file({"activations": payload["activations"]}, path, metadata=meta_str)
        else:
            save_file(payload, path)
        return path

    def load_numpy(self, key: str) -> np.ndarray:
        st_path = self.path_for(key)
        if st_path.is_file():
            with safe_open(st_path, framework="numpy") as f:
                return f.get_tensor("activations")
        ar_path = self.path_for(key, "arrow")
        if not _HAS_ARROW or not ar_path.is_file():
            raise FileNotFoundError(key)
        with ipc.open_file(ar_path) as reader:
            table = reader.read_all()
            return table.column("activations").combine_chunks().to_numpy()

    def get_or_compute(
        self,
        key: str,
        compute_fn,
        *,
        meta: dict[str, Any] | None = None,
    ) -> np.ndarray:
        if self.has(key):
            return self.load_numpy(key)
        arr = compute_fn()
        self.store_numpy(key, arr, meta=meta)
        return arr
