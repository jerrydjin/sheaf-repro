# Sheaf whitening falsification — Space explainer (draft for Michael)

**Paper:** [arXiv 2610.17117](https://arxiv.org/abs/2610.17117) · **Claim (row 883):** GPT-2 sheaf H⁰ **85.3%** vs full state **43.1%** (hard CounterFact, same-relation distractors).

## One-line story

We **reproduce Table 2** on GPT-2, then show the **raw full-state gap may be a metric artifact**: **full-dim ZCA whitening (B3)** matches or **beats** sheaf M across **GPT-2, GPT-2-medium, and Pythia** — but the **pre-registered verdict stays `inconclusive`** because B3 did not land *near* M as specified.

## Figures (check into repo / Space assets)

![Arms by model](../figures/arms_by_model.png)

![Layer curve GPT-2](../figures/layer_curve_gpt2.png)

![Fair-dim comparison](../figures/fair_dim_comparison.png)

![B3 train-fraction sensitivity](../figures/b3_train_frac_sweep.png)

Full paths: `docs/figures/*.png`

## Pre-registered protocol (unchanged)

Arms **M, B0–B3** · seeds **0–4** · bootstrap CIs · McNemar M vs B3 · verdict lines in `docs/PREREGISTRATION.md`.

**Primary result (GPT-2, v1):** **`reproduced`** + verdict **`inconclusive`**. That label is not relabeled.

**v2** (`docs/PREREG_v2.md`, `docs/FALSIFICATION.md`): under the later rule, full-state ZCA beats a swept sheaf on 4/4 pre-registered models (GPT-2, GPT-2 Medium, Pythia-160M, Pythia-410M; only GPT-2 is in the paper's Table 2). **v3** applies the same rule to Phi-2, Mistral-7B, OLMo-2-7B and Qwen-2.5-7B from Table 2: falsified on 4/4, ZCA − sheaf 11.82–21.20 pp (`docs/V3_TABLE2.md`) and the hold-out repeats it, so that rule’s verdict is **falsified**. **v3b** (`docs/V3B_GATED.md`) adds Gemma-2-9B, the only gated Table 2 model the account could open (ZCA − sheaf +18.02 pp confirmatory, +16.32 pp hold-out; falsified), so 6 of the paper’s 8 Table 2 models are covered and all 6 are falsified. Llama-2-7B and Llama-3-8B were pending and are not run. At matched 20D the sheaf still beats whitening by about 44–55 pp. The figure for that split is `docs/figures/v2_contrasts.png`.

## Exploratory takeaway (for judges, not the verdict)

| Exploratory finding | Implication |
| --- | --- |
| B3 ≫ M on 4 pretrained models | Whitened **full** state is a strong retriever; paper never tested this baseline. |
| B3 high even with **random weights** | Driven largely by **train-only** second-order stats + geometry, not factual content. |
| **W-PCA-20** ≈ 34% vs M ≈ 89% | Matches paper: whitening **20D PCA** does not close the sheaf gap; **full ZCA** is different. |
| B3 stable for **10–100%** train facts | Not a tiny-sample artifact. |

## Re-run

```bash
pip install -r requirements.txt
python scripts/run_whitening_harness.py --model gpt2
python scripts/run_exploratory_suite.py --n-facts 500
```

Upstream: `vendor/gluing-lc` @ `3b5f5b613c469ca54efb5a871ae8f3bf03a162d8`.

Details: `docs/RESULTS.md`.