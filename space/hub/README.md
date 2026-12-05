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

The v1 pre-registration is inconclusive. The v2 pre-registration is falsified: full-state ZCA beats the sheaf by 11.00–15.83 pp on 4/4 pre-registered models (GPT-2, GPT-2 Medium, Pythia-160M, Pythia-410M). At a matched 20D, the sheaf wins by 44.15–55.08 pp. The GPT-2 headline reproduced at 86.39 vs 44.06. B3 is ZCA, not LEACE.

Only GPT-2 of those 4 is one of the paper's 8 Table 2 architectures. A v3 pre-registration addendum then ran four more Table 2 models (Phi-2, Mistral-7B, OLMo-2-7B, Qwen-2.5-7B): full-state ZCA beats the sheaf on 4/4 on both seed splits, by 11.82–21.20 pp, and the sheaf wins at matched 20D by 35.16–54.02 pp. A v3b addendum then ran Gemma-2-9B, the one gated Table 2 model the account could open: full-state ZCA beats the sheaf on both splits (+18.02 and +16.32 pp), so 6 of the paper's 8 Table 2 models are covered and all 6 are falsified. Llama-2-7B and Llama-3-8B are gated, access was pending, and they have not been run.
