# sheaf-repro

# Sheaf whitening falsification harness

Reproduction and **whitened full-state falsification** for [Sheaf-Theoretic Decomposition of Transformer Representations](https://arxiv.org/abs/2610.17117) (NeurIPS 2026 ML Intern Repro hackathon).

**Targets:** Best falsification, explainer Space (notes only here), open artifact (this repo).

## Upstream (pinned)

| Field | Value |
| --- | --- |
| Repository | [CWRU-AISM/gluing-lc](https://github.com/CWRU-AISM/gluing-lc) |
| Commit | `3b5f5b613c469ca54efb5a871ae8f3bf03a162d8` |
| Vendored copy | `vendor/gluing-lc/` |
| Paper Table 2 | `PYTHONPATH=experiments:. python vendor/gluing-lc/experiments/retrieval.py leace --model gpt2` |

## Quick start

```bash
pip install -r requirements.txt
pytest -q
python scripts/run_whitening_harness.py --model gpt2          # full 5-seed protocol (GPU)
python scripts/run_whitening_harness.py --smoke               # CPU-friendly smoke
```

## Protocol

Pre-registered arms **M**, **B0–B3**, seeds **0–4**, 1000-bootstrap 95% CIs, McNemar **M vs B3**, fixed verdict lines — see `docs/PREREGISTRATION.md` and `docs/space_explainer.md`.

v2 confirmatory rule (committed before the v2 runs): `docs/PREREG_v2.md`. Judge-facing result: `docs/FALSIFICATION.md`.

```bash
python3 scripts/run_v2.py --phase positive
python3 scripts/run_v2.py --phase confirmatory
python3 scripts/run_v2.py --phase random
python3 scripts/run_v2.py --phase holdout
python3 scripts/run_v2.py --phase layers --models gpt2
python3 scripts/aggregate_v2.py
```

Free GPU runbook: `docs/KAGGLE_COLAB.md`. Trace layout for Hub: `docs/trace_layout.md`.

## Layout

| Path | Purpose |
| --- | --- |
| `harness/` | Arms, stats, verdict, per-seed runner |
| `scripts/run_whitening_harness.py` | End-to-end entrypoint |
| `runtime/results/` | JSON summaries |
| `logs/` | Run logs (success + failure) |
| `docs/space_explainer.md` | Draft copy for public Space |
| `space/` | Static Next.js explainer (the Hub Space); `space/hub/README.md` is the Space card |

## Scope

The v2 pre-registration ran 4 models: `gpt2`, `gpt2-medium`, `EleutherAI/pythia-160m` and `EleutherAI/pythia-410m`. Only GPT-2 is one of the paper's 8 Table 2 architectures; the other three are smaller models the paper does not report. The other 7 Table 2 models (Mistral-7B, OLMo-2-7B, Phi-2, Qwen-2.5-7B, Gemma-2-9B, Llama-2-7B, Llama-3-8B) have not been run yet. Results here say nothing about them until they are; this section will be updated if those runs land.

## Claim (row 883)

GPT-2: sheaf \(H^0\) 20D **85.3%** vs full state **43.1%** (hard same-relation CounterFact, \(n_{\text{test}}=150\)).