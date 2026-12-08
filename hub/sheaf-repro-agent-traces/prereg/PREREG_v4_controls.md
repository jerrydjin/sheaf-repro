# Pre-registration addendum: v4 controls

Written and committed before any control run. Nothing here is tuned on results; the decision readings below are fixed now.

## Context and scope

`docs/PREREG_v4_real_leace.md` found that against a working LEACE (`concept_erasure.LeaceFitter`, float64, pair concept = authors' Table 6 `fit_pair_eraser` construction) the 8-model H0(20D) - LEACE-full gap is ~10 pp instead of the paper's 17.1, while canonical-vs-other and relation concepts give ~14.4 and ~16.2 pp. A real, rank-1 LEACE lifts GPT-2 full-state accuracy 44 -> 62 and Llama-2-7B 69 -> 80. An adversarial review asked: is that lift specific to the erased concept, or a generic effect of editing one direction of an anisotropic space, and why does the gap depend on the concept?

These controls are explanatory and descriptive. They do NOT change, re-open, or re-score the v4 verdict.

## Fixed protocol and budget

- **Models:** `gpt2` and `meta-llama/Llama-2-7b-hf` only.
- **Seeds:** confirmatory 0-4 and hold-out 100-104 (a subset of the v4 seeds; same encoding, 70/30 split by fact, hard same-relation top-1 cosine scorer, layer floor(0.67 L), fp16 weights, pinned revisions from `harness/v3_config.py`, software pins as v4, one A10G per model on Modal app `sheaf-v4-controls`, volume `sheaf-v4-controls-artifacts`). Seeds run confirmatory first, then hold-out.
- **Pairing and dtype:** every arm is computed in the same process per seed, so contrasts are paired item by item. Every `LeaceFitter` fit is float64 unless stated.
- **Budget:** hard stop at $1.00 for this work (est. from wall clock x published Modal rates, like v4) and combined hackathon spend (`leela-*`/`sheaf-*`/`bdlru-*` apps) must stay below $59; if the cap is hit the run stops and reports what finished; nothing is rerun to improve a result.

## Arms

All arms are scored at full hidden dimension with cosine unless stated. Reference arms recomputed in-process per seed: `B0` = raw full state; `M_authors` = the paper's H0 20D arm; `LEACE_pair_full` = the v4 primary arm, recomputed in-process and expected to match the stored v4 per-seed accuracy up to the fp16 nondeterminism seen in v4 parity.

- **C1 `LEACE_pair_orth`:** `concept_erasure` `LeaceFitter` `method='orth'` on the same primary pair-concept fit rows (orthogonal rank-1 projection; no inverse-covariance weighting).
- **C2 `LEACE_pair_noaffine`:** `method='leace'` with `affine=False` on the same rows (removes the origin shift to the fit mean).
- **C3 `B0_centered`:** raw cosine after subtracting the mean of the primary pair-concept fit rows from queries and centroids (an origin shift only; no concept).
- **C4 `B0_rm_top1`, `B0_rm_top2`:** raw cosine after projecting out the top-1 / top-2 principal directions of the mean-centred train pair-A rows `H_a` (applied to uncentred vectors; no concept, no labels).
- **C5 `B0_rm_mean_dir`, `B0_rm_random1`:** `B0_rm_mean_dir` projects out the single direction of the fit-row mean (the 'massive activation' direction); `B0_rm_random1` projects out one random unit direction (fixed RNG per seed).
- **C6 `LEACE_para_only`:** a non-overlapping paraphrase-only concept: z = 1 for expressions 1 and 2 of every train fact, z = 0 for expression 0 of every train fact, each row used once (no replacement, no duplicated rows; unlike the primary concept in which every expression-0 row also appears among the positives and negatives are drawn with replacement).
- **C7 `LEACE_pair_authors_n200`:** the authors' own `fit_pair_eraser` and `random_first_paraphrases` from `vendor/gluing-lc/experiments/utils/leace.py`, unchanged, with 200 positive rows (the first 200 rows of `H_a`) and 200 negatives, float32 as upstream (float64 only if torch `eigh` fails) - tests fit-set size (authors' Table 6 uses 120 pairs).
- **C8 Context arms:** recomputed on the same seeds: `LEACE_canon_full` (canonical-vs-other) as in v4.
- **Table-6 exact:** for each of the two models run the authors' unchanged `experiments/retrieval.py::LeaceTemplated` (60 templated facts, 5 paraphrases, `layer_frac` 0.67, `k` 20, `n_train_pairs` 200; in-sample, as in the paper) once, and report `Full`, `H0_sheaf_20d`, `LEACE_preserved` for easy and hard lookup next to the paper's Table 6 row for GPT-2 (Full 85.3, H0 95.7, LEACE preserved 85.0). Llama-2-7B is not in the paper's Table 6.

## Diagnostics (per eraser / arm / seed)

- Relative query change `||x - e(x)|| / ||x||`.
- For each eraser: dominant edit direction (top right singular vector of the matrix of query edits), ratio of the second to the first singular value (rank-1 check), and its `|cosine|` with the fit-row mean direction and with the top PC of `H_a`.
- Held-out erasure check (out of sample, on held-out test-fact prompts, whose expression index is known from the dataset): class-mean gap relative to mean norm before/after erasure and a 5-fold fact-grouped CV AUC of a standardised L2 logistic probe on the held-out rows before/after erasure, for the paraphrase labels (expression in {1,2} vs 0) for the pair and `para_only` erasers and for the canonical labels (expression 0 vs others) for the canonical eraser.
- Fit/eval activation-row-hash overlap audit recorded per seed (v4 per-seed files do not contain it).

## Fixed readings

All values use `pp` = percentage points, with paired item bootstrap CIs on 5 seeds per split like v4 plus per-seed values. With only 5 seeds per split, nothing is a significance claim.

- **R1 Concept-specific or generic?** Let `L = acc(LEACE_pair_full) - acc(B0)`. If any no-concept arm (C3, C4, C5) reaches `acc >= acc(LEACE_pair_full) - 1 pp` on a model in both splits, then the lift of the working LEACE over raw cosine on that model is NOT concept-specific: the paper's Full baseline is weak because of a dominant direction, and 'the gap to LEACE' mostly measures how weak raw cosine is. If every no-concept arm is more than 5 pp below, the lift is concept-specific. In between: inconclusive.
- **R2 Oblique vs orthogonal:** if `|acc(C1) - acc(LEACE_pair_full)| <= 2 pp` the inverse-covariance (whitening-based) weighting is not what drives the lift; if C1 is more than 5 pp below, it is.
- **R3 Origin shift:** if C2 is within 2 pp of `LEACE_pair_full` the affine origin shift is not the driver; if C2 is more than 5 pp below, it is.
- **R4 Why the gap depends on the concept:** compare C6, the primary arm, and canonical. If C6 is within 2 pp of the primary arm, the overlap/duplication quirk of the authors' recipe is not what separates the primary concept from the canonical one; if C6 is within 2 pp of the canonical arm instead, the primary concept's strength depends on that quirk. Also report the cosine of each concept's edit direction with the fit-row mean direction and the top PC and the edit size, as descriptive evidence.
- **R5 Fit size:** C7 vs the primary arm (`n=1050` rows) - report only.
- **R6 Table 6:** if the GPT-2 templated run reproduces the paper's LEACE preserved within 3 pp of Full (as the paper reports 85.0 vs 85.3) while the CounterFact lift is large, the lift is specific to the CounterFact fit/eval distribution (mixed prompt formats), not a property of LEACE in general. If not reproduced, say so.
- **R7 Held-out erasure:** report; a held-out class-mean gap after erasure above 20% of the before-gap means the in-sample eraser does not generalise to held-out rows, which weakens (not removes) the v4 reading of the arm as 'a LEACE'.

No new verdict label is produced. The v4 label ('fails' for the primary concept, 'supported' for canonical and relation) is unchanged whatever these controls show. Any reading that contradicts the v4 narrative will be reported as such.

## Planned outputs

- Per-seed files: `runtime/v4_controls/{confirmatory,holdout}/<model>__seed<N>.json`
- Table-6 runs: `runtime/v4_controls/templated/*.json`
- Summary: `runtime/v4_controls/summary.json` (`scripts/aggregate_v4_controls.py`)
- Report: `docs/V4_CONTROLS.md`
