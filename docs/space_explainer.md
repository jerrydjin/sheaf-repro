# Sheaf whitening falsification — Space explainer (draft for Michael)

**Paper:** [Gluing Local Contexts into Global Meaning](https://arxiv.org/abs/2610.17117) (arXiv 2610.17117)  
**Claim under test (hackathon row 883, Table 2, p.7):** On GPT-2, 20-dimensional sheaf \(H^0\) reaches **85.3%** top-1 hard same-relation CounterFact retrieval vs **43.1%** for the **full** hidden state (\(n_{\text{test}}=150\)).

## What we are testing

The paper’s “Full” baseline is **raw cosine** on uncentered activations. A few high-variance (“rogue”) dimensions can dominate cosine. The paper whitens **PCA-20** (W-PCA) but not the full state. Our falsification arm **B3** applies **ZCA whitening on the full hidden state** (train covariance + \(\varepsilon I\), \(\varepsilon\) chosen on train facts only).

## Arms (same activations, same 70/30 fact split per seed)

| ID | Method |
| --- | --- |
| **M** | Sheaf \(H^0\), 20D (paper method) |
| **B0** | Full state, raw cosine (paper baseline) |
| **B1** | Full state, mean-centered (train mean) |
| **B2** | Full state, per-dimension z-score (train stats) |
| **B3** | Full state, ZCA-whitened (\(\varepsilon \in \{10^{-4},10^{-3},10^{-2},10^{-1}\}\cdot \mathrm{tr}(\Sigma)/d\), pick on train) |

Diagnostics (not for verdict): outlier-dimension share, drop top-variance dims, PCA-20, Rand-20, optional **random-weights GPT-2** control.

## Verdict (pre-registered, fixed)

On **means across seeds 0–4**:

- **Reproduced:** M within ±5 pp of 85.3 **and** B0 within ±5 pp of 43.1 (else “not reproduced” on our numbers).
- **Falsified-as-stated:** B3 within 10 pp of M **or** 95% CIs overlap.
- **Claim holds:** \(M - B3 > 20\) pp with **non-overlapping** 95% CIs.
- **Inconclusive:** otherwise. B1/B2 are reported only.

## How to re-run (one script)

```bash
pip install -r requirements.txt
python scripts/run_whitening_harness.py --model gpt2
```

Outputs: `runtime/results/whitening_harness_*.json`, logs in `logs/`. Upstream pin: `vendor/gluing-lc` @ `3b5f5b613c469ca54efb5a871ae8f3bf03a162d8`.

## Suggested Space layout

1. **Summary card** — paper vs ours table, verdict badge, link to JSON artifact.  
2. **Arms diagram** — M vs B0–B3 preprocessing (short bullets above).  
3. **Run logs** — attach `logs/run_*.log` including failures.  
4. **Trace** — Hub dataset path per `docs/trace_layout.md`.

Agent: Cursor Cloud Agent; human checklist: Michael (Space publish, submission form).