# Sheaf whitening falsification (arXiv:2610.17117)

Minimal reproduction scaffold for **whitening-as-falsification** claims in arXiv [2610.17117](https://arxiv.org/abs/2610.17117).

## Arms

| Arm | Method (config) | Role |
|-----|-----------------|------|
| **M** | `sheaf_h0` | Main hypothesis: sheaf / H⁰-style map |
| **B0** | `identity` / `random_subspace` | Trivial or random baseline |
| **B1** | `pca_top` | Unwhitened top-PCA subspace |
| **B2** | `leace` (placeholder) | LEACE- or similar erasure baseline |
| **B3** | `whitened_pca` | Whitened PCA contrast |

## Modes

- **pretrained**: frozen backbone; numbers in `artifacts/results_pretrained.json`
- **random_weights**: untrained weights; numbers in `artifacts/results_random_weights.json`

## Controls

Seeds, `n_facts`, and arm→method mapping live in `config.yaml`. Pre-registered pass/fail rules: `verdict_prereg.yaml`. Post-hoc contrast **B3 > M**: `exploratory.yaml`.

## Run

```bash
python -m experiments.sheaf.run --config experiments/sheaf/config.yaml
```

Leakage checks: `leakage_audit.py` (stub).