---
license: mit
tags:
  - agent-traces
  - reproduction
  - neurips-2026-ml-intern-repro
---

# sheaf-repro-agent-traces

Run-level evidence bundle for the [sheaf-repro](https://github.com/jerrydjin/sheaf-repro) reproduction of Grant and Wang ([arXiv 2610.17117](https://arxiv.org/abs/2610.17117), NeurIPS 2026 ML Intern Repro hackathon).

## What is NOT included

- **Agent chat transcripts are NOT included.** This bundle is **not** a full transcript of the AI agent chat sessions. The agent sessions' own chat transcripts exist, but they are not included in this staged bundle because they have not yet been scrubbed and reviewed for publication.
- <!-- TODO(transcripts): add scrubbed agent-session transcripts after Jerry's review; the dataset card must be updated when they are added -->
- **Large per-seed runtime JSON files (hundreds of MB) are NOT copied here.** They live under `runtime/` in the GitHub repository [github.com/jerrydjin/sheaf-repro](https://github.com/jerrydjin/sheaf-repro).

## What IS included

This bundle contains run-level evidence copied deterministically by `scripts/sync_hub_bundles.py`:

- **Total data files (excluding `README.md` and `MANIFEST.json`):** 34 files (393,245 bytes).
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

During staging, `scripts/sync_hub_bundles.py` replaced absolute host and workspace path prefixes in copied logs and trace files with `[redacted-path]`. No numbers, timestamps, or error messages were altered.

## Exact file inventory

| Relative path | Size (bytes) |
| --- | ---: |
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
