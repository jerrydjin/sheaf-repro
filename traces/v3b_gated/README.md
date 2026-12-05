# v3b run trace (gated Table 2 models)

- Agent: Grok Bot (executor subagent), on behalf of Jerry Jin. Run on 5 Dec 2026, 14:23–14:55 UTC.
- Pre-registration addendum: `docs/PREREG_v3b_gated.md`, commit `4b04eb0dced1077040fefefedf1767e65e19d4ff`, committed 14:23:30 UTC, before any v3b GPU job (the first launch was at 14:24:11 UTC).
- Compute: Modal workspace `jerrydjin`, app `sheaf-v3`, volume `sheaf-v3-artifacts`, A10G (24 GB), one container per (model, split group). The Hugging Face token was passed as an in-memory Modal secret built at launch; it is not in any log or file here.
- Per-seed results: `runtime/v3b_gated/{confirmatory,holdout,paper_seed}/`. Per-container logs: `runtime/v3b_gated/logs/`. `cli_logs/gated.log` has progress bars stripped.

## Access (authenticated HEAD of `config.json`, 5 Dec 2026)

| Model | HTTP | State |
| --- | --- | --- |
| `google/gemma-2-9b` | 200 | granted, run |
| `meta-llama/Llama-2-7b-hf` | 403 | "awaiting a review from the repo authors", not run |
| `meta-llama/Meta-Llama-3-8B` | 403 | "awaiting a review from the repo authors", not run |

## Sequence (UTC)

| Time | Step | Outcome |
| --- | --- | --- |
| 14:23:30 | prereg addendum committed | `4b04eb0` |
| 14:24:01 | code commit (config, access check, secret, stages) | `d5169be` |
| 14:24:11–14:28:22 | `--stage smoke_gemma` (Gemma-2-9B seed 0) | fits on the A10G in fp16, finite activations, layer 28 of 42, hidden size 3584, `eager` attention, all arms scored; kept as confirmatory seed 0 |
| 14:28:31 | `--stage gated` (the access check runs at launch) | Gemma run; both Llamas skipped (HTTP 403) |
| 14:43:44 | confirmatory container finished | seeds 0–9 |
| 14:53:03 | hold-out and paper-seed container finished | seeds 100–109 and 42 |

No fp16 non-finite value occurred, so the pre-registered bf16 fallback was not triggered. The paper's LEACE call fell back to float64 on all 21 seeds (hidden size 3584), recorded per seed.

The aggregation (`scripts/aggregate_v3.py --protocol v3b`) and the report (`scripts/report_v3.py --protocol v3b`) are deterministic given the per-seed JSON.

## Cost

Wall-clock estimate of the three finished containers at published rates: $1.04 (`runtime/v3b_gated/summary.json`). Modal's hourly billing report for 5 Dec 2026 shows $1.24 for app `sheaf-v3` in the 14:00 UTC hour, the only hour this batch ran. The billing report is authoritative.
