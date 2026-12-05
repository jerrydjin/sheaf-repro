# v3 run trace (Table 2 ungated models)

- Agent: Grok Bot (executor subagent), on behalf of Jerry Jin. Run on 5 Dec 2026, 02:45–04:10 UTC.
- Pre-registration addendum: `docs/PREREG_v3_table2.md`, commit `99407f9ee45c5f68cd59c74db1ca7b29cf951113`, committed before any v3 GPU job.
- Compute: Modal workspace `jerrydjin`, app `sheaf-v3`, volume `sheaf-v3-artifacts`, A10G (24 GB), one container per (model, split group).
- Per-seed results: `runtime/v3_table2/{parity,confirmatory,holdout,paper_seed,fp32_check}/`. Per-container logs: `runtime/v3_table2/logs/`.
- CLI logs here (`cli_logs/`) have progress bars stripped and were scanned for credentials (none present). No token values were ever printed.

## Sequence (UTC)

| Time | Step | Outcome |
| --- | --- | --- |
| 02:55 | `--stage parity` (GPT-2 seed 0, v3 code, transformers 4.47.1) | 0 items different from the stored v2 accuracies on all five arms |
| 03:00 | `--stage smoke` (Phi-2 seed 0) | finite activations, layer 21/32, all arms scored |
| 03:02 | `--stage full`, first launch (`cli_logs/full.log`) | Phi-2 finished 21/21 seeds. The 7B models failed in the paper's LEACE fit: torch CPU `linalg.eigh` "Argument 8 has illegal value" at hidden size ≥ 3584. App stopped at 03:10. No 7B result kept from this launch (none was written). |
| 03:10 | Fix: float64 fallback for that one call (commit after the addendum, before the 7B results); `--stage smoke7b` (Mistral seed 0) | ok |
| 03:12 | `--stage full`, second launch (`cli_logs/full2.log`) | all 4 models × 21 seeds; Phi-2 seeds skipped (already on the volume) |
| 03:32 | `--stage fp32` (optional Phi-2 fp32-weight check, seeds 0–9) | the local client was interrupted after 6 seeds; resumed detached, finished seeds skipped |

The full stage, the aggregation (`scripts/aggregate_v3.py`) and the report (`scripts/report_v3.py`) are deterministic given the per-seed JSON.
