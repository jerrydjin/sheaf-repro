# Framing

The headline numbers reproduce. The paper's LEACE baseline in the official code is the identity, so the headline +17.1 pp over LEACE compares against a vacuous baseline. Full ZCA is a stronger simple baseline we added. It is not an attribution of that gain.

**Problem type: official-code bug.** `vendor/gluing-lc/experiments/utils/leace.py` lines 17–19, at commit `3b5f5b613c469ca54efb5a871ae8f3bf03a162d8`, label `z = 0` as a permutation of the same rows as `z = 1`. The only caller in that code is `vendor/gluing-lc/experiments/retrieval.py` line 73. `concept-erasure` 0.2.4 `concept_erasure/leace.py` line 203 then drops singular values that are not greater than `svd_tol` 0.01. The stored eraser change has numerical rank 0. Table 2 already prints Full = LEACE-full. Detail: `docs/LEACE.md`.

Contributions 2 (the spectral-complement ablation) and 3 (harmonic-mass fragility) were not tested.

Numbers below are recomputed by `scripts/headline_contrasts.py` from `runtime/v2/summary.json`, `runtime/v2_leace/summary.json`, `runtime/v3_table2/summary.json`, and `runtime/v3b_gated/summary.json`. Confirmatory seeds unless a split is named. The paper cells they are compared with are the hard-coded Table 2 values from page 7 of arXiv:2610.17117v3, not a parse of the PDF.

- Authors'-edge sheaf minus raw (LEACE-full, which matches raw item for item): mean **16.48 pp** across the eight Table 2 models. The paper's mean is **+17.1 pp**.
- GPT-2 LEACE-full is **44.03** [42.60, 45.53], which covers the paper's **43.1**.
- Full ZCA minus the swept sheaf, both splits, eight models: **11.00 to 21.20 pp**. This is a stronger simple baseline. It does not say why the sheaf beat LEACE.
- Swept sheaf minus ZCA at 20 dimensions, both splits: **35.16 to 55.08 pp**. That 20D arm (`harness/v2_run.py` lines 116–126) is a weak baseline.
- Largest absolute gap versus a Table 2 cell: OLMo-2-7B hold-out H⁰, **+4.99 pp** (87.79 versus 82.8). Every stored comparison is inside 5 pp. A claim of "within ~2 pp" does not fit this cell.

The pre-registered whitening rule still labels each model when the full-ZCA minus sheaf interval sits above 0 on both seed splits. That stored label is about the whitening contrast. It is not the +17.1 headline.

## Disclosure

- **v1.** `docs/PREREGISTRATION.md` and the first result file `runtime/results/whitening_harness_20261130T090037Z.json` land in the same commit, `e44da0e`, which is on `main`.
- **v2.** The exploratory sweep is `6c11c90`. The v2 pre-registration is `e538e90`, the next science commit after that sweep. Both are on `main`. The v2 runs come after `e538e90`.
- **v3.** The addendum was written as `99407f9` on branch `v3-table2-ungated`. That SHA is not on `main`. GitHub squash-merged the branch as `4dbccdb` (`#9`), so on `main` the addendum text and the v3 results share one commit.
- **v3b.** The addendum was written as `4b04eb0` on branch `v3b-gated-table2`. That SHA is not on `main`. The squash is `871a295` (`#10`). The Llama results are a later squash, `b0807c8` (`#11`), and they do not change the addendum.
- **These commit times are author-controlled.** A timestamp on a commit we authored is not a third-party check that the text was frozen before the run.
- **Precision.** Weights load in fp16 and only the pool is fp32. The official loader defaults to 4-bit (`vendor/gluing-lc/experiments/utils/retrieval.py` line 49, `quantize='4bit'`). Every run here was fp16. The 4-bit setting was not run.
- **Hold-out.** Seeds 100–109 use the same CounterFact loader and the same 500-fact pool as seeds 0–9. The seed changes which facts are drawn and how they split. It is not a second corpus.
- **Random weights.** On the four v2 architectures, full ZCA is still 79.16–94.67% with randomly initialized weights (`runtime/v2/summary.json`, `random_M_minus_B0.<model>.accuracies_mean.B3_full`). Whitening saturates without pretrained semantics.
- **20D ZCA.** The arm keeps the top 20 right singular vectors of the whitened train rows (`harness/v2_run.py` lines 116–126). The sheaf beats it by 35.16–55.08 pp, so it is a weak baseline in this comparison.
- **Table 2.** The cells we compare against are hard-coded from Table 2, page 7 of the arXiv v3 PDF.
- **Seed 42.** v3 and v3b each log the paper's seed as one seed per model. It is not an input to a rule. v2 does not include seed 42.
- **Not tested.** Contribution 2, the spectral-complement ablation, and contribution 3, harmonic-mass fragility, were not run.

## Author's note

Left blank for Jerry to write in his own words.
