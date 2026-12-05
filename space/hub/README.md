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

A static explainer for the reproduction of Grant and Wang, [arXiv 2610.17117](https://arxiv.org/abs/2610.17117), for the HF NeurIPS 2026 ML Intern Reproduction Hackathon.

Source and results: [github.com/jerrydjin/sheaf-repro](https://github.com/jerrydjin/sheaf-repro).

Headline numbers reproduce; the attribution does not — the gain is explained by whitening against a no-op baseline.

Problem type: official-code bug. `experiments/utils/leace.py` lines 17–19 at commit `3b5f5b6` label z=0 as a permutation of the z=1 rows, so the eraser is the identity. GPT-2 LEACE-full is 44.03 against the paper's 43.1.

The paper's mean is +17.1 pp. Ours, authors'-edge sheaf minus raw on the eight Table 2 models, is 16.48 pp. Full ZCA beats the sheaf by 11.00–21.20 pp. At matched 20D the sheaf beats ZCA by 35.16–55.08 pp. The largest gap versus a Table 2 cell is 4.99 pp.

## Disclosure

v1’s pre-registration and the first results share commit `e44da0e`. The v2 pre-registration (`e538e90`) landed just after the exploratory sweep `6c11c90`. The v3 and v3b pre-run commits (`99407f9`, `4b04eb0`) are on the feature branches, not on `main`; the main squashes (`4dbccdb`, `871a295`) also contain the results. Weights are fp16. A 4-bit paper setting was not run. The hold-out reuses the CounterFact loader and the same fact pool. Full ZCA saturates with random weights on the four v2 architectures. Seed 42 is a single-seed check in v3 and v3b.

## Author's note

Left blank for Jerry to write in his own words.
