# Reprokit

CPU replay of the stored summaries. It does not refit a model and it does not launch Modal.

```bash
uv sync --all-extras --dev
uv run reprokit run sheaf --backend cpu --mode v2 --seeds 0
uv run reprokit run sheaf --backend cpu --mode table2 --seeds 0
uv run reprokit run sheaf --backend cpu --mode pretrained --seeds 0
```

`v2` replays `runtime/v2/summary.json` (four models; only GPT-2 is in Table 2) and prints the stored full-ZCA minus sheaf intervals. `table2` reads that file plus `runtime/v3_table2/summary.json` and `runtime/v3b_gated/summary.json` and prints the same contrast for all eight Table 2 models. `pretrained` replays the v1 GPT-2 file and keeps its stored label, `inconclusive`.

The v1 and v2 files this replay reads do not store a LEACE accuracy, so `LEACE_preserved_diagnostic_not_run` stays. `runtime/v2_leace/summary.json` and the v3 summaries do store one: the eraser is the identity. `leakage_audit_passed` stays unset when the summary has no audit record.

The root `LICENSE` is MIT, the same license as `vendor/gluing-lc`. Jerry can replace it with Apache-2.0 if he wants that license instead.

`pytest tests/test_v2_stats.py tests/test_v3_aggregate.py tests/test_leace_v2.py` needs the science stack in `requirements.txt` (torch, transformers, concept-erasure). The GitHub workflow runs the CPU replay tests from this package.
