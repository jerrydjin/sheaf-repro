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

`LEACE_preserved_diagnostic_not_run`: `harness/leace_arm.py` defines `score_leace_preserved`, and no runtime result JSON stores a LEACE accuracy.

## Modes

- **v2** (headline): `runtime/v2/summary.json`, frozen `12956d382d43`, verdict `falsified`. Confirmatory and hold-out B3 full − M CIs are stored there. No leakage-audit record.
- **pretrained** (v1): `runtime/results/whitening_harness_20261130T090037Z.json` (GPT-2, seeds 0–4, verdict `inconclusive`)
- **random_weights** (v1): `runtime/results/whitening_harness_20261130T091420Z.json`

## Controls

Seeds, `n_facts`, and arm→method mapping live in `config.yaml`. Pre-registered pass/fail rules: `verdict_prereg.yaml`. Post-hoc contrast **B3 > M**: `exploratory.yaml`.

## Run

```bash
python -m experiments.sheaf.run --config experiments/sheaf/config.yaml
```

Leakage checks: `leakage_audit.py` calls `harness.leakage_audit.audit_train_stats_source`. The published JSON does not include an audit record.