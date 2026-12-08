# Canonical Verdict

This file is the single source of truth for the repository's verdict wording and scope. The wording here is the reference; every other document in the repository must stay consistent with it. If the verdict label or scope changes, only this file and the documents referencing it need an edit.

## Verdict Summary

- **Verdict label:** `falsified`, **scoped strictly to the paper's Table-2 headline comparison** (Contribution 1, abstract first claim: 20-D H⁰ beats LEACE-preserved at full hidden dimension by `+17.1 pp` on average over 8 models on held-out CounterFact fact retrieval at layer $\lfloor 0.67 L \rfloor$). It is **not** a claim against matched-20D retrieval, nor against the paper's H¹ / causal-ablation / harmonic-mass / steering contributions.
- **Problem type:** official-code bug (identity-map LEACE in the Table-2 arm) + weak baseline.
- **One-line justification:** The stated comparison does not hold as stated: the Table-2 LEACE arm is the identity map, so `+17.1 pp` is a margin over raw full-state cosine; real working LEACE or label-free 1-PC baselines remove ~38–61% of the observed `H⁰ − B0` gap (`38.5% / 41.3%` for working pair-concept LEACE, `59.4% / 61.0%` for top-1-PC removal); and the pre-registered full-state ZCA baseline (`B3_full`) beats 20-D H⁰ (`M`) on all 8 Table 2 models across both splits by `+11.00` to `+21.20 pp` (`v2` GPT-2: `+11.09` confirmatory / `+11.00 pp` hold-out; `v3` Phi-2, Mistral-7B, OLMo-2-7B, Qwen-2.5-7B: `+11.82` to `+21.20 pp`; `v3b` Gemma-2-9B, Llama-2-7B, Llama-3-8B: `+12.03` to `+18.02 pp`).

## Canonical Claim

> The paper's Table-2 LEACE arm is an identity map (an official-code bug), so its +17.1 pp headline for 20-D H0 is a margin over raw full-state cosine (observed +16.5 / +16.9 pp on confirmatory / hold-out seeds). With a working LEACE (the authors' Table-6 construction) the margin falls to +10.1 / +9.9 pp (CI excludes 17.1; concept-dependent: canonical and relation concepts would be supported under the same rule), and against a pre-registered label-free baseline that removes the top principal direction from raw cosine it falls to +6.7 / +6.6 pp over all 8 models (about 60% of the gap removed; the mechanical pre-registered label is largely_explained at T = 8.55 pp; H0 still beats the baseline on 6 of 8 models, loses on Llama-2-7B and ties Llama-3-8B; architecture-level 95% CI [+1.4, +12.0]).

## Gap Decomposition (8-Model Mean Across All Table 2 Architectures)

All numbers below are read directly from `runtime/v4_real_leace/summary.json` and `runtime/v4_pcbaseline/summary.json` (10 confirmatory seeds `0–9` and 10 hold-out seeds `100–109` per model; `160/160` exact item-level parity on shared arms `M_authors`, `B0`, `LEACE_pair_full`). The fraction removed uses the paired observed denominator `(arm − B0) / (H0 − B0)` rather than the paper's single-seed `+17.1 pp`.

| Split | Contrast | 8-model mean (pp) | Item-bootstrap 95% CI | Seed-level 95% t-CI (df = 9) | Lift over B0 (pp) | Fraction of `H0 − B0` removed | Source summary |
| --- | --- | ---: | --- | --- | ---: | ---: | --- |
| Confirmatory (0–9) | `H0 − B0` (raw cosine / paper identity LEACE) | `+16.49` | `[+15.98, +17.02]` (`v4`) / `[+15.97, +17.02]` (`pc`) | `[+15.29, +17.70]` | — | `0.0%` | `v4_real_leace`, `v4_pcbaseline` |
| Confirmatory (0–9) | `H0 − LEACE_pair_full` (working LEACE) | `+10.15` | `[+9.66, +10.67]` (`v4`) / `[+9.62, +10.65]` (`pc`) | `[+9.22, +11.07]` | `+6.35` | `38.5%` (`0.385`) | `v4_real_leace`, `v4_pcbaseline` |
| Confirmatory (0–9) | `H0 − B0_rm_top1` (top-1 PC removed; primary) | `+6.69` | `[+6.21, +7.19]` | `[+5.51, +7.88]` | `+9.80` | `59.4%` (`0.594`) | `v4_pcbaseline` |
| Confirmatory (0–9) | `H0 − B0_rm_top2` (top-2 PCs removed; secondary) | `+5.01` | `[+4.51, +5.49]` | `[+3.98, +6.04]` | `+11.48` | `69.6%` (`0.696`) | `v4_pcbaseline` |
| Hold-out (100–109) | `H0 − B0` (raw cosine / paper identity LEACE) | `+16.86` | `[+16.35, +17.40]` (`v4`) / `[+16.31, +17.36]` (`pc`) | `[+15.39, +18.34]` | — | `0.0%` | `v4_real_leace`, `v4_pcbaseline` |
| Hold-out (100–109) | `H0 − LEACE_pair_full` (working LEACE) | `+9.90` | `[+9.41, +10.39]` (`v4`) / `[+9.38, +10.38]` (`pc`) | `[+8.85, +10.95]` | `+6.96` | `41.3%` (`0.413`) | `v4_real_leace`, `v4_pcbaseline` |
| Hold-out (100–109) | `H0 − B0_rm_top1` (top-1 PC removed; primary) | `+6.57` | `[+6.12, +7.07]` | `[+5.66, +7.49]` | `+10.29` | `61.0%` (`0.610`) | `v4_pcbaseline` |
| Hold-out (100–109) | `H0 − B0_rm_top2` (top-2 PCs removed; secondary) | `+5.06` | `[+4.58, +5.52]` | `[+4.17, +5.95]` | `+11.80` | `70.0%` (`0.700`) | `v4_pcbaseline` |

Notes on related pre-registered comparisons across the same 8 Table 2 models:
- **Architecture-level 95% Student-t CI (`df = 7`) for `H0 − B0_rm_top1`:** `[+1.43, +11.96]` confirmatory and `[+1.26, +11.89]` hold-out (`runtime/v4_pcbaseline/summary.json`).
- **6-model independent subset (excluding GPT-2 and Llama-2-7B) for `H0 − B0_rm_top1`:** `+6.67 pp` (item CI `[+6.13, +7.24]`, seed t-CI `[+5.47, +7.86]`) confirmatory and `+6.56 pp` (`[+6.04, +7.13]`, seed t-CI `[+5.72, +7.40]`) hold-out.
- **Alternative working-LEACE concepts (`runtime/v4_real_leace/summary.json`, descriptive sensitivity):** canonical-vs-other gives `+14.45` `[+13.95, +14.98]` confirmatory / `+14.34` `[+13.82, +14.84]` hold-out; relation one-hot gives `+16.10` `[+15.58, +16.63]` confirmatory / `+16.32` `[+15.82, +16.85]` hold-out. Under the v4 rule, both would be labelled `supported`.
- **Full-state ZCA whitening (`B3_full − M`, pre-registered in v2/v3/v3b):** beats 20-D H⁰ on all 8 Table 2 models across both splits by `+11.00` to `+21.20 pp` (`runtime/v2/summary.json`, `runtime/v3_table2/summary.json`, `runtime/v3b_gated/summary.json`).
- **Matched 20-D retrieval:** 20-D H⁰ beats 20-D ZCA (`M − B3_20`) on all 8 Table 2 models by `+35.16` to `+55.08 pp` (`v2` GPT-2: `+54.15 / +55.08 pp`; `v3`: `+35.16` to `+54.02 pp`; `v3b`: `+50.42` to `+53.59 pp`), and beats `LEACE_pair_20` by `+43.02 / +42.68 pp` on average across the 8 models (`runtime/v4_real_leace/summary.json`).

## What the Label Does NOT Mean

- **Not a claim against matched-20D retrieval:** at matched 20 dimensions, H⁰ beats every 20-D baseline we tested (`B3_20` by `+35.16` to `+55.08 pp`; `LEACE_pair_20` by `+42.68` to `+43.02 pp` on average). No matched-20D PC-removed baseline (e.g., PCs 2–21 after removing PC1) was run.
- **Not a claim that H⁰ fails to beat working LEACE or `B0_rm_top1` on every model:** H⁰ still beats `LEACE_pair_full` on all 8 models on average (though Llama-2-7B hold-out has seed t-CI `[-0.76, +3.71]` with `5/10` seeds `<= 0`) and beats `B0_rm_top1` on 6 of 8 models across both splits, retaining `>10 pp` margins on GPT-2 (`+16.31 / +15.47 pp`), Gemma-2-9B (`+11.93 / +14.35 pp`), and Qwen2.5-7B (`+10.47 / +10.18 pp`), while losing on Llama-2-7B (`-2.75 / -2.23 pp`) and tying Llama-3-8B (`+0.85 / +0.73 pp`).
- **Not a claim that "raw-cosine anisotropy" explains everything:** `largely_explained` is strictly the mechanical pre-registered label at threshold `T = 8.55 pp` (half of `17.1 pp`). About `~60%` (`59.4% / 61.0%`) of the `H0 − B0` gap is removed by `B0_rm_top1`, while `~40%` (`+6.69 / +6.57 pp`) remains on average, and OLMo-2-7B has no dominant PC (`PC1` variance share `~4.4%`, lift `+0.33 / +0.59 pp`).
- **Not a claim against the paper's other contributions:** Contributions 2 (H¹ spectral complement and causal ablation) and 3 (harmonic mass, steering fragility, contrastive steering), as well as joint-paraphrase ring H⁰ (`+6.5 pp`) and cross-lingual probes, were not tested here.
- **Not a re-labeling of earlier pre-registrations:** v1 (`inconclusive`), v2 (`falsified` under the v2 ZCA P2 rule on 4 models), v3 (`falsified` under the v3 ZCA P2 rule on 4 Table 2 models), v3b (`consistent with v3`, 3 gated Table 2 models `falsified` under ZCA P2), v4 real LEACE (`fails` on primary pair concept; `supported` on canonical/relation sensitivity concepts), and v4 PC-baseline (`largely_explained` at `T = 8.55 pp`, no `falsified` label in its rule) retain their respective historical pre-registered mechanical labels.

## Known Limits

- **Architecture-level uncertainty crosses the `T = 8.55 pp` threshold:** across the 8 models, `H0 − B0_rm_top1` has high cross-model heterogeneity (`SD = 6.30 / 6.36 pp`), giving an architecture-level 95% Student-t CI (`df = 7`) of `[+1.43, +11.96]` confirmatory and `[+1.26, +11.89]` hold-out. Treating architectures as the sampling unit, the `largely_explained` label is not supported by an inferential interval.
- **Interval dependence structure:** both item-bootstrap CIs and seed-level t-CIs understate generalisation uncertainty. Each seed draws a 500-fact sample (350 train / 150 test) from CounterFact sharing the same ~40 relation templates; the item bootstrap resamples queries i.i.d. without clustering by test fact (~2.9 queries/fact), conditions on the 10 realised seeds, and treats models as independent even though all 8 models are scored on the same queries per seed; the seed t-CI (`df = 9`) treats the 8 models as a fixed finite set.
- **Data-dependent baseline selection and projection fragility:** `B0_rm_top1` was chosen after seeing the exploratory GPT-2 and Llama-2-7B controls (`docs/V4_CONTROLS.md`), where naive mean-centring (`B0_centered`) collapsed accuracy (`-15.20 / -15.01 pp` on GPT-2, `-36.98 / -36.87 pp` on Llama-2-7B) and projecting out the exact fit-row mean direction (`B0_rm_mean_dir`) gave only `+2.25 / +3.74 pp` (GPT-2) and `+1.56 / +2.03 pp` (Llama-2-7B). Thus `B0_rm_top1` is a specific uncentred top-PC projection, not a generic "anisotropy fix" (and GPT-2 and Llama-2-7B are not independent confirmation for `v4_pcbaseline`; the 6-model out-of-sample subset is reported separately and gives nearly identical means).
- **Asymmetric dimensionality and unmeasured mechanism:** `B0_rm_top1`, `LEACE_pair_full`, and `B3_full` all operate at full (or `d − 1`) hidden dimension against 20-D H⁰ (matching the arena of the paper's Table-2 headline). No matched-20D PC-removed baseline was run, and the subspace overlap between H⁰'s 20-D basis and PC1 was not measured.
- **Single layer and benchmark:** all experiments cover layer $\lfloor 0.67 L \rfloor$ and hard same-relation CounterFact retrieval only.
- **Concept dependence of working LEACE:** under the v4 rule, working LEACE fails `+17.1 pp` on the authors' Table-6 pair concept (`+10.15 / +9.90 pp`) but would be labelled `supported` on the canonical-vs-other (`+14.45 / +14.34 pp`) and relation one-hot (`+16.10 / +16.32 pp`) concepts.
- **Pre-registration timeline and minor deviations:** documented in `docs/V4_REAL_LEACE.md` (amendment A2 committed after smoke run and full-run launch) and `docs/V4_PCBASELINE.md` (secondary `rm_top2` label is descriptive only; bootstrap offset `211` on confirmatory seeds collides with v4 hold-out offsets `107/109/113`; GPU recorded as `NVIDIA A10`; `phi-2` and `gemma-2-9b` crossed per-container caps during their last seed; push timestamp is box-recorded rather than from the GitHub `/events` API).

## Where Each Number Comes From

| Evidence / numbers | Report doc | Pre-registration | Summary JSON |
| --- | --- | --- | --- |
| v1 GPT-2 exploratory/initial run | `docs/FALSIFICATION.md` | `docs/PREREGISTRATION.md` | `runtime/results/whitening_harness_20261130T090037Z.json` |
| v2 ZCA falsification (GPT-2, GPT-2 Medium, Pythia-160M/410M) | `docs/FALSIFICATION.md` | `docs/PREREG_v2.md` | `runtime/v2/summary.json` |
| v2 diagnostic: paper's Table-2 LEACE arm is identity | `docs/LEACE.md` | (diagnostic on v2) | `runtime/v2_leace/summary.json` |
| v3 ZCA falsification (Phi-2, Mistral-7B, OLMo-2-7B, Qwen-2.5-7B) | `docs/V3_TABLE2.md` | `docs/PREREG_v3_table2.md` | `runtime/v3_table2/summary.json` |
| v3b ZCA falsification (Gemma-2-9B, Llama-2-7B, Llama-3-8B) | `docs/V3B_GATED.md` | `docs/PREREG_v3b_gated.md` | `runtime/v3b_gated/summary.json` |
| v4 working LEACE across all 8 Table 2 models | `docs/V4_REAL_LEACE.md` | `docs/PREREG_v4_real_leace.md` | `runtime/v4_real_leace/summary.json` |
| v4 explanatory controls (GPT-2, Llama-2-7B, readings R1–R7) | `docs/V4_CONTROLS.md` | `docs/PREREG_v4_controls.md` | `runtime/v4_controls/summary.json` |
| v4 label-free PC-removal baseline across all 8 Table 2 models | `docs/V4_PCBASELINE.md` | `docs/PREREG_v4_pcbaseline.md` | `runtime/v4_pcbaseline/summary.json` |
