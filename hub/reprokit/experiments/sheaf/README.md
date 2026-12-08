# Sheaf whitening falsification (arXiv:2610.17117)

Minimal reproduction scaffold for **whitening-as-falsification** claims in arXiv [2610.17117](https://arxiv.org/abs/2610.17117).

## Arms

| Arm | Method (config) | Role |
|-----|-----------------|------|
| **M** | `sheaf_h0` | Main hypothesis: sheaf / H⁰-style map |
| **B0** | `identity` | Raw full state |
| **B1** | `center` | Subtract train mean (`harness/arms.py`) |
| **B2** | `per_dim_zscore` | Per-dimension z-score. Not LEACE |
| **B3** | `zca` | Train-only full-state ZCA |

`LEACE_preserved_diagnostic_not_run`: the v1 and v2 summary files this replay reads do not store a LEACE accuracy. `runtime/v2_leace/summary.json` and the v3 summaries do. On those files the official eraser is the identity.

## Modes

- **table2**: all 8 Table 2 models. GPT-2 from `runtime/v2/summary.json`, Phi-2, Mistral-7B, OLMo-2-7B and Qwen-2.5-7B from `runtime/v3_table2/summary.json`, Gemma-2-9B, Llama-2-7B and Llama-3-8B from `runtime/v3b_gated/summary.json`. The replay prints the stored full-ZCA minus sheaf intervals.
- **v2**: `runtime/v2/summary.json`, frozen `12956d382d43`. Four models, of which only GPT-2 is in Table 2. Confirmatory and hold-out B3 full − M CIs are stored there. No leakage-audit record.
- **pretrained** (v1): `runtime/results/whitening_harness_20261130T090037Z.json` (GPT-2, seeds 0–4, verdict `inconclusive`)
- **random_weights** (v1): `runtime/results/whitening_harness_20261130T091420Z.json`

## Controls

Seeds, `n_facts`, and arm→method mapping live in `config.yaml`. Pre-registered pass/fail rules: `verdict_prereg.yaml`. Post-hoc contrast **B3 > M**: `exploratory.yaml`.

## Run

```bash
python -m experiments.sheaf.run --config experiments/sheaf/config.yaml
python -m experiments.sheaf.run --mode table2
```

Leakage checks: `leakage_audit.py` calls `harness.leakage_audit.audit_train_stats_source`. The published JSON does not include an audit record.