# Bundled Run Logs Index

Copied from `logs/`, `runtime/v2/run_v2.log`, `runtime/v2_leace/modal_run.log` (absolute workspace path prefixes replaced with `[redacted-path]`), and `runtime/v2/layers_oom.json`.

## Failed runs included

- `run_20261130T085902Z.log`: FAILED seed 0: AttributeError ('numpy.ndarray' object has no attribute 'numpy')
- `run_20261130T085939Z.log`: FAILED seed 0: AttributeError ('numpy.ndarray' object has no attribute 'numpy')
- `run_20261130T090809Z.log`: FAILED seeds 0-4: UnboundLocalError (local variable 'model' before assignment)
- `layers_oom.json`: FAILED layer-phase attempts: 3 OOM-kills before prompt-map concatenation fix
- Also see `../traces/v3_table2/cli_logs/full.log` (first v3 full launch stopped after 7B float32 `linalg.eigh` error) and `../traces/v3b_gated/cli_logs/gated.log` (first v3b launch skipped Llama models with HTTP 403 while licences were pending).

## All files in `logs/`

| File | Size (bytes) | Status note |
| --- | ---: | --- |
| `exploratory_suite.log` | 6624 | run log |
| `full_run_cpu.log` | 1164 | run log |
| `layer_curve_rerun.log` | 437 | run log |
| `layers_oom.json` | 815 | FAILED layer-phase attempts: 3 OOM-kills before prompt-map concatenation fix |
| `leakage_rerun_seed0.log` | 576 | run log |
| `modal_run.log` | 29994 | run log |
| `random_weights_run.log` | 275 | run log |
| `run_20261130T085902Z.log` | 866 | FAILED seed 0: AttributeError ('numpy.ndarray' object has no attribute 'numpy') |
| `run_20261130T085939Z.log` | 851 | FAILED seed 0: AttributeError ('numpy.ndarray' object has no attribute 'numpy') |
| `run_20261130T090008Z.log` | 1777 | run log |
| `run_20261130T090037Z.log` | 8784 | run log |
| `run_20261130T090809Z.log` | 4207 | FAILED seeds 0-4: UnboundLocalError (local variable 'model' before assignment) |
| `run_20261130T091420Z.log` | 10476 | run log |
| `run_20261130T091953Z.log` | 2166 | run log |
| `run_v2.log` | 7525 | run log |
