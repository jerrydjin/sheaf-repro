# Pre-registration v2 (confirmatory)

Written and committed **before** any v2 run. v1 (`docs/PREREGISTRATION.md`, verdict **`inconclusive`**) is unchanged and stays on record. v1 numbers are not inputs to these rules.

Exploratory multi-model results already exist under `runtime/exploratory/`. They motivated this protocol. They do **not** decide the v2 verdict. The verdict uses only runs launched after this file’s commit, under the config below.

## Claim (quoted)

Paper: arXiv 2610.17117, HTML v3, “Content from the kernel”:

> Sheaf \(H^{0}\) at 20 dimensions beats LEACE’s preserved subspace at full hidden dimension on held-out CounterFact retrieval across eight architectures (mean \(+17.1\) pp; \(85.3\%\) vs. \(43.1\%\) on GPT-2).

Table 2 (same source) reports that pair for GPT-2 as hard same-relation top-1, \(k=20\), 70/30 fact split, \(n_{\text{test}}=150\): **Full = 43.1**, **\(H^{0}\) = 85.3**, and Full equals LEACE-full (43.1). The hackathon claim (row 883) is that comparison. The mechanistic reading under test is: the 20-dimensional sheaf subspace beats the full state because of sheaf structure, not because raw cosine is a weak metric.

## What must be true if that reading holds

Authors’ setup, frozen: GPT-2-class causal LM, fp32, mean pool, layer \(\lfloor 0.67 L \rfloor\), \(k=20\), joint-PCA edge dim 128 unless the validation sweep below replaces it, CounterFact 500 facts, 70/30 by fact, hard same-relation cosine retrieval. Fit on train facts only.

**P1. Matched dimension.** After the steelman below, M beats a 20-dimensional whitened baseline. On a model, P1 holds only if the paired per-item difference \(\delta = \mathrm{acc}(M) - \mathrm{acc}(B3_{20})\) has a 95% CI lower bound **> 0**.

**P2. Full state.** Whitening the full state does not erase M’s advantage. On a model, P2 **fails** if \(\delta = \mathrm{acc}(B3_{\mathrm{full}}) - \mathrm{acc}(M)\) has a 95% CI lower bound **> 0** (B3 beats M).

**P3. Pretrained structure.** The M − B0 gap requires pretrained weights. On a random-init copy of the same architecture, P3 **fails** if \(\mathrm{acc}(M) - \mathrm{acc}(B0)\) has a 95% CI lower bound **> 0.10** (more than 10 percentage points).

**P4. Headline reproduction (GPT-2, authors’ edge dim 128, not the swept value).** Mean M across seeds is within 5 points of 85.3 and mean B0 within 5 points of 43.1. This is the v1 reproduction check. It does not by itself support the mechanistic reading.

## Steelman (frozen before fitting)

Inner split, train facts only, never test facts or test labels:

- Hold out 30% of **train** facts as validation (`seed + 17` permutation).
- Fit M on the other train facts for `edge_dim ∈ {32, 64, 128, 256}`, `k = 20` fixed.
- Pick the edge dim with highest validation hard-retrieval accuracy. Ties: prefer 128, else the smaller dim.
- Refit that M on **all** train facts. Score test once.

B3 gets less tuning than M (M sees 4 edge dims; B3 sees none):

- \(B3_{\mathrm{full}}\): ZCA of train activations with **one** shrinkage, \(\varepsilon = 10^{-2} \cdot \mathrm{tr}(\Sigma)/d\). No grid.
- \(B3_{20}\): same ZCA, then the top 20 principal components of the whitened train matrix. No extra search.

Authors’ M (`edge_dim=128`) is always logged as `M_authors` and is the only M used for P4. P1 and P2 use the validation-chosen M (`M`).

Models (all four required): `gpt2`, `gpt2-medium`, `EleutherAI/pythia-160m`, `EleutherAI/pythia-410m`.

## Seeds, CI, tests

**Confirmatory seeds:** 0–9 (10 seeds). **Hold-out seeds:** 100–109. Hold-out seeds were not used in v1 or in `runtime/exploratory/`. No rule above is changed after seeing them.

**Paired CI.** For one seed, items are test queries that have at least two same-relation candidates. For a contrast of two arms, the item score is \(c_i = \mathbf{1}[\text{arm A correct}] - \mathbf{1}[\text{arm B correct}]\). Draw 2000 item-level bootstrap replicates (seed `1000 + split_seed`). Across the 10 seeds, the reported estimate is the mean of the 10 seed means. The 95% CI is the 2.5 and 97.5 percentiles of \(\mathrm{mean}(r_1,\ldots,r_{10})\) where \(r_s\) is a random replicate from seed \(s\)’s bootstrap vector (5000 outer draws, RNG seed 2026).

**McNemar.** Exact two-sided McNemar on the paired item outcomes, pooled by summing discordant counts across the 10 seeds (each query stays inside its seed; we sum the \(b_{01}, b_{10}\) counts). Contrasts: M vs \(B3_{\mathrm{full}}\), M vs \(B3_{20}\), M vs B0.

**Effect size.** Paired risk difference (the CI estimand, in percentage points) and Cohen’s \(h = 2\arcsin\sqrt{p_A} - 2\arcsin\sqrt{p_B}\) on the mean accuracies.

**Holm.** One family: those 3 contrasts × 4 models = 12 McNemar p-values, Holm at α = 0.05. A second family, exploratory relative to P1–P3 but multiplicity-controlled as requested: GPT-2 layers \(0 \ldots L-1\), confirmatory seed 0 only, McNemar M vs \(B3_{\mathrm{full}}\) and M vs \(B3_{20}\) (authors’ edge dim, to limit a second sweep), Holm within that family. Layer tests do not flip P1–P3.

## Decision rule (v2 verdict)

Apply to confirmatory seeds 0–9 first.

- **Falsified:** P2 fails on **at least 3 of 4** models (B3_full − M CI lower bound > 0), **and** the hold-out seeds 100–109 show the same pattern on at least 3 of 4 models. Holm is reported; it does not replace this CI rule.
- **Supported:** P1 holds and P2 does not fail, on at least 3 of 4 models, **and** P3 does not fail on at least 3 of 4 random-init models, **and** the hold-out agrees on P1 and P2 for at least 3 of 4 models.
- **Inconclusive:** anything else, including a confirmatory falsification that the hold-out does not repeat, or a run that does not finish all four models.

P4 is reported beside the verdict. If P4 fails, write `not_reproduced` on the headline check and still apply the rule above to the mechanistic claim.

v1 stays **`inconclusive`**. Do not relabel it.

## Controls (must be logged; they do not flip the labels above)

- **Shuffled-label negative control** (GPT-2, seeds 0–4): permute test query fact ids with RNG `seed + 99` before scoring. Every arm’s accuracy CI must cover the analytic chance \(\mathrm{mean}_i 1/|C_i|\). If any arm’s CI lies entirely above chance, the control **fails** and the verdict is forced to **inconclusive**.
- **Random-init models:** same four architectures, seeds 0–9, authors’ edge dim (no sweep). Used for P3.
- **Positive control:** synthetic paired retrieval, no language model. \(d=64\), 80 facts, 4 paraphrases, a shared 20-dimensional signal plus one noise coordinate with 25× the signal scale. Score raw cosine vs projection onto the planted 20 directions (the oracle subspace, not sheaf H⁰). The control **passes** only if oracle − raw has a paired 95% CI lower bound > 0. If it fails, the verdict is forced to **inconclusive**.

## Config hash

Every v2 JSON stores `config_sha256` = SHA-256 of the canonical JSON of its frozen config (sorted keys, no results). Figures cite that hash. No figure without a logged run.

## Erratum (2026-12-01)

The frozen sentence in “What must be true if that reading holds” is unchanged, including the word “fp32”. That word does not describe the weight dtype that was loaded. `load_causal_model` loads the model weights in fp16 (`dtype=torch.float16`). Only the mean pool is fp32 (`fp32_pool=True`). The decision rules in this file are unchanged. Detail is in `docs/LEACE.md`.

> Note (added after the original run, text above unchanged): the current verdict for the paper's Table-2 headline is in docs/VERDICT.md; the label above is the historical label of this pre-registration.
