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
import gzip
import hashlib
import json
import re
import shutil
import sys
import tempfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SUMMARY_COPIES: tuple[tuple[str, str], ...] = (
    ("runtime/v2/summary.json", "v2_summary.json"),
    ("runtime/v2_leace/summary.json", "v2_leace_summary.json"),
    ("runtime/v3_table2/summary.json", "v3_table2_summary.json"),
    ("runtime/v3b_gated/summary.json", "v3b_gated_summary.json"),
    ("runtime/v4_real_leace/summary.json", "v4_real_leace_summary.json"),
    ("runtime/v4_controls/summary.json", "v4_controls_summary.json"),
    ("runtime/v4_pcbaseline/summary.json", "v4_pcbaseline_summary.json"),
)

V4_SEED_ACCURACY_TABLES: tuple[tuple[str, str], ...] = (
    ("runtime/v4_real_leace", "v4_real_leace_seed_accuracies.json"),
    ("runtime/v4_pcbaseline", "v4_pcbaseline_seed_accuracies.json"),
)

V4_MODEL_ORDER: tuple[str, ...] = (
    "gpt2",
    "microsoft/phi-2",
    "mistralai/Mistral-7B-v0.1",
    "allenai/OLMo-2-1124-7B",
    "Qwen/Qwen2.5-7B",
    "google/gemma-2-9b",
    "meta-llama/Llama-2-7b-hf",
    "meta-llama/Meta-Llama-3-8B",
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
    "docs/PREREG_v4_real_leace.md",
    "docs/PREREG_v4_controls.md",
    "docs/PREREG_v4_pcbaseline.md",
)

DOC_FILES: tuple[str, ...] = (
    "docs/VERDICT.md",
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
    "runtime/v4_real_leace/summary.json",
    "runtime/v4_pcbaseline/summary.json",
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

AGENT_SESSION_DESCRIPTIONS: dict[str, str] = {
    "session-01-sheaf-harness-build.jsonl.gz": (
        "Build of the Sheaf whitened-baseline harness and v2 generalization sweep"
    ),
    "session-02-sheaf-explainer-site.jsonl.gz": "The explainer Space site",
    "session-03-sheaf-code-import-and-v3.jsonl.gz": (
        "Import of the Sheaf code into the public repo, reprokit, v3/v3b Table 2 bundle PRs, "
        "and pre-submission fixes"
    ),
}

_PASS1_SCRUB_MARKERS: tuple[tuple[str, str], ...] = (
    ("[store-path]", "agent store paths"),
    ("[home]", "local home directory paths"),
    ("[agent]", "internal agent names"),
    ("[email]", "email addresses"),
    ("[notion-url]", "Notion page URLs"),
    ("[unrelated-project]", "unrelated project name"),
    ("[unrelated-app]", "unrelated internal app names (`ii-`, `inkling-`, `interp-`, `pivot-`)"),
)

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


def _build_agent_sessions_dir(root: Path, dst: Path) -> None:
    """Binary-copy pre-scrubbed agent session transcripts without modifying bytes."""
    src_dir = root / "traces" / "agent_sessions"
    dst.mkdir(parents=True, exist_ok=True)
    for src in sorted(src_dir.glob("*.jsonl.gz")):
        _copy_file(src, dst / src.name, redact=False)


def _inspect_agent_sessions(sessions_dir: Path) -> tuple[list[dict[str, object]], Counter[str]]:
    """Inspect gzip JSONL transcripts to compute verified counts and byte sizes."""
    rows: list[dict[str, object]] = []
    marker_counts: Counter[str] = Counter()
    pass2_re = re.compile(r"\[redacted(?:-parent-path|:[^\]]*)\]")

    for path in sorted(sessions_dir.glob("*.jsonl.gz")):
        comp_bytes = path.stat().st_size
        raw_bytes = gzip.decompress(path.read_bytes())
        uncomp_bytes = len(raw_bytes)
        text = raw_bytes.decode("utf-8")
        lines = text.splitlines()

        roles: Counter[str] = Counter()
        asst_kinds: Counter[str] = Counter()
        start_ms: list[int] = []
        end_ms: list[int] = []

        for line in lines:
            event = json.loads(line)
            role = event.get("role", "")
            roles[role] += 1
            if role == "assistant":
                for kind in ("thinking", "text", "tool_calls"):
                    if event.get(kind):
                        asst_kinds[kind] += 1
            if event.get("started_at_ms"):
                start_ms.append(int(event["started_at_ms"]))
            if event.get("completed_at_ms"):
                end_ms.append(int(event["completed_at_ms"]))

        for marker, _ in _PASS1_SCRUB_MARKERS:
            marker_counts[marker] += text.count(marker)
        for match in pass2_re.findall(text):
            marker_counts[match.replace('\\"', '"')] += 1

        if start_ms and end_ms:
            t_start = datetime.fromtimestamp(min(start_ms) / 1000, tz=UTC).strftime(
                "%Y-%m-%d %H:%M UTC"
            )
            t_end = datetime.fromtimestamp(max(end_ms) / 1000, tz=UTC).strftime(
                "%Y-%m-%d %H:%M UTC"
            )
            window = f"{t_start} to {t_end}"
        else:
            window = "n/a"

        rows.append(
            {
                "name": path.name,
                "desc": AGENT_SESSION_DESCRIPTIONS.get(path.name, "Agent session transcript"),
                "window": window,
                "lines": len(lines),
                "uncomp_bytes": uncomp_bytes,
                "comp_bytes": comp_bytes,
                "user": roles["user"],
                "thinking": asst_kinds["thinking"],
                "text": asst_kinds["text"],
                "tool_calls": asst_kinds["tool_calls"],
                "tool": roles["tool"],
            }
        )
    return rows, marker_counts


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

> **Note on bundled summaries:** This staging repo bundles the small summary JSON
> files under `runtime/` because `experiments/sheaf/config.yaml`, `reprokit run sheaf`,
> and `tests/test_sheaf_adapters.py` require them at run time (plus the v4 working-LEACE
> and PC-baseline summaries and `VERDICT.md`). The v2/v3/v3b summaries record historical
> **pre-registered full-state-ZCA P2 rule** outcomes; the repository-wide entry verdict
> (`falsified`, scoped strictly to the paper's Table-2 headline comparison; official-code
> bug [identity-map LEACE] + weak baseline) lives in `VERDICT.md` (`docs/VERDICT.md` in
> the main repository). Large per-seed runtime JSON files (hundreds of MB) are not copied
> here and live under `runtime/` in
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
    categories = ("agent_sessions", "docs", "prereg", "traces", "logs", "summaries")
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

    session_rows, marker_counts = _inspect_agent_sessions(bundle_root / "agent_sessions")
    sess_total_lines = sum(int(r["lines"]) for r in session_rows)
    sess_total_uncomp = sum(int(r["uncomp_bytes"]) for r in session_rows)
    sess_total_comp = sum(int(r["comp_bytes"]) for r in session_rows)

    pass2_markers = sorted(
        (m, c)
        for m, c in marker_counts.items()
        if m.startswith("[redacted")
    )
    pass2_total = sum(c for _, c in pass2_markers)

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
        "## Agent session transcripts",
        "",
        "The hackathon rules ask for the log of the AI agent session on a Hub dataset. This "
        "bundle includes the three scrubbed cloud-agent session transcripts of the Sheaf "
        "reproduction work under `agent_sessions/`, stored as gzip-compressed newline-delimited "
        "JSON (`.jsonl.gz`).",
        "",
        "To inspect a transcript locally:",
        "",
        "```bash",
        "# Decompress and stream raw JSONL events",
        "gzip -dc agent_sessions/session-01-sheaf-harness-build.jsonl.gz",
        "",
        "# Pretty-print the first 5 events (Python stdlib, Python 3.9+)",
        "gzip -dc agent_sessions/session-01-sheaf-harness-build.jsonl.gz "
        "| head -n 5 | python3 -m json.tool --json-lines",
        "",
        "# Or with jq",
        "gzip -dc agent_sessions/session-01-sheaf-harness-build.jsonl.gz | head -n 5 | jq .",
        "```",
        "",
        "| File | What the session did | Tool-call window (UTC) | Lines | "
        "Uncompressed bytes | Compressed bytes |",
        "| --- | --- | --- | ---: | ---: | ---: |",
    ]
    for r in session_rows:
        lines.append(
            f"| `agent_sessions/{r['name']}` | {r['desc']} | {r['window']} | "
            f"{int(r['lines']):,} | {int(r['uncomp_bytes']):,} | {int(r['comp_bytes']):,} |"
        )
    lines.extend(
        [
            f"| **Total** | {len(session_rows)} cloud-agent sessions | — | "
            f"**{sess_total_lines:,}** | **{sess_total_uncomp:,}** | **{sess_total_comp:,}** |",
            "",
            "Event breakdown by role (verified from the decompressed JSONL files):",
            "",
        ]
    )
    for r in session_rows:
        extra_note = (
            " (many are GitHub/Vercel CI notifications)"
            if r["name"] == "session-03-sheaf-code-import-and-v3.jsonl.gz"
            else ""
        )
        lines.append(
            f"- `agent_sessions/{r['name']}` ({int(r['lines']):,} lines): "
            f"{r['user']} user{extra_note}, {r['thinking']} assistant thinking, "
            f"{r['text']} assistant text, {r['tool_calls']} assistant tool-call msgs, "
            f"{r['tool']} tool results."
        )

    lines.extend(
        [
            "",
            "### Format",
            "",
            "Each `.jsonl.gz` file decompresses to newline-delimited JSON where each line is one "
            "event object with `role` in `{\"user\", \"assistant\", \"tool\"}`:",
            "",
            "- `user` events hold `text` (user prompts and CI notifications).",
            "- `assistant` events hold one of `thinking`, `text`, or `tool_calls`.",
            "- `tool` events hold `tool_call_id`, `tool_name`, optional `tool_args` and "
            "`tool_result`, and millisecond timestamps (`started_at_ms`, `completed_at_ms`, "
            "`duration_ms`).",
            "",
            "### Scrub method",
            "",
            "Before staging, the three raw cloud-agent exports were scrubbed outside the "
            "repository in two scripted passes. `scripts/sync_hub_bundles.py` copies the "
            "resulting `.jsonl.gz` files byte-for-byte with no further modification:",
            "",
            "1. **Pass 1 (regex replacements):** replaced email addresses with `[email]` "
            "(non-email technical tokens such as Python decorator line-joins, npm/semver package "
            "versions, systemd unit names, and Go module version specifiers were left alone), "
            "local home directory paths with `[home]`, agent store paths with `[store-path]`, "
            "Notion page URLs with `[notion-url]`, internal agent names with `[agent]`, an "
            "unrelated project name with `[unrelated-project]`, and unrelated internal app names "
            "(prefixed `ii-`, `inkling-`, `interp-`, `pivot-`) with `[unrelated-app]`.",
            "2. **Pass 2 (targeted redactions):** inside the Notion \"HF Repro Hackathon: "
            "Project Hub\" page fetched in session 1, redacted section \"B. Backup: Leela "
            "steering\" (a different paper), 4 of the 5 rows of the paper-shortlist table plus "
            "its recommendation line (other candidate papers; the Sheaf row is kept), 2 "
            "decision-log rows about an unrelated project, and the Notion parent-path breadcrumb "
            "(`[redacted-parent-path]`). In session 2, redacted a listing of unrelated canvas "
            "files from the agent store and 3 unrelated canvas metadata reads (`[redacted: ...]`).",
            "",
            "Nothing else was changed: the agent's reasoning, tool calls, and tool results are "
            "otherwise intact.",
            "",
            "### What was removed or redacted",
            "",
            "All replacement and redaction markers remain visible in the JSONL files. "
            "Marker occurrences counted in the three decompressed transcripts (the same "
            "original string can occur in both a tool call and its result, or be escaped "
            "in nested JSON):",
            "",
            "- **Pass 1 replacement marker occurrences:**",
        ]
    )
    for marker, desc in _PASS1_SCRUB_MARKERS:
        count = marker_counts[marker]
        if count:
            lines.append(f"  - `{marker}` ({desc}): {count}")

    lines.append(f"- **Pass 2 targeted redaction marker occurrences ({pass2_total} total):**")
    for marker, count in pass2_markers:
        lines.append(f"  - `{marker}`: {count}")

    lines.extend(
        [
            "",
            "Notes on retained text: some mentions of \"Leela\" remain where they are part of "
            "the Sheaf session's own instructions (for example, \"Modal is reserved for the "
            "Leela prize entry\"), in the Notion project-hub status/decision-log/links text "
            "fetched in session 1, and in `reprokit` install notes. The paper authors' public "
            "names also remain.",
            "",
            "### Limits",
            "",
            "- These transcripts cover the cloud-agent sessions only. Sessions of other agents "
            "or tools that also worked on Sheaf (local executor runs, review sessions) are not "
            "included.",
            "- Session 1 (its opening prompt and the fetched Notion project-hub page) keeps a "
            "few short mentions of other candidate papers (Master Key, Thinking Tokens, "
            "Internal Monologue) inside decision-log rows and a 'reserve only' constraint; "
            "the larger Leela backup section and the shortlist rows were redacted.",
            "- The transcripts contain the verdict labels the agents wrote at the time; those "
            "are the agents' words and do not change the Verdict section of this card.",
            "",
            "## What is NOT included",
            "",
            "- **Large per-seed runtime JSON files (~159 MB) are NOT copied here.** They "
            "live under `runtime/` in the GitHub repository "
            "[github.com/jerrydjin/sheaf-repro](https://github.com/jerrydjin/sheaf-repro).",
            "",
            "## What IS included",
            "",
            "This bundle contains run-level evidence and scrubbed agent session transcripts "
            "copied deterministically by `scripts/sync_hub_bundles.py`:",
            "",
            f"- **Total data files (excluding `README.md` and `MANIFEST.json`):** {total_files} "
            f"files ({total_bytes:,} bytes).",
            f"- `agent_sessions/`: {len(by_cat['agent_sessions'])} scrubbed cloud-agent session "
            f"transcripts (`*.jsonl.gz`, {sess_total_lines:,} JSONL events, "
            f"{sess_total_comp:,} compressed bytes / {sess_total_uncomp:,} uncompressed bytes).",
            f"- `docs/`: {len(by_cat['docs'])} canonical verdict reference (`VERDICT.md`).",
            f"- `prereg/`: {len(by_cat['prereg'])} pre-registration documents "
            "("
            + ", ".join(f"`{Path(rel).name}`" for rel, _ in by_cat["prereg"])
            + ").",
            f"- `traces/`: {len(by_cat['traces'])} files from `traces/v3_table2/` and "
            "`traces/v3b_gated/` (including `cli_logs/`, `commands.txt`, and `README.md`).",
            f"- `logs/`: {len(by_cat['logs'])} files from `logs/*.log`, `runtime/v2/run_v2.log`, "
            "`runtime/v2_leace/modal_run.log`, and `runtime/v2/layers_oom.json`.",
            f"- `summaries/`: {len(by_cat['summaries'])} summary JSONs "
            "("
            + ", ".join(f"`{Path(rel).name}`" for rel, _ in by_cat["summaries"])
            + "). Note: the v2/v3/v3b summaries record historical pre-registered full-state-ZCA "
            "P2 rule outcomes; see `docs/VERDICT.md` for the canonical entry verdict.",
            "- `MANIFEST.json`: relative path, byte size, and SHA-256 digest of every file in "
            "this bundle except `MANIFEST.json`.",
            "",
            "## Failed-run files included",
            "",
            "- `logs/run_20261130T085902Z.log`: failed seed 0 (`AttributeError` calling "
            "`.numpy()` on a NumPy array).",
            "- `logs/run_20261130T085939Z.log`: failed seed 0 (same `AttributeError` before fix).",
            "- `logs/run_20261130T090809Z.log`: failed seeds 0–4 (`UnboundLocalError` for "
            "`model` in random-weights encoding).",
            "- `logs/layers_oom.json`: three OOM-killed layer-phase attempts recorded before "
            "fixing prompt-map array concatenation.",
            "- `traces/v3_table2/cli_logs/full.log`: first v3 full launch, stopped after 7B "
            "models hit torch CPU `linalg.eigh` float32 error at hidden size >= 3584.",
            "- `traces/v3_table2/cli_logs/fp32.log`: local client interrupted after 6 seeds of "
            "the Phi-2 fp32 sensitivity check (resumed in "
            "`traces/v3_table2/cli_logs/fp32_resume.log`).",
            "- `traces/v3b_gated/cli_logs/gated.log`: first v3b launch where Llama-2-7B and "
            "Llama-3-8B returned HTTP 403 while gated licences were pending (later run in "
            "`traces/v3b_gated/cli_logs/gated_llamas.log`).",
            "",
            "## Redaction",
            "",
            "During staging, `scripts/sync_hub_bundles.py` replaced absolute host and workspace "
            "path prefixes in copied `logs/` and `traces/` files with `[redacted-path]` without "
            "altering numbers, timestamps, or error messages. Files in `agent_sessions/` were "
            "scrubbed in two passes prior to staging (see *Scrub method* above) and copied "
            "byte-for-byte.",
            "",
            "## Exact file inventory",
            "",
            "| Relative path | Size (bytes) |",
            "| --- | ---: |",
        ]
    )
    for cat in categories:
        for rel, sz in by_cat[cat]:
            lines.append(f"| `{rel}` | {sz} |")

    lines.extend(
        [
            "",
            "## Verdict",
            "",
            "- **Verdict label:** `falsified` (scoped strictly to the paper's Table-2 headline "
            "comparison; see `docs/VERDICT.md`).",
            "- **Problem type:** official-code bug (identity-map LEACE in the Table-2 arm) + "
            "weak baseline.",
            "- **Canonical claim:** The paper's Table-2 LEACE arm is an identity map (an "
            "official-code bug), so its +17.1 pp headline for 20-D H0 is a margin over raw "
            "full-state cosine (observed +16.5 / +16.9 pp on confirmatory / hold-out seeds). "
            "With a working LEACE (the authors' Table-6 construction) the margin falls to "
            "+10.1 / +9.9 pp (CI excludes 17.1; concept-dependent: canonical and relation "
            "concepts would be supported under the same rule), and against a pre-registered "
            "label-free baseline that removes the top principal direction from raw cosine it "
            "falls to +6.7 / +6.6 pp over all 8 models (about 60% of the gap removed; the "
            "mechanical pre-registered label is `largely_explained` at T = 8.55 pp; H0 still "
            "beats the baseline on 6 of 8 models, loses on Llama-2-7B and ties Llama-3-8B; "
            "architecture-level 95% CI [+1.4, +12.0]).",
            "- **Historical rule outputs:** Per-model v2/v3/v3b labels in `summaries/` are "
            "pre-registered full-state-ZCA P2 rule outcomes, not standalone entry verdicts; "
            "canonical scope and known limits live in `docs/VERDICT.md`.",
            "",
            "## Author's note",
            "",
            "*(Empty. Jerry writes this section in his own words.)*",
            "",
        ]
    )
    return "\n".join(lines)


def _build_v4_seed_accuracy_table(
    runtime_dir: Path,
) -> dict[str, dict[str, dict[str, dict[str, float]]]]:
    """Build a compact deterministic model -> split -> seed -> arm -> accuracy table."""
    raw_by_model: dict[str, dict[str, dict[int, dict[str, float]]]] = {}
    for split in ("confirmatory", "holdout"):
        split_dir = runtime_dir / split
        if not split_dir.is_dir():
            raise FileNotFoundError(f"Missing v4 split directory: {split_dir}")
        for path in sorted(split_dir.glob("*.json")):
            row = json.loads(path.read_text(encoding="utf-8"))
            model = str(row["model"])
            seed = int(row["seed"])
            arms = {str(arm): float(val) for arm, val in sorted(row["accuracies"].items())}
            raw_by_model.setdefault(model, {}).setdefault(split, {})[seed] = arms

    order_rank = {m: idx for idx, m in enumerate(V4_MODEL_ORDER)}
    ordered_models = sorted(raw_by_model, key=lambda m: (order_rank.get(m, len(V4_MODEL_ORDER)), m))
    out: dict[str, dict[str, dict[str, dict[str, float]]]] = {}
    for model in ordered_models:
        out[model] = {}
        for split in ("confirmatory", "holdout"):
            seeds_map = raw_by_model[model].get(split, {})
            out[model][split] = {str(seed): seeds_map[seed] for seed in sorted(seeds_map)}
    return out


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
    for rel_dir, dst_name in V4_SEED_ACCURACY_TABLES:
        table = _build_v4_seed_accuracy_table(root / rel_dir)
        payload = json.dumps(table, indent=2) + "\n"
        if len(payload.encode("utf-8")) > 300_000:
            raise ValueError(f"{dst_name} exceeds 300 KB limit ({len(payload)} bytes)")
        (data_dir / dst_name).write_text(payload, encoding="utf-8")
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
    _copy_file(root / "docs" / "VERDICT.md", dst / "VERDICT.md")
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

    _build_agent_sessions_dir(root, dst / "agent_sessions")
    for rel in DOC_FILES:
        src = root / rel
        _copy_file(src, dst / "docs" / src.name, redact=False)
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
