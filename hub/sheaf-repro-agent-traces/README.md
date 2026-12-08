---
license: mit
tags:
  - agent-traces
  - reproduction
  - neurips-2026-ml-intern-repro
---

# sheaf-repro-agent-traces

Run-level evidence bundle for the [sheaf-repro](https://github.com/jerrydjin/sheaf-repro) reproduction of Grant and Wang ([arXiv 2610.17117](https://arxiv.org/abs/2610.17117), NeurIPS 2026 ML Intern Repro hackathon).

## Agent session transcripts

The hackathon rules ask for the log of the AI agent session on a Hub dataset. This bundle includes the three scrubbed cloud-agent session transcripts of the Sheaf reproduction work under `agent_sessions/`, stored as gzip-compressed newline-delimited JSON (`.jsonl.gz`).

To inspect a transcript locally:

```bash
# Decompress and stream raw JSONL events
gzip -dc agent_sessions/session-01-sheaf-harness-build.jsonl.gz

# Pretty-print the first 5 events (Python stdlib, Python 3.9+)
gzip -dc agent_sessions/session-01-sheaf-harness-build.jsonl.gz | head -n 5 | python3 -m json.tool --json-lines

# Or with jq
gzip -dc agent_sessions/session-01-sheaf-harness-build.jsonl.gz | head -n 5 | jq .
```

| File | What the session did | Tool-call window (UTC) | Lines | Uncompressed bytes | Compressed bytes |
| --- | --- | --- | ---: | ---: | ---: |
| `agent_sessions/session-01-sheaf-harness-build.jsonl.gz` | Build of the Sheaf whitened-baseline harness and v2 generalization sweep | 2026-11-30 08:55 UTC to 2026-12-01 09:27 UTC | 970 | 1,210,634 | 250,142 |
| `agent_sessions/session-02-sheaf-explainer-site.jsonl.gz` | The explainer Space site | 2026-11-30 18:15 UTC to 2026-12-01 09:52 UTC | 760 | 1,122,693 | 270,366 |
| `agent_sessions/session-03-sheaf-code-import-and-v3.jsonl.gz` | Import of the Sheaf code into the public repo, reprokit, v3/v3b Table 2 bundle PRs, and pre-submission fixes | 2026-12-01 09:34 UTC to 2026-12-05 23:13 UTC | 1,385 | 1,872,094 | 416,020 |
| **Total** | 3 cloud-agent sessions | — | **3,115** | **4,205,421** | **936,528** |

Event breakdown by role (verified from the decompressed JSONL files):

- `agent_sessions/session-01-sheaf-harness-build.jsonl.gz` (970 lines): 5 user, 242 assistant thinking, 23 assistant text, 350 assistant tool-call msgs, 350 tool results.
- `agent_sessions/session-02-sheaf-explainer-site.jsonl.gz` (760 lines): 5 user, 152 assistant thinking, 11 assistant text, 296 assistant tool-call msgs, 296 tool results.
- `agent_sessions/session-03-sheaf-code-import-and-v3.jsonl.gz` (1,385 lines): 36 user (many are GitHub/Vercel CI notifications), 304 assistant thinking, 51 assistant text, 497 assistant tool-call msgs, 497 tool results.

### Format

Each `.jsonl.gz` file decompresses to newline-delimited JSON where each line is one event object with `role` in `{"user", "assistant", "tool"}`:

- `user` events hold `text` (user prompts and CI notifications).
- `assistant` events hold one of `thinking`, `text`, or `tool_calls`.
- `tool` events hold `tool_call_id`, `tool_name`, optional `tool_args` and `tool_result`, and millisecond timestamps (`started_at_ms`, `completed_at_ms`, `duration_ms`).

### Scrub method

Before staging, the three raw cloud-agent exports were scrubbed outside the repository in two scripted passes. `scripts/sync_hub_bundles.py` copies the resulting `.jsonl.gz` files byte-for-byte with no further modification:

1. **Pass 1 (regex replacements):** replaced email addresses with `[email]` (non-email technical tokens such as Python decorator line-joins, npm/semver package versions, systemd unit names, and Go module version specifiers were left alone), local home directory paths with `[home]`, agent store paths with `[store-path]`, Notion page URLs with `[notion-url]`, internal agent names with `[agent]`, an unrelated project name with `[unrelated-project]`, and unrelated internal app names (prefixed `ii-`, `inkling-`, `interp-`, `pivot-`) with `[unrelated-app]`.
2. **Pass 2 (targeted redactions):** inside the Notion "HF Repro Hackathon: Project Hub" page fetched in session 1, redacted section "B. Backup: Leela steering" (a different paper), 4 of the 5 rows of the paper-shortlist table plus its recommendation line (other candidate papers; the Sheaf row is kept), 2 decision-log rows about an unrelated project, and the Notion parent-path breadcrumb (`[redacted-parent-path]`). In session 2, redacted a listing of unrelated canvas files from the agent store and 3 unrelated canvas metadata reads (`[redacted: ...]`).

Nothing else was changed: the agent's reasoning, tool calls, and tool results are otherwise intact.

### What was removed or redacted

All replacement and redaction markers remain visible in the JSONL files. Marker occurrences counted in the three decompressed transcripts (the same original string can occur in both a tool call and its result, or be escaped in nested JSON):

- **Pass 1 replacement marker occurrences:**
  - `[store-path]` (agent store paths): 249
  - `[home]` (local home directory paths): 145
  - `[agent]` (internal agent names): 93
  - `[email]` (email addresses): 42
  - `[notion-url]` (Notion page URLs): 8
  - `[unrelated-project]` (unrelated project name): 4
  - `[unrelated-app]` (unrelated internal app names (`ii-`, `inkling-`, `interp-`, `pivot-`)): 4
- **Pass 2 targeted redaction marker occurrences (9 total):**
  - `[redacted-parent-path]`: 1
  - `[redacted: 2 decision-log rows about an unrelated project]`: 1
  - `[redacted: 4 rows of the paper shortlist and the recommendation line, other candidate papers]`: 1
  - `[redacted: 9 unrelated canvas files listed from the agent store]`: 1
  - `[redacted: metadata of an unrelated canvas stored in the agent store]`: 3
  - `[redacted: recommendation about other candidate papers]`: 1
  - `[redacted: section "B. Backup: Leela steering" of the Notion project hub, a different paper]`: 1

Notes on retained text: some mentions of "Leela" remain where they are part of the Sheaf session's own instructions (for example, "Modal is reserved for the Leela prize entry"), in the Notion project-hub status/decision-log/links text fetched in session 1, and in `reprokit` install notes. The paper authors' public names also remain.

### Limits

- These transcripts cover the cloud-agent sessions only. Sessions of other agents or tools that also worked on Sheaf (local executor runs, review sessions) are not included.
- Session 1 (its opening prompt and the fetched Notion project-hub page) keeps a few short mentions of other candidate papers (Master Key, Thinking Tokens, Internal Monologue) inside decision-log rows and a 'reserve only' constraint; the larger Leela backup section and the shortlist rows were redacted.
- The transcripts contain the verdict labels the agents wrote at the time; those are the agents' words and do not change the Verdict section of this card.

## What is NOT included

- **Large per-seed runtime JSON files (~159 MB) are NOT copied here.** They live under `runtime/` in the GitHub repository [github.com/jerrydjin/sheaf-repro](https://github.com/jerrydjin/sheaf-repro).

## What IS included

This bundle contains run-level evidence and scrubbed agent session transcripts copied deterministically by `scripts/sync_hub_bundles.py`:

- **Total data files (excluding `README.md` and `MANIFEST.json`):** 37 files (1,329,773 bytes).
- `agent_sessions/`: 3 scrubbed cloud-agent session transcripts (`*.jsonl.gz`, 3,115 JSONL events, 936,528 compressed bytes / 4,205,421 uncompressed bytes).
- `prereg/`: 4 pre-registration documents (`PREREGISTRATION.md`, `PREREG_v2.md`, `PREREG_v3_table2.md`, `PREREG_v3b_gated.md`).
- `traces/`: 11 files from `traces/v3_table2/` and `traces/v3b_gated/` (including `cli_logs/`, `commands.txt`, and `README.md`).
- `logs/`: 15 files from `logs/*.log`, `runtime/v2/run_v2.log`, `runtime/v2_leace/modal_run.log`, and `runtime/v2/layers_oom.json`.
- `summaries/`: 4 summary JSONs (`v2_summary.json`, `v2_leace_summary.json`, `v3_table2_summary.json`, `v3b_gated_summary.json`). Note: the stored summaries contain the label fields the original run wrote.
- `MANIFEST.json`: relative path, byte size, and SHA-256 digest of every file in this bundle except `MANIFEST.json`.

## Failed-run files included

- `logs/run_20261130T085902Z.log`: failed seed 0 (`AttributeError` calling `.numpy()` on a NumPy array).
- `logs/run_20261130T085939Z.log`: failed seed 0 (same `AttributeError` before fix).
- `logs/run_20261130T090809Z.log`: failed seeds 0–4 (`UnboundLocalError` for `model` in random-weights encoding).
- `logs/layers_oom.json`: three OOM-killed layer-phase attempts recorded before fixing prompt-map array concatenation.
- `traces/v3_table2/cli_logs/full.log`: first v3 full launch, stopped after 7B models hit torch CPU `linalg.eigh` float32 error at hidden size >= 3584.
- `traces/v3_table2/cli_logs/fp32.log`: local client interrupted after 6 seeds of the Phi-2 fp32 sensitivity check (resumed in `traces/v3_table2/cli_logs/fp32_resume.log`).
- `traces/v3b_gated/cli_logs/gated.log`: first v3b launch where Llama-2-7B and Llama-3-8B returned HTTP 403 while gated licences were pending (later run in `traces/v3b_gated/cli_logs/gated_llamas.log`).

## Redaction

During staging, `scripts/sync_hub_bundles.py` replaced absolute host and workspace path prefixes in copied `logs/` and `traces/` files with `[redacted-path]` without altering numbers, timestamps, or error messages. Files in `agent_sessions/` were scrubbed in two passes prior to staging (see *Scrub method* above) and copied byte-for-byte.

## Exact file inventory

| Relative path | Size (bytes) |
| --- | ---: |
| `agent_sessions/session-01-sheaf-harness-build.jsonl.gz` | 250142 |
| `agent_sessions/session-02-sheaf-explainer-site.jsonl.gz` | 270366 |
| `agent_sessions/session-03-sheaf-code-import-and-v3.jsonl.gz` | 416020 |
| `prereg/PREREGISTRATION.md` | 493 |
| `prereg/PREREG_v2.md` | 7454 |
| `prereg/PREREG_v3_table2.md` | 7721 |
| `prereg/PREREG_v3b_gated.md` | 7562 |
| `traces/v3_table2/README.md` | 1886 |
| `traces/v3_table2/cli_logs/fp32.log` | 3135 |
| `traces/v3_table2/cli_logs/fp32_resume.log` | 1499 |
| `traces/v3_table2/cli_logs/full.log` | 41899 |
| `traces/v3_table2/cli_logs/full2.log` | 21658 |
| `traces/v3_table2/cli_logs/parity.log` | 1966 |
| `traces/v3_table2/commands.txt` | 812 |
| `traces/v3b_gated/README.md` | 3365 |
| `traces/v3b_gated/cli_logs/gated.log` | 7401 |
| `traces/v3b_gated/cli_logs/gated_llamas.log` | 15789 |
| `traces/v3b_gated/commands.txt` | 1104 |
| `logs/exploratory_suite.log` | 6624 |
| `logs/full_run_cpu.log` | 1164 |
| `logs/layer_curve_rerun.log` | 437 |
| `logs/layers_oom.json` | 815 |
| `logs/leakage_rerun_seed0.log` | 576 |
| `logs/modal_run.log` | 29994 |
| `logs/random_weights_run.log` | 275 |
| `logs/run_20261130T085902Z.log` | 866 |
| `logs/run_20261130T085939Z.log` | 851 |
| `logs/run_20261130T090008Z.log` | 1777 |
| `logs/run_20261130T090037Z.log` | 8784 |
| `logs/run_20261130T090809Z.log` | 4207 |
| `logs/run_20261130T091420Z.log` | 10476 |
| `logs/run_20261130T091953Z.log` | 2166 |
| `logs/run_v2.log` | 7525 |
| `summaries/v2_leace_summary.json` | 40124 |
| `summaries/v2_summary.json` | 23599 |
| `summaries/v3_table2_summary.json` | 74828 |
| `summaries/v3b_gated_summary.json` | 54413 |

## Verdict

<!-- TODO(verdict): pending adversarial review of the real-LEACE result; do not fill without Jerry's OK -->
**Verdict: _TODO (pending review)_**

## Author's note

*(Empty. Jerry writes this section in his own words.)*
