# Framing

Headline numbers reproduce; the attribution does not — the gain is explained by whitening against a no-op baseline.

**Problem type: official-code bug.** `vendor/gluing-lc/experiments/utils/leace.py` fits LEACE on the train rows against a seeded permutation of those same rows. The two classes are the same points, the cross-covariance is zero, and `concept-erasure` drops the empty direction, so the eraser returns its input. Table 2 of the paper prints Full = LEACE-full on every architecture, which is what that code produces. The prose that calls this a non-trivial preserved subspace does not match the code. It is not a separate arithmetic error in the published table.

Numbers below are recomputed by `scripts/headline_contrasts.py` from `runtime/v2/summary.json`, `runtime/v2_leace/summary.json`, `runtime/v3_table2/summary.json`, and `runtime/v3b_gated/summary.json`. Confirmatory seeds unless a split is named.

- Authors'-edge sheaf minus raw (LEACE-full, which matches raw item for item): mean **16.48 pp** across the eight Table 2 models. The paper's mean is **+17.1 pp**.
- GPT-2 LEACE-full is **44.03** [42.60, 45.53], which covers the paper's **43.1**.
- Full ZCA minus the swept sheaf, both splits, eight models: **11.00 to 21.20 pp**.
- Swept sheaf minus ZCA at 20 dimensions, both splits: **35.16 to 55.08 pp**.
- Largest absolute gap versus a Table 2 cell: OLMo-2-7B hold-out H⁰, **+4.99 pp** (87.79 versus 82.8). Every stored comparison is inside 5 pp. A claim of "within ~2 pp" does not fit this cell.

The pre-registered whitening rule still labels each model "falsified" when the full-ZCA minus sheaf interval sits above 0 on both seed splits. That label is about the whitening contrast. It is not a failure of the +17.1 headline, and this repo does not call the paper fully falsified.

## Disclosure

- **v1.** `docs/PREREGISTRATION.md` and the first result file `runtime/results/whitening_harness_20261130T090037Z.json` land in the same commit, `e44da0e`, which is on `main`.
- **v2.** The exploratory sweep is `6c11c90`. The v2 pre-registration is `e538e90`, the next science commit after that sweep. Both are on `main`. The v2 runs come after `e538e90`.
- **v3.** The addendum was written as `99407f9` on branch `v3-table2-ungated` before the GPU jobs. That SHA is not on `main`. GitHub squash-merged the branch as `4dbccdb` (`#9`), so on `main` the addendum text and the v3 results share one commit.
- **v3b.** The addendum was written as `4b04eb0` on branch `v3b-gated-table2` at 14:23:30 UTC, before the first GPU job at 14:24:11 UTC. That SHA is not on `main`. The squash is `871a295` (`#10`). The Llama results are a later squash, `b0807c8` (`#11`), and they do not change the addendum.
- **Precision.** Weights load in fp16 and only the pool is fp32. The upstream loader's default is `quantize='4bit'`. If the paper's 7B and 9B rows used that default, part of the remaining gap could come from it. That setting was not run.
- **Hold-out.** Seeds 100–109 use the same CounterFact loader and the same 500-fact pool as seeds 0–9. The seed changes which facts are drawn and how they split. It is not a second corpus.
- **Random weights.** On the four v2 architectures, full ZCA is still 79.16–94.67% with randomly initialized weights (`runtime/v2/summary.json`, `random_M_minus_B0`). Whitening saturates without pretrained semantics.
- **Seed 42.** v3 and v3b each log the paper's seed as one seed per model. It is not an input to a rule. v2 does not include seed 42.

## Author's note

Left blank for Jerry to write in his own words.
