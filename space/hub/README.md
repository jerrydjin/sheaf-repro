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

Scope: only GPT-2 of those 4 is one of the paper's 8 Table 2 architectures. The other 7 Table 2 models (Mistral-7B, OLMo-2-7B, Phi-2, Qwen-2.5-7B, Gemma-2-9B, Llama-2-7B, Llama-3-8B) have not been run yet; this Space will be updated if those runs land.
