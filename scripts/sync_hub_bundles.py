#!/usr/bin/env python3
"""Deterministically build and verify Hub staging bundles and Space overlay data.

Builds (by copying from canonical repo files — never hand-edit the copies):

1. ``space/hub/data/``, ``space/hub/logs/``, ``space/hub/traces/``
   Self-contained data/log/trace overlay for the Hugging Face Space.
2. ``hub/reprokit/``
   Staged open-artifact repository for ``reprokit`` (with ``MANIFEST.json``).
3. ``hub/sheaf-repro-agent-traces/``
   Staged dataset bundle of run-level evidence (pre-registrations, traces,
   logs, summaries, and ``MANIFEST.json``).

Pass ``--check`` to build into a temporary directory and exit non-zero if the
committed bundle trees differ from a fresh build.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SUMMARY_COPIES: tuple[tuple[str, str], ...] = (
    ("runtime/v2/summary.json", "v2_summary.json"),
    ("runtime/v2_leace/summary.json", "v2_leace_summary.json"),
    ("runtime/v3_table2/summary.json", "v3_table2_summary.json"),
    ("runtime/v3b_gated/summary.json", "v3b_gated_summary.json"),
)

EXTRA_LOG_COPIES: tuple[tuple[str, str, bool], ...] = (
    ("runtime/v2/run_v2.log", "run_v2.log", True),
    ("runtime/v2_leace/modal_run.log", "modal_run.log", True),
    ("runtime/v2/layers_oom.json", "layers_oom.json", False),
)

PREREG_FILES: tuple[str, ...] = (
    "docs/PREREGISTRATION.md",
    "docs/PREREG_v2.md",
    "docs/PREREG_v3_table2.md",
    "docs/PREREG_v3b_gated.md",
)

REPROKIT_TESTS: tuple[str, ...] = (
    "tests/test_bootstrap.py",
    "tests/test_cache.py",
    "tests/test_modal_cost.py",
    "tests/test_sheaf_adapters.py",
    "tests/test_verdict.py",
)

REPROKIT_HARNESS_FILES: tuple[str, ...] = (
    "harness/__init__.py",
    "harness/arms.py",
    "harness/leakage_audit.py",
    "harness/retrieval_ext.py",
)

REPROKIT_RUNTIME_FILES: tuple[str, ...] = (
    "runtime/v2/summary.json",
    "runtime/v3_table2/summary.json",
    "runtime/v3b_gated/summary.json",
    "runtime/results/whitening_harness_20261130T090037Z.json",
    "runtime/results/whitening_harness_20261130T091420Z.json",
)

FAILED_RUN_DESCRIPTIONS: dict[str, str] = {
    "run_20261130T085902Z.log": (
        "FAILED seed 0: AttributeError ('numpy.ndarray' object has no attribute 'numpy')"
    ),
    "run_20261130T085939Z.log": (
        "FAILED seed 0: AttributeError ('numpy.ndarray' object has no attribute 'numpy')"
    ),
    "run_20261130T090809Z.log": (
        "FAILED seeds 0-4: UnboundLocalError (local variable 'model' before assignment)"
    ),
    "layers_oom.json": (
        "FAILED layer-phase attempts: 3 OOM-kills before prompt-map concatenation fix"
    ),
}

_REDACT_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"/workspace[^\s\"'`:,;)\]}]*"), "[redacted-path]"),
    (re.compile(r"/home/[^\s\"'`:,;)\]}]*"), "[redacted-path]"),
    (re.compile(r"/Users/[^\s\"'`:,;)\]}]*"), "[redacted-path]"),
    (re.compile(r"/cursor/stores[^\s\"'`:,;)\]}]*"), "[redacted-path]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[redacted-email]"),
    (re.compile(r"MODAL_TOKEN\w*\s*=\s*\S+"), "MODAL_TOKEN=[redacted]"),
)

_SKIP_DIR_NAMES = {"__pycache__", "target", ".pytest_cache", ".ruff_cache"}
_SKIP_SUFFIXES = {".pyc", ".pyo"}


def redact_text(text: str) -> str:
    """Replace local filesystem paths, emails, or token assignments with visible markers."""
    out = text
    for pattern, repl in _REDACT_PATTERNS:
        out = pattern.sub(repl, out)
    return out


def _copy_file(src: Path, dst: Path, *, redact: bool = False) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if redact:
        raw = src.read_text(encoding="utf-8")
        dst.write_text(redact_text(raw), encoding="utf-8")
    else:
        shutil.copyfile(src, dst)


def _copy_tree(src: Path, dst: Path, *, redact: bool = False) -> None:
    for item in sorted(src.rglob("*")):
        rel = item.relative_to(src)
        if any(part in _SKIP_DIR_NAMES for part in rel.parts):
            continue
        if item.is_dir():
            continue
        if item.suffix in _SKIP_SUFFIXES or item.name == ".gitkeep":
            continue
        _copy_file(item, dst / rel, redact=redact)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_manifest(bundle_root: Path) -> None:
    entries = []
    for path in sorted(bundle_root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(bundle_root).as_posix()
        if rel == "MANIFEST.json":
            continue
        entries.append(
            {
                "path": rel,
                "size": path.stat().st_size,
                "sha256": _sha256_file(path),
            }
        )
    manifest = {"files": entries}
    (bundle_root / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


def _build_logs_dir(root: Path, dst: Path, *, include_index: bool) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for src in sorted((root / "logs").glob("*.log")):
        _copy_file(src, dst / src.name, redact=True)
    for rel_src, dst_name, should_redact in EXTRA_LOG_COPIES:
        _copy_file(root / rel_src, dst / dst_name, redact=should_redact)

    if include_index:
        lines = [
            "# Bundled Run Logs Index",
            "",
            "Copied from `logs/`, `runtime/v2/run_v2.log`, `runtime/v2_leace/modal_run.log` "
            "(absolute workspace path prefixes replaced with `[redacted-path]`), and "
            "`runtime/v2/layers_oom.json`.",
            "",
            "## Failed runs included",
            "",
        ]
        for fname, desc in FAILED_RUN_DESCRIPTIONS.items():
            lines.append(f"- `{fname}`: {desc}")
        lines.extend(
            [
                "- Also see `../traces/v3_table2/cli_logs/full.log` (first v3 full launch "
                "stopped after 7B float32 `linalg.eigh` error) and "
                "`../traces/v3b_gated/cli_logs/gated.log` (first v3b launch skipped Llama "
                "models with HTTP 403 while licences were pending).",
                "",
                "## All files in `logs/`",
                "",
                "| File | Size (bytes) | Status note |",
                "| --- | ---: | --- |",
            ]
        )
        for path in sorted(dst.iterdir()):
            if not path.is_file() or path.name == "INDEX.md":
                continue
            note = FAILED_RUN_DESCRIPTIONS.get(path.name, "run log")
            lines.append(f"| `{path.name}` | {path.stat().st_size} | {note} |")
        (dst / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _build_traces_dir(root: Path, dst: Path) -> None:
    for sub in ("v3_table2", "v3b_gated"):
        _copy_tree(root / "traces" / sub, dst / sub, redact=True)


def _render_reprokit_readme() -> str:
    return """---
license: mit
tags:
  - reproducibility
  - evaluation-harness
  - neurips-2026-ml-intern-repro
  - sheaf-repro
---

# reprokit

Open-artifact CPU replay and shared reproduction/evaluation harness built for the
[sheaf-repro](https://github.com/jerrydjin/sheaf-repro) reproduction of Grant and Wang
([arXiv 2610.17117](https://arxiv.org/abs/2610.17117), NeurIPS 2026 ML Intern Repro
hackathon).

## What `reprokit` does

- **CPU summary replay (`reprokit run sheaf --backend cpu --mode ...`)**: loads stored
  runtime summary JSON files for four modes:
  - `v2` (`runtime/v2/summary.json`, 4 models: GPT-2, GPT-2 Medium, Pythia-160M,
    Pythia-410M; prints stored paired `B3_full - M` 95% CIs).
  - `table2` (`runtime/v2/summary.json`, `runtime/v3_table2/summary.json`, and
    `runtime/v3b_gated/summary.json`; prints stored `B3_full - M` 95% CIs for all 8
    Table 2 models).
  - `pretrained` (`runtime/results/whitening_harness_20261130T090037Z.json`; replays the
    v1 GPT-2 5-seed result).
  - `random_weights` (`runtime/results/whitening_harness_20261130T091420Z.json`; replays
    the v1 random-init control).
- **Shared harness primitives (`reprokit/`)**:
  - YAML config and pre-registered rule evaluation (`reprokit.config`, `reprokit.verdict`).
  - Vectorized bootstrap and exact McNemar statistics (`reprokit.stats`), with an
    optional PyO3/Rust acceleration crate (`reprokit_hot/`, fallback to NumPy when not
    compiled).
  - Content-addressed activation cache (`reprokit.cache.activations`).
  - Modal GPU cost estimator and spend-cap ledger (`reprokit.backends.cost`,
    `reprokit.backends.modal_backend`).
  - Structured JSONL run tracing, manifests, and `py-spy` profiling wrapper
    (`reprokit.trace`, `reprokit.manifest`, `reprokit.profile_cli`).

## What `reprokit` does NOT do

- It does **not** refit models or run transformer forward passes in CPU replay mode.
- It does **not** launch Modal or GPU jobs automatically (`--live` is a placeholder
  that exits non-zero rather than fabricating metrics).
- It does **not** recompute bootstrap CIs from per-item arrays; the CPU replay prints
  the stored summary intervals.
- It does **not** invent missing diagnostics: the v1 and v2 files replayed by `v2` and
  `pretrained` do not store a LEACE accuracy (so `LEACE_preserved_diagnostic_not_run`
  remains explicit) and do not store a leakage-audit record (so `leakage_audit_passed`
  remains unset).

> **Note on bundled summaries:** This staging repo bundles the five small summary JSON
> files under `runtime/` because `experiments/sheaf/config.yaml`, `reprokit run sheaf`,
> and `tests/test_sheaf_adapters.py` require them at run time. The stored summaries
> contain the label fields the original run wrote. Large per-seed runtime JSON files
> (hundreds of MB) are not copied here and live under `runtime/` in
> [github.com/jerrydjin/sheaf-repro](https://github.com/jerrydjin/sheaf-repro).

## Install and usage

Requires Python 3.11+ (tested on 3.11 in CI).

```bash
uv sync --all-extras --dev

# CPU replay modes
uv run reprokit run sheaf --backend cpu --mode v2 --seeds 0
uv run reprokit run sheaf --backend cpu --mode table2 --seeds 0
uv run reprokit run sheaf --backend cpu --mode pretrained --seeds 0

# Direct module entrypoint
uv run python -m experiments.sheaf.run --mode table2

# Modal cost estimate (offline calculation, does not launch anything)
uv run reprokit estimate --minutes-per-seed 12 --n-seeds 5 --spend-cap 60

# CPU test suite
uv run pytest -q --benchmark-disable \\
  tests/test_bootstrap.py tests/test_cache.py tests/test_modal_cost.py \\
  tests/test_sheaf_adapters.py tests/test_verdict.py
```

Optional Rust extension (`reprokit_hot/`):

```bash
uv pip install -e .
uv run maturin develop --release -m reprokit_hot/Cargo.toml
uv run python -c "import reprokit_hot; print('rust ok')"
```

## Limits

- Live GPU forward-pass wiring via `gluing-lc` is marked TODO in
  `reprokit/experiment.py`; full GPU runs live in `scripts/` and `modal_v3/` in the
  main repository.
- Additional science-stack tests (`test_v2_stats.py`, `test_v3_aggregate.py`,
  `test_leace_v2.py`) require `transformers` and `concept-erasure` and live in the
  main repository.
- See `REPROKIT.md` (copied from `docs/REPROKIT.md`) and `MANIFEST.json` for the exact
  file inventory and SHA-256 hashes.

## Source

Full repository, pre-registrations, GPU scripts, and per-seed artifacts:
[github.com/jerrydjin/sheaf-repro](https://github.com/jerrydjin/sheaf-repro).

License: MIT (`LICENSE`).

## Author's note

*(Empty. Jerry writes this section in his own words.)*
"""


def _render_traces_readme(bundle_root: Path) -> str:
    categories = ("prereg", "traces", "logs", "summaries")
    by_cat: dict[str, list[tuple[str, int]]] = {c: [] for c in categories}
    for path in sorted(bundle_root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(bundle_root).as_posix()
        if rel in ("README.md", "MANIFEST.json"):
            continue
        top = rel.split("/", 1)[0]
        if top in by_cat:
            by_cat[top].append((rel, path.stat().st_size))

    total_files = sum(len(v) for v in by_cat.values())
    total_bytes = sum(sz for v in by_cat.values() for _, sz in v)

    lines = [
        "---",
        "license: mit",
        "tags:",
        "  - agent-traces",
        "  - reproduction",
        "  - neurips-2026-ml-intern-repro",
        "---",
        "",
        "# sheaf-repro-agent-traces",
        "",
        "Run-level evidence bundle for the [sheaf-repro](https://github.com/jerrydjin/sheaf-repro) "
        "reproduction of Grant and Wang ([arXiv 2610.17117](https://arxiv.org/abs/2610.17117), "
        "NeurIPS 2026 ML Intern Repro hackathon).",
        "",
        "## What is NOT included",
        "",
        "- **Agent chat transcripts are NOT included.** This bundle is **not** a full transcript "
        "of the AI agent chat sessions. The agent sessions' own chat transcripts exist, but they "
        "are not included in this staged bundle because they have not yet been scrubbed and "
        "reviewed for publication.",
        "- <!-- TODO(transcripts): add scrubbed agent-session transcripts after Jerry's review; "
        "the dataset card must be updated when they are added -->",
        "- **Large per-seed runtime JSON files (hundreds of MB) are NOT copied here.** They live "
        "under `runtime/` in the GitHub repository "
        "[github.com/jerrydjin/sheaf-repro](https://github.com/jerrydjin/sheaf-repro).",
        "",
        "## What IS included",
        "",
        "This bundle contains run-level evidence copied deterministically by "
        "`scripts/sync_hub_bundles.py`:",
        "",
        f"- **Total data files (excluding `README.md` and `MANIFEST.json`):** {total_files} files "
        f"({total_bytes:,} bytes).",
        f"- `prereg/`: {len(by_cat['prereg'])} pre-registration documents "
        "(`PREREGISTRATION.md`, `PREREG_v2.md`, `PREREG_v3_table2.md`, `PREREG_v3b_gated.md`).",
        f"- `traces/`: {len(by_cat['traces'])} files from `traces/v3_table2/` and "
        "`traces/v3b_gated/` (including `cli_logs/`, `commands.txt`, and `README.md`).",
        f"- `logs/`: {len(by_cat['logs'])} files from `logs/*.log`, `runtime/v2/run_v2.log`, "
        "`runtime/v2_leace/modal_run.log`, and `runtime/v2/layers_oom.json`.",
        f"- `summaries/`: {len(by_cat['summaries'])} summary JSONs (`v2_summary.json`, "
        "`v2_leace_summary.json`, `v3_table2_summary.json`, `v3b_gated_summary.json`). "
        "Note: the stored summaries contain the label fields the original run wrote.",
        "- `MANIFEST.json`: relative path, byte size, and SHA-256 digest of every file in this "
        "bundle except `MANIFEST.json`.",
        "",
        "## Failed-run files included",
        "",
        "- `logs/run_20261130T085902Z.log`: failed seed 0 (`AttributeError` calling `.numpy()` "
        "on a NumPy array).",
        "- `logs/run_20261130T085939Z.log`: failed seed 0 (same `AttributeError` before fix).",
        "- `logs/run_20261130T090809Z.log`: failed seeds 0–4 (`UnboundLocalError` for `model` "
        "in random-weights encoding).",
        "- `logs/layers_oom.json`: three OOM-killed layer-phase attempts recorded before fixing "
        "prompt-map array concatenation.",
        "- `traces/v3_table2/cli_logs/full.log`: first v3 full launch, stopped after 7B models "
        "hit torch CPU `linalg.eigh` float32 error at hidden size >= 3584.",
        "- `traces/v3_table2/cli_logs/fp32.log`: local client interrupted after 6 seeds of the "
        "Phi-2 fp32 sensitivity check (resumed in `traces/v3_table2/cli_logs/fp32_resume.log`).",
        "- `traces/v3b_gated/cli_logs/gated.log`: first v3b launch where Llama-2-7B and "
        "Llama-3-8B returned HTTP 403 while gated licences were pending (later run in "
        "`traces/v3b_gated/cli_logs/gated_llamas.log`).",
        "",
        "## Redaction",
        "",
        "During staging, `scripts/sync_hub_bundles.py` replaced absolute host and workspace path "
        "prefixes in copied logs and trace files with `[redacted-path]`. No numbers, "
        "timestamps, or error messages were altered.",
        "",
        "## Exact file inventory",
        "",
        "| Relative path | Size (bytes) |",
        "| --- | ---: |",
    ]
    for cat in categories:
        for rel, sz in by_cat[cat]:
            lines.append(f"| `{rel}` | {sz} |")

    lines.extend(
        [
            "",
            "## Verdict",
            "",
            "<!-- TODO(verdict): pending adversarial review of the real-LEACE result; "
            "do not fill without Jerry's OK -->",
            "**Verdict: _TODO (pending review)_**",
            "",
            "## Author's note",
            "",
            "*(Empty. Jerry writes this section in his own words.)*",
            "",
        ]
    )
    return "\n".join(lines)


def build_space_overlay(root: Path, space_hub_dir: Path) -> None:
    """Build managed subdirectories (data/, logs/, traces/) under ``space_hub_dir``."""
    data_dir = space_hub_dir / "data"
    logs_dir = space_hub_dir / "logs"
    traces_dir = space_hub_dir / "traces"
    for d in (data_dir, logs_dir, traces_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    for rel_src, dst_name in SUMMARY_COPIES:
        _copy_file(root / rel_src, data_dir / dst_name, redact=False)
    _build_logs_dir(root, logs_dir, include_index=True)
    _build_traces_dir(root, traces_dir)


def build_reprokit_bundle(root: Path, dst: Path) -> None:
    """Build ``hub/reprokit/`` staging bundle."""
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True, exist_ok=True)

    _copy_tree(root / "reprokit", dst / "reprokit", redact=False)
    _copy_file(root / "reprokit_hot" / "Cargo.toml", dst / "reprokit_hot" / "Cargo.toml")
    if (root / "reprokit_hot" / "Cargo.lock").is_file():
        _copy_file(root / "reprokit_hot" / "Cargo.lock", dst / "reprokit_hot" / "Cargo.lock")
    _copy_tree(root / "reprokit_hot" / "src", dst / "reprokit_hot" / "src", redact=False)
    _copy_tree(root / "experiments" / "sheaf", dst / "experiments" / "sheaf", redact=False)
    for rel in REPROKIT_HARNESS_FILES:
        _copy_file(root / rel, dst / rel, redact=False)
    _copy_file(root / "pyproject.toml", dst / "pyproject.toml")
    _copy_file(root / "LICENSE", dst / "LICENSE")
    _copy_file(root / "docs" / "REPROKIT.md", dst / "REPROKIT.md")
    for rel in REPROKIT_TESTS:
        _copy_file(root / rel, dst / rel, redact=False)
    for rel in REPROKIT_RUNTIME_FILES:
        _copy_file(root / rel, dst / rel, redact=False)

    (dst / "README.md").write_text(_render_reprokit_readme(), encoding="utf-8")
    _write_manifest(dst)


def build_traces_bundle(root: Path, dst: Path) -> None:
    """Build ``hub/sheaf-repro-agent-traces/`` staging bundle."""
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True, exist_ok=True)

    for rel in PREREG_FILES:
        src = root / rel
        _copy_file(src, dst / "prereg" / src.name, redact=False)
    _build_traces_dir(root, dst / "traces")
    _build_logs_dir(root, dst / "logs", include_index=False)
    for rel_src, dst_name in SUMMARY_COPIES:
        _copy_file(root / rel_src, dst / "summaries" / dst_name, redact=False)

    (dst / "README.md").write_text(_render_traces_readme(dst), encoding="utf-8")
    _write_manifest(dst)


def build_all(root: Path, out_root: Path) -> None:
    build_space_overlay(root, out_root / "space" / "hub")
    build_reprokit_bundle(root, out_root / "hub" / "reprokit")
    build_traces_bundle(root, out_root / "hub" / "sheaf-repro-agent-traces")


def _tree_snapshot(base: Path) -> dict[str, bytes]:
    if not base.exists():
        return {}
    snap: dict[str, bytes] = {}
    for p in sorted(base.rglob("*")):
        if p.is_file():
            snap[p.relative_to(base).as_posix()] = p.read_bytes()
    return snap


def check_all(root: Path) -> list[str]:
    managed_rel_dirs = (
        Path("space/hub/data"),
        Path("space/hub/logs"),
        Path("space/hub/traces"),
        Path("hub/reprokit"),
        Path("hub/sheaf-repro-agent-traces"),
    )
    diffs: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_root = Path(tmp)
        build_all(root, tmp_root)
        for rel in managed_rel_dirs:
            expected = _tree_snapshot(tmp_root / rel)
            actual = _tree_snapshot(root / rel)
            for key in sorted(set(expected) | set(actual)):
                if key not in actual:
                    diffs.append(f"MISSING: {(rel / key).as_posix()}")
                elif key not in expected:
                    diffs.append(f"EXTRA:   {(rel / key).as_posix()}")
                elif actual[key] != expected[key]:
                    diffs.append(f"DIFFERS: {(rel / key).as_posix()}")
    return diffs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify committed bundles match a fresh build without modifying files.",
    )
    args = parser.parse_args(argv)

    if args.check:
        diffs = check_all(ROOT)
        if diffs:
            print("Hub bundle drift detected:", file=sys.stderr)
            for d in diffs:
                print(f"  {d}", file=sys.stderr)
            return 1
        print("Hub bundles match a fresh build.")
        return 0

    build_all(ROOT, ROOT)
    print(
        "Synced space/hub/{data,logs,traces}, hub/reprokit/, "
        "and hub/sheaf-repro-agent-traces/."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
