# Sheaf readout — Space explainer draft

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

The public sentence is in `docs/FRAMING.md`: the +17.1 headline reproduces at 16.48 pp, and the official LEACE baseline is the identity, so the comparison uses a vacuous baseline. Full ZCA is a separate stronger baseline and beats the sheaf by 11.00–21.20 pp on all eight Table 2 models. At matched 20D the sheaf beats ZCA by 35.16–55.08 pp. The one-screen page is `space/app/explain/page.tsx`. The Space is a static explainer; reproduction is the repository scripts.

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