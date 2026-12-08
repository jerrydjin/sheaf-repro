# Falsification note (v2)

## Current verdict

The repository's canonical verdict wording and scope live in [`docs/VERDICT.md`](VERDICT.md):

- **Verdict label:** `falsified`, scoped strictly to the paper's Table-2 headline comparison (Contribution 1, abstract first claim: 20-D H⁰ beats LEACE-preserved at full hidden dimension by `+17.1 pp` on average over 8 models). Not a claim against matched-20D retrieval, nor against the paper's H¹ / causal-ablation / harmonic-mass / steering contributions.
- **Canonical claim:** The paper's Table-2 LEACE arm is an identity map (an official-code bug), so its +17.1 pp headline for 20-D H0 is a margin over raw full-state cosine (observed +16.5 / +16.9 pp on confirmatory / hold-out seeds). With a working LEACE (the authors' Table-6 construction) the margin falls to +10.1 / +9.9 pp (CI excludes 17.1; concept-dependent: canonical and relation concepts would be supported under the same rule), and against a pre-registered label-free baseline that removes the top principal direction from raw cosine it falls to +6.7 / +6.6 pp over all 8 models (about 60% of the gap removed; the mechanical pre-registered label is largely_explained at T = 8.55 pp; H0 still beats the baseline on 6 of 8 models, loses on Llama-2-7B and ties Llama-3-8B; architecture-level 95% CI [+1.4, +12.0]).

The v2, v3, and v3b labels below are preserved intact as the historical pre-registered labels of those earlier full-state-ZCA (`B3_full − M`) protocols (`docs/PREREG_v2.md`, `docs/PREREG_v3_table2.md`, `docs/PREREG_v3b_gated.md`).

---

Judge-facing write-up of the confirmatory protocol in `docs/PREREG_v2.md`, committed at `e538e902e8ede4a576880632dab4c8306b904f01` before these runs. v1 (`docs/PREREGISTRATION.md`) is unchanged. Its verdict stays **`inconclusive`**.

Numbers below are copied from `runtime/v2/summary.json`, which `scripts/aggregate_v2.py` built from the per-seed JSON logs. The figure is that summary. Frozen config SHA-256: `12956d382d43a023a3dc74d8dcc3e80d550e73cf65831e5cd96e2abbee816ab7`.

## Verdict

| Rule | Result |
| --- | --- |
| v1 verdict (on record, not relabeled) | **inconclusive** |
| v2 verdict | **falsified** |
| Why | B3_full − M 95% CI lower bound > 0 on **4/4** confirmatory models and **4/4** hold-out models |
| P1 matched dimension | **holds on 4/4** confirmatory and **4/4** hold-out (M beats B3 at 20D) |
| P3 pretrained structure | **does not fail** on 0/4 random-init models (M − B0 CI lower bound is under 10 pp on all four) |
| P4 headline (GPT-2, authors' edge 128) | **reproduced** — M_authors 86.39, B0 44.06, both within 5 points of 85.3 and 43.1 |
| Shuffled-label control | **passes** |
| Positive control | **passes** |

**Scope.** “4/4 models” means the 4 pre-registered models: GPT-2, GPT-2 Medium, Pythia-160M and Pythia-410M. Only GPT-2 is one of the paper’s 8 Table 2 architectures. The other 7 Table 2 models were not part of v2, so the v2 verdict says nothing about them.

**v3 (the paper's own models).** A pre-registration addendum (`docs/PREREG_v3_table2.md`, committed at `99407f9` before any run) applied the same full-state-ZCA P2 rule to four more Table 2 models: Phi-2, Mistral-7B, OLMo-2-7B and Qwen-2.5-7B. Full-state ZCA beats the sheaf on 4 of 4 on both seed splits, by 11.82–21.20 pp; at matched 20D the sheaf wins by 35.16–54.02 pp. Historical v3 ZCA verdict: **falsified**. Detail: `docs/V3_TABLE2.md`. With GPT-2 from v2, 5 of the paper's 8 Table 2 models were covered after v3.

**v3b (the gated models).** A second addendum (`docs/PREREG_v3b_gated.md`, committed at `4b04eb0` before any v3b run) covered the three gated Table 2 models: Gemma-2-9B, Llama-2-7B and Llama-3-8B. Gemma-2-9B was run first; the Llama licences were approved later and both Llamas were then run under the same unchanged addendum. Full-state ZCA beats the sheaf on both seed splits on all three, by 12.03–18.02 pp, and at matched 20D the sheaf wins by 50.42–53.59 pp: all three **falsified** under the full-state-ZCA P2 rule, consistent with v3. Raw and sheaf accuracies are within 5 pp of the paper's Table 2 numbers on every model and split. Detail: `docs/V3B_GATED.md`. With GPT-2 from v2 (`+11.09 / +11.00 pp`), the four v3 models and these three, **all 8 of the paper's Table 2 models are covered, all `falsified` under the pre-registered full-state-ZCA P2 rule** (`+11.00` to `+21.20 pp`).

**v4 (working LEACE and PC-removal baselines; separate, narrower questions).** Unlike the full-state-ZCA comparison in v2/v3/v3b, v4 (`docs/PREREG_v4_real_leace.md`, `docs/V4_REAL_LEACE.md`) tests Table 2's `+17.1 pp` margin once the LEACE arm actually erases, and `docs/V4_PCBASELINE.md` (`docs/PREREG_v4_pcbaseline.md`) tests a label-free top-1-PC removal baseline across all 8 Table 2 models. Table 2's LEACE arm is the identity map (class 0 is a permutation of the same rows as class 1), so the paper's `+17.1 pp` is a margin over raw full-state cosine (observed `+16.49 / +16.86 pp`). Against a working LEACE built the way the authors build it for their Table 6 (`fit_pair_eraser`), the pre-registered 8-model gap is `10.15 pp` (item-bootstrap 95% CI `[9.66, 10.67]`, seed-level t-CI `[9.22, 11.07]`) confirmatory and `9.90 pp` (`[9.41, 10.39]`, seed t-CI `[8.85, 10.95]`) hold-out, excluding `17.1` on both seed sets (mechanical pre-registered rule label `fails`; canonical-vs-other `14.45 / 14.34 pp` and relation `16.10 / 16.32 pp` concepts would be labelled `supported` under the same rule). Against the label-free top-1-PC removal baseline (`B0_rm_top1`), the 8-model gap falls to `+6.69 / +6.57 pp` (`59.4% / 61.0%` of `H⁰ − B0` removed; mechanical pre-registered label `largely_explained` at `T = 8.55 pp`; H⁰ still beats the baseline on 6 of 8 models, loses on Llama-2-7B and ties Llama-3-8B; architecture-level 95% t-CI `[+1.43, +11.96]` / `[+1.26, +11.89]`). See `docs/VERDICT.md` for the canonical wording and full gap decomposition.

The mechanistic reading under the v2 rule does not hold: a 20-dimensional sheaf does not beat the full state once that state is whitened with train-only ZCA. The matched-dimension comparison goes the other way, and the paper's GPT-2 headline pair is reproduced. Both are reported below. Holm rejects every confirmatory contrast; it is not what the verdict uses.

## Claim

Paper, arXiv 2610.17117, HTML v3, “Content from the kernel”:

> Sheaf \(H^{0}\) at 20 dimensions beats LEACE’s preserved subspace at full hidden dimension on held-out CounterFact retrieval across eight architectures (mean +17.1 pp; 85.3% vs. 43.1% on GPT-2).

The reading under test, frozen in the pre-registration, is that this gap is sheaf structure rather than raw cosine being a weak metric on the full state. B3 in this note is train-only ZCA, not a re-run of LEACE. Table 2 equates the raw full state with LEACE-full (both 43.1 on GPT-2). This note does not report a new LEACE accuracy.

## What would be true if that reading held

On the authors' setup (fp32 mean pool, layer \(\lfloor 0.67 L \rfloor\), \(k=20\), CounterFact 500 facts, 70/30 by fact, hard same-relation cosine, fit on train facts only):

- **P1.** After giving M a validation sweep of `edge_dim` in {32, 64, 128, 256} and giving B3 no sweep, M beats 20-dimensional whitening: the paired CI for M − B3_20 has lower bound > 0.
- **P2.** Whitening the full state does not erase that advantage. P2 fails if B3_full − M has CI lower bound > 0.
- **P3.** The M − B0 gap needs pretrained weights. On a random-init copy, P3 fails only if M − B0 has CI lower bound > 0.10.
- **P4.** Authors' edge dim 128, not the swept value: mean M within 5 points of 85.3 and mean B0 within 5 points of 43.1.

**Falsified** requires P2 to fail on at least 3 of 4 models in seeds 0–9 and again in seeds 100–109. **Supported** would require P1 to hold and P2 not to fail on at least 3 of 4, in both splits, with P3 failing on at most one random-init model. Anything else is inconclusive. A failed control forces inconclusive.

## What we observed

Ten seeds per model. Paired per-item bootstrap, 2000 replicates inside each seed, then 5000 outer draws of one replicate per seed (RNG 2026). Differences are in percentage points. Accuracies are means of the ten seed accuracies.

![v2 paired contrasts](figures/v2_contrasts.png)

Figure: `docs/figures/v2_contrasts.png`, sidecar `docs/figures/v2_contrasts.json`, source `runtime/v2/summary.json`, frozen config `12956d382d43`.

| Model | Split | M | B0 | B3 full | B3 20D | M − B3 20D (95% CI) | B3 full − M (95% CI) | M − B0 (95% CI) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt2 | confirmatory | 86.58 | 44.06 | 97.69 | 32.42 | 54.15 [52.55, 55.76] | 11.09 [10.09, 12.12] | 42.51 [40.95, 44.08] |
| gpt2-medium | confirmatory | 85.32 | 47.86 | 98.42 | 35.95 | 49.38 [47.68, 50.97] | 13.09 [12.06, 14.14] | 37.47 [35.93, 38.99] |
| pythia-160m | confirmatory | 81.91 | 54.00 | 96.95 | 37.54 | 44.36 [42.74, 46.13] | 15.04 [13.89, 16.18] | 27.92 [26.40, 29.44] |
| pythia-410m | confirmatory | 84.96 | 51.57 | 98.51 | 38.46 | 46.52 [44.91, 48.12] | 13.55 [12.48, 14.61] | 33.39 [31.75, 34.99] |
| gpt2 | hold-out | 86.99 | 44.27 | 97.99 | 31.94 | 55.08 [53.44, 56.70] | 11.00 [9.98, 12.06] | 42.72 [41.10, 44.30] |
| gpt2-medium | hold-out | 86.27 | 48.51 | 99.11 | 36.83 | 49.46 [47.84, 51.11] | 12.83 [11.79, 13.88] | 37.76 [36.16, 39.35] |
| pythia-160m | hold-out | 81.84 | 54.28 | 97.67 | 37.68 | 44.15 [42.45, 45.84] | 15.83 [14.65, 17.00] | 27.55 [26.00, 29.16] |
| pythia-410m | hold-out | 86.53 | 50.33 | 99.09 | 38.59 | 47.96 [46.35, 49.61] | 12.57 [11.55, 13.58] | 36.15 [34.56, 37.73] |

Every CI lower bound in the two decision columns is above 0. Sheaf M beats whitening at matched dimension by about 44–55 pp. Full-state ZCA beats the swept sheaf by about 11–16 pp.

Cohen's \(h\) on confirmatory mean accuracies (positive means the first arm is higher): M vs B3_20 = 1.180, 1.069, 0.944, 1.007; B3_full vs M = 0.445, 0.534, 0.528, 0.552; M vs B0 = 0.940, 0.827, 0.612, 0.743. Order is gpt2, gpt2-medium, pythia-160m, pythia-410m.

Exact McNemar, discordant counts summed across the ten seeds. For M − B3_20 and M − B0, \(b_{01}\) counts items only the first arm gets right. For B3 full − M, \(b_{01}\) counts items only B3 gets right. Stored two-sided \(p = 0.0\) means the binomial tail underflowed float64; the counts are the exact record. Holm is over these 12 confirmatory tests at \(\alpha = 0.05\). Every adjusted \(p\) is far below 0.05, including the ones that already underflow.

| Model | Contrast | \(b_{01}\) | \(b_{10}\) | \(p\) | Holm |
| --- | --- | --- | --- | --- | --- |
| gpt2 | M − B3 20D | 2463 | 98 | 0.0 | 0.0 |
| gpt2 | B3 full − M | 525 | 40 | 6.45e-109 | 6.45e-109 |
| gpt2 | M − B0 | 1939 | 82 | 0.0 | 0.0 |
| gpt2-medium | M − B3 20D | 2290 | 134 | 0.0 | 0.0 |
| gpt2-medium | B3 full − M | 599 | 27 | 1.26e-141 | 2.52e-141 |
| gpt2-medium | M − B0 | 1728 | 92 | 0.0 | 0.0 |
| pythia-160m | M − B3 20D | 2126 | 189 | 0.0 | 0.0 |
| pythia-160m | B3 full − M | 708 | 51 | 6.41e-149 | 1.92e-148 |
| pythia-160m | M − B0 | 1401 | 183 | 1.78e-232 | 8.89e-232 |
| pythia-410m | M − B3 20D | 2155 | 124 | 0.0 | 0.0 |
| pythia-410m | B3 full − M | 615 | 24 | 2.04e-149 | 8.16e-149 |
| pythia-410m | M − B0 | 1614 | 155 | 3.32e-306 | 1.99e-305 |

Validation chose edge dim 256 more often than the authors' 128: gpt2 6/10, gpt2-medium 7/10, pythia-160m 8/10, pythia-410m 8/10 (the rest 128). Swept M and authors' M stay close. Confirmatory means, M vs M_authors: 86.58 vs 86.39, 85.32 vs 85.48, 81.91 vs 79.61, 84.96 vs 85.84. The extra sweep does not rescue M against full-state ZCA. Pythia-160m is the one place the sweep moves M by more than a point (about 2.3 pp), still well short of B3 full at 96.95.

### Headline, with a CI

v1 GPT-2, seeds 0–4, file `runtime/results/whitening_harness_20261130T090037Z.json`. Student \(t\) 95% interval on the five seed accuracies (df = 4). This is not the per-seed item bootstrap in that file: that bootstrap treated unevaluated queries as failures, so its mean sits below the accuracy. Seed accuracies for M: 89.38, 88.28, 82.84, 83.56, 88.36. Mean **86.48**, interval **[82.71, 90.25]**. Paper 85.3 is inside it. B0 seed accuracies: 52.42, 50.80, 35.01, 41.67, 43.61. Mean **44.70**, interval **[35.90, 53.51]**. Paper 43.1 is inside it. The v1 label on this run remains **inconclusive**, not falsified-as-stated: B3 was about 11.7 pp above M, and the v1 falsification branch required the two arms within 10 pp or overlapping CIs.

P4 uses the v2 confirmatory means at edge dim 128 only: M_authors **86.39**, B0 **44.06**. Both within 5 points of the paper. The aggregator marks P4 `reproduced`.

### Controls

Shuffled-label, GPT-2 confirmatory seeds 0–4, query fact ids permuted within relation (RNG `seed+99`). Analytic chance, mean of \(1/|C_i|\) over evaluated queries, is 19.18%. Two-level 95% CIs: M 18.13 [16.54, 19.74], B0 18.48 [16.86, 20.11], B3 full 18.20 [16.59, 19.83], B3 20D 19.12 [17.48, 20.80]. Each interval covers chance.

Random-init, seeds 0–9, authors' edge dim, no sweep. P3 fails only if the M − B0 CI lower bound exceeds 10 pp. None do. The intervals also exclude 0, so there is a small sheaf-over-raw gap without pretrained weights. It is a few points, not the 28–43 point pretrained gap.

| Model | M | B0 | B3 full | B3 20D | M − B0 (95% CI) | P3 fails |
| --- | --- | --- | --- | --- | --- | --- |
| gpt2 | 51.07 | 47.01 | 81.77 | 42.07 | 4.04 [2.74, 5.32] | no |
| gpt2-medium | 48.24 | 46.03 | 79.16 | 41.46 | 2.21 [0.94, 3.51] | no |
| pythia-160m | 55.52 | 51.93 | 94.67 | 43.68 | 3.59 [2.12, 5.04] | no |
| pythia-410m | 52.28 | 49.23 | 92.95 | 41.97 | 3.05 [1.79, 4.32] | no |

On these same runs, full-state ZCA stays high with random weights. That is not a separate decision rule. It says the B3 result does not require pretrained factual geometry.

Positive control, no language model: planted 20D signal, one noise coordinate at 25× scale. Oracle projection accuracy 100%, raw cosine 28.125%, observed difference 71.88 pp. Item-bootstrap 95% interval on that difference: [65.00, 78.75] pp. Lower bound is above 0, so the pipeline detects an advantage when one is planted. Config hash `c7174a8c7f3ca7a0c51ec7d3880812473b4345ca0a25314d2c6da2633a53c415`. File: `runtime/v2/positive_control.json`.

### Layers

Separate Holm family, GPT-2 seed 0, authors' edge dim 128, every layer. It does not flip P1–P3. Three attempts died in the OOM killer before any layer row was written (`runtime/v2/layers_oom.json`): the prompt map concatenated the activation matrix once per prompt and retained each copy. The logged run after that fix is `runtime/v2/layers_gpt2_seed0.json`, config hash `6814c31dc2afaadb769c06bc4a65e9e904b7e676ec087a431afd39aa48d5b10e`, same frozen hash as the main table. One seed, so this is a layer check, not a second 10-seed estimate. Accuracies, percent:

| Layer | M (edge 128) | B3 full | B3 20D |
| --- | --- | --- | --- |
| 0 | 92.61 | 99.77 | 51.50 |
| 1 | 92.15 | 99.54 | 61.20 |
| 2 | 92.15 | 99.77 | 54.50 |
| 3 | 91.22 | 100.00 | 52.66 |
| 4 | 90.53 | 99.77 | 45.27 |
| 5 | 92.38 | 99.54 | 43.42 |
| 6 | 90.30 | 99.54 | 39.03 |
| 7 | 87.53 | 98.38 | 36.49 |
| 8 | 89.38 | 98.85 | 33.72 |
| 9 | 85.91 | 98.85 | 30.72 |
| 10 | 80.83 | 99.54 | 35.57 |
| 11 | 77.37 | 99.08 | 35.80 |

Layer 8 is \(\lfloor 0.67 \times 12 \rfloor\). Its M and B3 full match confirmatory GPT-2 seed 0 (89.38 and 98.85). Holm over the 24 McNemar tests (2 contrasts × 12 layers) rejects every one. The largest adjusted \(p\) is layer 5, B3 full vs M, \(3.67 \times 10^{-8}\). At every layer B3 full wins the discordant pairs against M, and M wins them against B3 20D. That agrees with P1 and with the P2 failure. It does not change the verdict.

## Threats to validity

| Threat | What we did |
| --- | --- |
| v1 seeds 0–4 sit inside confirmatory seeds 0–9, so GPT-2 confirmatory is not a fresh sample relative to development | Hold-out seeds 100–109 were unused in v1 and in `runtime/exploratory/`. The verdict requires the hold-out to repeat P2. It does, 4/4. |
| Hold-out is a new seed of the same CounterFact loader, not a second corpus. The loader's seed changes which facts are drawn and how they split | The pre-registration allows a fresh split or a second dataset. This is the fresh split. It is not a new dataset, and it should not be described as one. |
| B3 could have been over-tuned until it beat M | B3 gets one shrinkage, \(\varepsilon = 10^{-2}\mathrm{tr}(\Sigma)/d\), and no grid. M is chosen from four edge dims on a 30% train-fact validation split, then refit on all train facts. M had the larger search. |
| Whitening statistics could have been fit on test prompts | Train prompts only. v1 leakage audit on seed 0 passed; the v2 fit uses the same train-only path. |
| A bug could manufacture a gap | Shuffled labels fall to chance on every arm. The planted-signal control is detected (CI lower bound 65 pp). |
| High B3 might be pretrained semantics leaking through the covariance | Random-init B3 full remains 79–95% while M sits near 48–56%. |
| The quoted baseline is LEACE-full, and B3 is ZCA | The v2 rule tests the metric reading with ZCA. The paper's LEACE arm was run afterwards as a diagnostic (`docs/LEACE.md`): its eraser is exactly the identity, so LEACE-full equals B0 item by item (GPT-2 44.03% [42.60, 45.53], covering the paper's 43.1). M beats it on all 4 models; B3 full beats it by 43 to 54 pp. |
| Multiple models and layers | Holm on the 12 confirmatory McNemar tests. The layer family is separate and does not change the verdict. |
| Item bootstrap in the v1 JSON is not an accuracy CI | The 86.48 interval above is a \(t\) interval on seed accuracies. v2 CIs use evaluated queries only. |
| Layer sweep was OOM-killed three times before the fix (`runtime/v2/layers_oom.json`) | Those attempts wrote no accuracies. Only `layers_gpt2_seed0.json` is the layer result. |

Exploratory multi-model means, \(\varepsilon\) grids, train-fraction sweeps, and the \(n_{\text{facts}}=300\) layer curve live in `docs/RESULTS.md`. They motivated this protocol. They are not inputs to the v2 verdict.

## Commands

From the repo root, after `pip install -r requirements.txt`. CPU. Each command skips seed files that already exist.

```bash
python3 scripts/run_v2.py --phase positive
python3 scripts/run_v2.py --phase confirmatory
python3 scripts/run_v2.py --phase random
python3 scripts/run_v2.py --phase holdout
python3 scripts/run_v2.py --phase layers --models gpt2
python3 scripts/aggregate_v2.py
```

Logs: `runtime/v2/run_v2.log`. One JSON per seed under `runtime/v2/{confirmatory,random,holdout}/`. Summary: `runtime/v2/summary.json`.

## Erratum (2026-12-01)

The phrase “fp32 mean pool” above is left as written. It names the pool, not the weight dtype. Model weights load in fp16 (`dtype=torch.float16` in `load_causal_model`). Only the pooling is fp32. The frozen pre-registration sentence in `docs/PREREG_v2.md` that says “fp32” is likewise unchanged; this note is the correction. See `docs/LEACE.md`.
