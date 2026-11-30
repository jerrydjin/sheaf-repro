# Results — Sheaf whitening falsification harness

**Runs:** CPU, `n_facts=500`, split seeds `0–4`, GPT-2 fp32 mean pool layer 8.  
**Artifacts:** `runtime/results/whitening_harness_20261130T090037Z.json` (pretrained), `whitening_harness_20261130T091420Z.json` (random weights).  
**Logs:** `logs/full_run_cpu.log`, `logs/random_weights_run.log`, `logs/leakage_rerun_seed0.log`.

---

## Primary verdict (pre-registered §5)

**Label: `inconclusive`**

| Check | Outcome |
| --- | --- |
| Table 2 reproduction | **`reproduced`** — M **86.5%** (paper 85.3%), B0 **44.7%** (paper 43.1%), both within ±5 pp (means over seeds 0–4). |
| Falsified-as-stated (B3 within 10 pp of M or CI overlap) | **No** — \|M − B3\| ≈ **11.7 pp**; bootstrap 95% CIs **do not** overlap. |
| Claim holds (M − B3 > 20 pp, separated CIs) | **No** — B3 is **above** M, not below. |

Official wording from `harness/verdict.py`:  
`gap=-11.65, ci_overlap=False, separated=True`

Do **not** relabel this outcome; it follows the fixed verdict lines from pre-registration v1.

---

## Post-hoc observation (exploratory only)

*Not part of the pre-registered verdict lines.*

On **pretrained** GPT-2, **B3 (ZCA-whitened full state)** reaches **98.1% ± 1.3%** hard same-relation retrieval, **above** **M (H⁰ 20D)** at **86.5% ± 2.7%** by about **11.7 pp**, with **non-overlapping** per-seed bootstrap 95% CIs (pooled). Pre-registration anticipated falsification if whitened full state *matched* sheaf performance, not if whitening *exceeded* sheaf. This pattern is noted for interpretation and Space copy only; it does **not** change the primary verdict.

McNemar M vs B3 across seeds: B3 wins a large share of paired queries (see per-seed JSON).

---

## B3 leakage sensitivity

**Question:** Could B3 ≈ 98% come from fitting whitening on held-out centroid/query embeddings?

**Code audit + runtime check:**

- `mean`, `std`, and ZCA `cov` are fit on `H_tr` = **train-fact paraphrases only** (`harness/run_seed.py` → `_train_matrix_from_prompts`, `data.train_ids` only).
- **ε** is chosen on a **train-only** pseudo-retrieval split (`build_centroid_query_split(facts, train_ids, …)`).
- Held-out test centroids/queries are **only transformed**, never appended to the fit matrix.
- `harness/leakage_audit.py` asserts zero test-fact prompts in the fit set; recorded per seed as `whitening_leakage_audit`.

**Rerun after audit instrumentation (seed 0, pretrained):** B3 **99.08%** vs original seed 0 **99.08%** (`runtime/results/whitening_harness_20261130T091953Z.json`). **No code change was required**; B3 was not inflated by eval leakage.

---

## Final table (means ± sd across seeds 0–4)

| Arm | Paper % | Pretrained GPT-2 % | Random-weights GPT-2 % |
| --- | --- | --- | --- |
| **M** (H⁰ 20D) | 85.3 | **86.5 ± 2.7** | **49.0 ± 2.3** |
| **B0** (raw full) | 43.1 | **44.7 ± 6.3** | **46.5 ± 1.5** |
| **B1** (mean-centered) | — | **27.3 ± 3.3** | **48.1 ± 1.7** |
| **B2** (per-dim z-score) | — | **72.4 ± 4.5** | **48.9 ± 2.2** |
| **B3** (ZCA full) | — | **98.1 ± 1.3** | **80.9 ± 2.6** |

Random-weights control: all arms near chance on M/B0/B1/B2 (~46–49%), while B3 remains high (~81%) — consistent with geometry learning from **train-only** second-order stats even when representation quality is uninformative.

---

## Commit

`cbf3786c3fd8f0cdb2b4d58f6b8ea6f0679ba8d4`