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
This Space hosts the static Next.js explainer alongside self-contained CPU replay scripts (`run_contrasts.py` for v2/v3/v3b and `run_v4_contrasts.py` for v4 working LEACE and PC-removal baselines), bundled summary JSONs and compact v4 seed-accuracy tables, pinned environment metadata, run logs (including failed runs), and run-level trace files.
Full source, pre-registrations, canonical verdict (`docs/VERDICT.md`), and per-seed artifacts live at [github.com/jerrydjin/sheaf-repro](https://github.com/jerrydjin/sheaf-repro).

## Build category

- **Open artifact:** reprokit (a CPU replay and shared reproduction harness), published at [https://huggingface.co/jerrydjin/reprokit](https://huggingface.co/jerrydjin/reprokit) (same files in this GitHub repo under `hub/reprokit/`)
- **Falsification entry:** `falsified` (scoped strictly to the paper's Table-2 headline comparison; official-code bug [identity-map LEACE] + weak baseline) — see [Verdict section](#verdict) and `docs/VERDICT.md`

## What is in this Space

| Required item | Location in this Space | Notes |
| --- | --- | --- |
| **Code** (end-to-end CPU replay scripts) | [`run_contrasts.py`](run_contrasts.py), [`run_v4_contrasts.py`](run_v4_contrasts.py) | Run `python run_contrasts.py` (v2/v3/v3b descriptive verification) and `python run_v4_contrasts.py` (v4 working-LEACE and PC-baseline recomputation from per-seed accuracy tables + rule checks). Both are CPU-only, Python 3.11 stdlib-only, no network. |
| **Environment** (pinned) | [`requirements.txt`](requirements.txt), [`PINS.md`](PINS.md) | Python 3.11 stdlib only for `run_contrasts.py` and `run_v4_contrasts.py`; upstream `CWRU-AISM/gluing-lc` pinned at `3b5f5b613c469ca54efb5a871ae8f3bf03a162d8`; recorded GPU & `uv.lock` pins listed in `PINS.md`. |
| **Results** (paper's number vs. ours) | [`data/`](data/) + tables below | Copies of `runtime/v2/summary.json`, `runtime/v2_leace/summary.json`, `runtime/v3_table2/summary.json`, `runtime/v3b_gated/summary.json`, `runtime/v4_real_leace/summary.json`, `runtime/v4_controls/summary.json`, `runtime/v4_pcbaseline/summary.json`, plus compact per-seed accuracy tables `data/v4_real_leace_seed_accuracies.json` and `data/v4_pcbaseline_seed_accuracies.json`. |
| **Logs** (incl. failed runs) | [`logs/`](logs/), [`logs/INDEX.md`](logs/INDEX.md) | Includes failed runs `logs/run_20261130T085902Z.log`, `logs/run_20261130T085939Z.log`, `logs/run_20261130T090809Z.log`, and `logs/layers_oom.json` (OOM-killed layer runs). |
| **Verdict + short reason** | [Verdict section](#verdict) | `falsified` (scoped to the Table-2 headline comparison): official-code bug (identity-map LEACE) + weak baseline; canonical wording in `docs/VERDICT.md`. |
| **Agent trace** (link) | [`traces/`](traces/) + [Agent trace section](#agent-trace) | Run-level CLI logs and commands for v3/v3b; Hub dataset link below. |

## Paper vs. ours results

All 8 of the paper's Table 2 models have been run under the pre-registered protocols (v2/v3/v3b pre-registered full-state-ZCA P2 rule, plus v4 working LEACE and label-free top-PC removal).

Computed directly by `python run_contrasts.py` from `data/v2_summary.json`, `data/v2_leace_summary.json`, `data/v3_table2_summary.json`, and `data/v3b_gated_summary.json` (10 confirmatory seeds `0–9` and 10 hold-out seeds `100–109` per model; `B3_full − M` is the historical pre-registered ZCA-rule contrast, not the standalone entry verdict). Note: copied logs/traces have absolute workspace path prefixes replaced with `[redacted-path]`.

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

### v4 gap decomposition (8-model mean across all Table 2 architectures)

Recomputed directly by `python run_v4_contrasts.py` from `data/v4_real_leace_seed_accuracies.json`, `data/v4_pcbaseline_seed_accuracies.json`, `data/v4_real_leace_summary.json`, and `data/v4_pcbaseline_summary.json` (verifies 1,066 numeric checks to `<= 1e-6` and 14 pre-registered rule checks; item-bootstrap CIs are echoed from the bundled summaries):

| Split | Contrast (8-model mean) | Estimate (pp) | Seed 95% t-CI (df=9) | Echoed item-boot 95% CI | Paired fraction of `H0 − B0` removed |
| --- | --- | ---: | --- | --- | ---: |
| Confirmatory (0–9) | `H0 − B0` (raw cosine / paper identity LEACE) | `+16.49` | `[+15.29, +17.70]` | `[+15.97, +17.02]` | `0.0%` |
| Confirmatory (0–9) | `H0 − LEACE_pair_full` (working LEACE) | `+10.15` | `[+9.22, +11.07]` | `[+9.66, +10.67]` | `38.5%` |
| Confirmatory (0–9) | `H0 − B0_rm_top1` (top-1 PC removed; primary) | `+6.69` | `[+5.51, +7.88]` | `[+6.21, +7.19]` | `59.4%` |
| Confirmatory (0–9) | `H0 − B0_rm_top2` (top-2 PCs removed; secondary) | `+5.01` | `[+3.98, +6.04]` | `[+4.51, +5.49]` | `69.6%` |
| Hold-out (100–109) | `H0 − B0` (raw cosine / paper identity LEACE) | `+16.86` | `[+15.39, +18.34]` | `[+16.31, +17.36]` | `0.0%` |
| Hold-out (100–109) | `H0 − LEACE_pair_full` (working LEACE) | `+9.90` | `[+8.85, +10.95]` | `[+9.41, +10.39]` | `41.3%` |
| Hold-out (100–109) | `H0 − B0_rm_top1` (top-1 PC removed; primary) | `+6.57` | `[+5.66, +7.49]` | `[+6.12, +7.07]` | `61.0%` |
| Hold-out (100–109) | `H0 − B0_rm_top2` (top-2 PCs removed; secondary) | `+5.06` | `[+4.17, +5.95]` | `[+4.58, +5.52]` | `70.0%` |

Architecture-level 95% Student-t CI (`df = 7`) for `H0 − B0_rm_top1`: `[+1.43, +11.96]` confirmatory and `[+1.26, +11.89]` hold-out (crosses `T = 8.55 pp`). Per-model accuracies, 6-model out-of-sample subset means (`+6.67 / +6.56 pp`), and working-LEACE sensitivity concepts (canonical/relation) are printed and verified by `python run_v4_contrasts.py`.

## Verdict

- **Verdict label:** `falsified` (scoped strictly to the paper's Table-2 headline comparison; see `docs/VERDICT.md` for full scope and known limits).
- **Problem type:** official-code bug (identity-map LEACE in the Table-2 arm) + weak baseline.
- **Canonical claim:** The paper's Table-2 LEACE arm is an identity map (an official-code bug), so its +17.1 pp headline for 20-D H0 is a margin over raw full-state cosine (observed +16.5 / +16.9 pp on confirmatory / hold-out seeds). With a working LEACE (the authors' Table-6 construction) the margin falls to +10.1 / +9.9 pp (CI excludes 17.1; concept-dependent: canonical and relation concepts would be supported under the same rule), and against a pre-registered label-free baseline that removes the top principal direction from raw cosine it falls to +6.7 / +6.6 pp over all 8 models (about 60% of the gap removed; the mechanical pre-registered label is `largely_explained` at T = 8.55 pp; H0 still beats the baseline on 6 of 8 models, loses on Llama-2-7B and ties Llama-3-8B; architecture-level 95% CI [+1.4, +12.0]).
- **Historical ZCA rule outcomes:** Per-model v2/v3/v3b labels in the bundled summaries reflect the pre-registered full-state-ZCA P2 rule (`B3_full − M`), not the standalone entry verdict; see `docs/VERDICT.md`.

## Agent trace

Hub dataset: [https://huggingface.co/datasets/jerrydjin/sheaf-repro-agent-traces](https://huggingface.co/datasets/jerrydjin/sheaf-repro-agent-traces) (published; same files in this GitHub repo under `hub/sheaf-repro-agent-traces/`).

Run-level CLI logs and commands for the v3 and v3b runs are also bundled locally in this Space under [`traces/`](traces/). The published dataset at [https://huggingface.co/datasets/jerrydjin/sheaf-repro-agent-traces](https://huggingface.co/datasets/jerrydjin/sheaf-repro-agent-traces) (same files under `hub/sheaf-repro-agent-traces/`) includes the three scrubbed cloud-agent session transcripts under `agent_sessions/` (gzip-compressed JSONL).

## Open artifact: reprokit

Hub model repo: [https://huggingface.co/jerrydjin/reprokit](https://huggingface.co/jerrydjin/reprokit) (published; same files in this GitHub repo under `hub/reprokit/`).

`reprokit` is the CPU summary replay and shared reproduction/evaluation harness (YAML pre-registered rules, vectorized + optional Rust bootstrap, activation cache, Modal spend-cap estimator, and JSONL run traces).

## Author's note

*(Empty. Jerry writes this section in his own words.)*
