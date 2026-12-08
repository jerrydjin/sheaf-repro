---
title: Sheaf Repro
emoji: 📐
colorFrom: indigo
colorTo: gray
sdk: static
app_file: index.html
pinned: false
---

# Sheaf Repro

Grant and Wang ([arXiv 2610.17117](https://arxiv.org/abs/2610.17117), Table 2) claim that a 20D sheaf H⁰ projection improves held-out CounterFact retrieval over full-dimension raw states and LEACE-preserved subspaces across eight language models (mean +17.1 pp; GPT-2 85.3% vs. 43.1%).
This Space hosts the static Next.js explainer alongside a self-contained CPU replay script (`run_contrasts.py`), bundled summary JSONs, pinned environment metadata, run logs (including failed runs), and run-level trace files.
Full source, pre-registrations, and per-seed artifacts live at [github.com/jerrydjin/sheaf-repro](https://github.com/jerrydjin/sheaf-repro).

## Build category

- **Open artifact:** reprokit (a CPU replay and shared reproduction harness), staged at `hub/reprokit/`
- **Falsification entry:** see Verdict section (TODO)

## What is in this Space

| Required item | Location in this Space | Notes |
| --- | --- | --- |
| **Code** (one end-to-end script) | [`run_contrasts.py`](run_contrasts.py) | Run `python run_contrasts.py` (CPU-only, stdlib-only, no network). Recomputes and verifies contrasts from `data/*.json` and prints descriptive numbers only. |
| **Environment** (pinned) | [`requirements.txt`](requirements.txt), [`PINS.md`](PINS.md) | Python 3.11 stdlib only for `run_contrasts.py`; upstream `CWRU-AISM/gluing-lc` pinned at `3b5f5b613c469ca54efb5a871ae8f3bf03a162d8`; recorded GPU & `uv.lock` pins listed in `PINS.md`. |
| **Results** (paper's number vs. ours) | [`data/`](data/) + table below | Copies of `runtime/v2/summary.json`, `runtime/v2_leace/summary.json`, `runtime/v3_table2/summary.json`, and `runtime/v3b_gated/summary.json`. |
| **Logs** (incl. failed runs) | [`logs/`](logs/), [`logs/INDEX.md`](logs/INDEX.md) | Includes failed runs `logs/run_20261130T085902Z.log`, `logs/run_20261130T085939Z.log`, `logs/run_20261130T090809Z.log`, and `logs/layers_oom.json` (OOM-killed layer runs). |
| **Verdict + short reason** | [Verdict section](#verdict) | TODO marker below (pending adversarial review). |
| **Agent trace** (link) | [`traces/`](traces/) + [Agent trace section](#agent-trace) | Run-level CLI logs and commands for v3/v3b; Hub dataset link below. |

## Paper vs. ours results

All 8 of the paper's Table 2 models have been run under the pre-registered protocols; see the per-model numbers below.

Computed directly by `python run_contrasts.py` from `data/v2_summary.json`, `data/v2_leace_summary.json`, `data/v3_table2_summary.json`, and `data/v3b_gated_summary.json` (10 confirmatory seeds `0–9` and 10 hold-out seeds `100–109` per model; descriptive numbers only). Note: the stored summaries contain the label fields the original run wrote, and copied logs/traces have absolute workspace path prefixes replaced with `[redacted-path]`.

| Model | Split | Full raw: paper / ours (%) | H⁰ 20D (edge 128): paper / ours (%) | LEACE-full: paper / ours (%) | Δ H⁰ − LEACE: paper / ours (pp) | B3_full ZCA (%) | B3_full − M (stored est & 95% CI pp) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GPT-2 | confirmatory | 43.1 / 44.06 | 85.3 / 86.39 | 43.1 / 44.02 | +42.2 / +42.42 | 97.69 | +11.09 [10.09, 12.12] |
| GPT-2 | holdout | 43.1 / 44.27 | 85.3 / 86.79 | 43.1 / 44.25 | +42.2 / +42.61 | 97.99 | +11.00 [9.98, 12.06] |
| Phi-2 | confirmatory | 69.1 / 69.71 | 87.1 / 84.26 | 69.1 / 69.72 | +18.0 / +14.50 | 99.17 | +14.51 [13.43, 15.57] |
| Phi-2 | holdout | 69.1 / 70.56 | 87.1 / 84.60 | 69.1 / 70.56 | +18.0 / +14.05 | 99.24 | +14.70 [13.63, 15.75] |
| Mistral-7B | confirmatory | 77.7 / 78.42 | 87.1 / 86.24 | 77.7 / 78.41 | +9.4 / +7.80 | 99.70 | +12.82 [11.81, 13.85] |
| Mistral-7B | holdout | 77.7 / 78.92 | 87.1 / 86.73 | 77.7 / 78.94 | +9.4 / +7.79 | 99.86 | +12.21 [11.27, 13.18] |
| OLMo-2-7B | confirmatory | 81.3 / 81.85 | 82.8 / 86.45 | 81.3 / 81.84 | +1.5 / +4.58 | 99.54 | +12.43 [11.47, 13.43] |
| OLMo-2-7B | holdout | 81.3 / 83.14 | 82.8 / 87.79 | 81.3 / 83.12 | +1.5 / +4.67 | 99.66 | +11.82 [10.84, 12.77] |
| Qwen-2.5-7B | confirmatory | 49.4 / 50.97 | 64.1 / 66.50 | 49.4 / 50.98 | +14.7 / +15.57 | 93.87 | +19.94 [18.63, 21.25] |
| Qwen-2.5-7B | holdout | 49.4 / 52.52 | 64.1 / 68.02 | 49.4 / 52.50 | +14.7 / +15.53 | 93.90 | +21.20 [19.86, 22.57] |
| Gemma-2-9B | confirmatory | 54.4 / 55.41 | 77.9 / 77.44 | 54.4 / 55.44 | +23.5 / +22.03 | 98.90 | +18.02 [16.85, 19.19] |
| Gemma-2-9B | holdout | 54.4 / 54.19 | 77.9 / 78.69 | 54.4 / 54.17 | +23.5 / +24.50 | 99.04 | +16.32 [15.20, 17.47] |
| Llama-2-7B | confirmatory | 68.2 / 69.33 | 80.4 / 82.16 | 68.2 / 69.33 | +12.2 / +12.79 | 99.56 | +14.95 [13.92, 16.00] |
| Llama-2-7B | holdout | 68.2 / 68.77 | 80.4 / 82.44 | 68.2 / 68.76 | +12.2 / +13.70 | 99.75 | +14.35 [13.29, 15.39] |
| Llama-3-8B | confirmatory | 72.7 / 74.02 | 88.0 / 86.28 | 72.7 / 74.04 | +15.3 / +12.24 | 99.72 | +12.03 [11.07, 12.99] |
| Llama-3-8B | holdout | 72.7 / 74.71 | 88.0 / 86.75 | 72.7 / 74.70 | +15.3 / +12.09 | 99.84 | +12.86 [11.88, 13.90] |

Additional non-Table-2 v2 models (`gpt2-medium`, `EleutherAI/pythia-160m`, `EleutherAI/pythia-410m`), matched-20D contrasts (`M - B3_20`), `M - B0` contrasts, random-init controls, seed-42 exact checks, and LEACE diagnostics are printed by `python run_contrasts.py`.

## Verdict

<!-- TODO(verdict): pending adversarial review of the real-LEACE result; do not fill without Jerry's OK -->
**Verdict: _TODO (pending review)_**

## Agent trace

Hub dataset target: [https://huggingface.co/datasets/jerrydjin/sheaf-repro-agent-traces](https://huggingface.co/datasets/jerrydjin/sheaf-repro-agent-traces) (staged in this repository under `hub/sheaf-repro-agent-traces/`, NOT YET PUBLISHED).

Run-level CLI logs and commands for the v3 and v3b runs are also bundled locally in this Space under [`traces/`](traces/). The staged dataset `hub/sheaf-repro-agent-traces/` includes the three scrubbed cloud-agent session transcripts under `agent_sessions/` (gzip-compressed JSONL), still NOT YET PUBLISHED.

## Open artifact: reprokit

Hub target: [https://huggingface.co/jerrydjin/reprokit](https://huggingface.co/jerrydjin/reprokit) (staged under `hub/reprokit/`, NOT YET PUBLISHED).

`reprokit` is the CPU summary replay and shared reproduction/evaluation harness (YAML pre-registered rules, vectorized + optional Rust bootstrap, activation cache, Modal spend-cap estimator, and JSONL run traces).

## Author's note

*(Empty. Jerry writes this section in his own words.)*
