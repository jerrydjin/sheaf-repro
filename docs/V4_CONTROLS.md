# v4 controls: why a working LEACE lifts raw cosine

## Purpose and scope

These controls test why the working pair-concept LEACE in v4 (`docs/V4_REAL_LEACE.md`) lifts raw full-state cosine accuracy on CounterFact (`+18.02 / +19.02` pp on GPT-2, `+10.76 / +12.23` pp on Llama-2-7B across 10 seeds) and why the H⁰-minus-LEACE gap depends on which concept is erased. They are explanatory and descriptive only, pre-registered before any control run in `docs/PREREG_v4_controls.md`, and do not change, re-open, or re-score the v4 label (`fails` on the primary pair concept; `supported` on canonical and relation). Scope is two models (`gpt2` and `meta-llama/Llama-2-7b-hf`), 5 confirmatory seeds (`0–4`) and 5 hold-out seeds (`100–104`), paired item by item in-process; with 2 models and 5 seeds per split, nothing here is a statistical significance claim.

## Run facts

- **Infrastructure:** Modal app `sheaf-v4-controls`, volume `sheaf-v4-controls-artifacts`, one NVIDIA A10G per model.
- **Commits:** pre-registration `94ec5fe` (committed and pushed before any control run); harness, Modal runner, aggregator, and tests `1c68a61`.
- **Completion:** `gpt2` and `meta-llama/Llama-2-7b-hf` completed all 10 seeds each (5 confirmatory, 5 hold-out; 20/20 seed runs, `n_failed = 0`), with no budget stop (`stopped_budget = false`). Leakage audits recorded `train_test_fact_overlap = 0`, `fit_eval_prompt_text_overlap = 0`, and `fit_eval_row_hash_overlap = 0` on all 20 seeds. Table-6 templated lookup completed on `gpt2` (`templated_status = "ok"`, 1.54 s) and failed on `meta-llama/Llama-2-7b-hf` (`templated_status = "failed"`, upstream float32 `linalg.eigh` error; see R6 below).
- **Estimated cost (from wall clock in `runtime/v4_controls/logs/jobs.jsonl`):** `gpt2` `$0.0422` (`105.96 s`, cap `$0.12`) + `meta-llama/Llama-2-7b-hf` `$0.6277` (`1574.54 s`, cap `$0.70`) = **`$0.6700`** (`$0.67`) total against the `$1.00` cap.
- **Artifacts:** per-seed JSONs in `runtime/v4_controls/{confirmatory,holdout}/`, Table-6 output in `runtime/v4_controls/templated/gpt2.json`, summary in `runtime/v4_controls/summary.json` (`scripts/aggregate_v4_controls.py`), report tables from `scripts/report_v4_controls.py`.

## Tables (from `scripts/report_v4_controls.py`)

### (a) Per-arm accuracy (%)

| Model | Split | Seeds | M_authors | B0 | LEACE_pair_full | LEACE_pair_orth | LEACE_pair_noaffine | B0_centered | B0_rm_top1 | B0_rm_top2 | B0_rm_mean_dir | B0_rm_random1 | LEACE_para_only | LEACE_pair_authors_n200 | LEACE_canon_full |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt2 | confirmatory | 5/5 | 86.44 | 44.66 | 62.17 | 69.13 | 48.31 | 29.46 | 69.86 | 72.37 | 46.90 | 44.70 | 59.92 | 62.17 | 49.06 |
| gpt2 | holdout | 5/5 | 86.21 | 42.96 | 62.48 | 69.46 | 50.58 | 27.95 | 69.01 | 70.15 | 46.70 | 43.00 | 59.96 | 61.90 | 49.62 |
| meta-llama/Llama-2-7b-hf | confirmatory | 5/5 | 83.56 | 70.13 | 80.04 | 82.56 | 66.23 | 33.15 | 85.12 | 87.73 | 71.68 | 70.08 | 76.90 | 79.03 | 73.33 |
| meta-llama/Llama-2-7b-hf | holdout | 5/5 | 82.59 | 69.11 | 80.59 | 82.93 | 61.54 | 32.23 | 83.94 | 86.73 | 71.14 | 69.11 | 78.08 | 79.27 | 73.68 |

### (b) Lift over B0 and H0 gap (pp, item-bootstrap 95% CI)

#### gpt2 — confirmatory (5/5 seeds)

| Arm | Lift over B0 (arm - B0, pp) | H0 gap (M_authors - arm, pp) |
| --- | --- | --- |
| M_authors | +41.78 [+39.54, +44.06] | — (ref) |
| B0 | — (ref) | +41.78 [+39.54, +44.06] |
| LEACE_pair_full | +17.51 [+15.19, +19.85] | +24.26 [+21.99, +26.69] |
| LEACE_pair_orth | +24.47 [+22.33, +26.57] | +17.30 [+15.23, +19.27] |
| LEACE_pair_noaffine | +3.65 [+1.28, +6.10] | +38.13 [+35.64, +40.45] |
| B0_centered | -15.20 [-17.12, -13.27] | +56.98 [+54.72, +59.23] |
| B0_rm_top1 | +25.20 [+23.14, +27.29] | +16.58 [+14.44, +18.73] |
| B0_rm_top2 | +27.72 [+25.62, +29.90] | +14.06 [+12.05, +16.03] |
| B0_rm_mean_dir | +2.25 [+0.97, +3.53] | +39.53 [+37.28, +41.73] |
| B0_rm_random1 | +0.05 [-0.09, +0.23] | +41.73 [+39.50, +43.93] |
| LEACE_para_only | +15.27 [+12.90, +17.73] | +26.51 [+24.33, +28.81] |
| LEACE_pair_authors_n200 | +17.52 [+15.40, +19.57] | +24.26 [+22.07, +26.40] |
| LEACE_canon_full | +4.41 [+2.68, +6.19] | +37.37 [+35.09, +39.58] |

#### gpt2 — holdout (5/5 seeds)

| Arm | Lift over B0 (arm - B0, pp) | H0 gap (M_authors - arm, pp) |
| --- | --- | --- |
| M_authors | +43.26 [+41.08, +45.44] | — (ref) |
| B0 | — (ref) | +43.26 [+41.08, +45.44] |
| LEACE_pair_full | +19.52 [+17.28, +21.78] | +23.73 [+21.48, +25.90] |
| LEACE_pair_orth | +26.51 [+24.35, +28.59] | +16.75 [+14.60, +18.88] |
| LEACE_pair_noaffine | +7.62 [+5.23, +10.03] | +35.64 [+33.39, +38.04] |
| B0_centered | -15.01 [-16.80, -13.00] | +58.26 [+56.09, +60.42] |
| B0_rm_top1 | +26.05 [+23.84, +28.19] | +17.21 [+15.02, +19.33] |
| B0_rm_top2 | +27.19 [+25.07, +29.37] | +16.06 [+13.98, +18.17] |
| B0_rm_mean_dir | +3.74 [+2.50, +5.06] | +39.51 [+37.24, +41.74] |
| B0_rm_random1 | +0.05 [-0.14, +0.28] | +43.21 [+40.99, +45.50] |
| LEACE_para_only | +17.00 [+14.59, +19.40] | +26.25 [+23.96, +28.48] |
| LEACE_pair_authors_n200 | +18.94 [+16.93, +21.00] | +24.32 [+22.17, +26.52] |
| LEACE_canon_full | +6.67 [+4.73, +8.53] | +36.59 [+34.35, +38.92] |

#### meta-llama/Llama-2-7b-hf — confirmatory (5/5 seeds)

| Arm | Lift over B0 (arm - B0, pp) | H0 gap (M_authors - arm, pp) |
| --- | --- | --- |
| M_authors | +13.43 [+11.29, +15.61] | — (ref) |
| B0 | — (ref) | +13.43 [+11.29, +15.61] |
| LEACE_pair_full | +9.92 [+8.10, +11.71] | +3.51 [+1.56, +5.56] |
| LEACE_pair_orth | +12.43 [+10.65, +14.26] | +1.00 [-0.83, +2.87] |
| LEACE_pair_noaffine | -3.90 [-5.96, -1.70] | +17.33 [+15.17, +19.61] |
| B0_centered | -36.98 [-39.36, -34.82] | +50.41 [+48.14, +52.66] |
| B0_rm_top1 | +15.00 [+13.27, +16.65] | -1.57 [-3.35, +0.13] |
| B0_rm_top2 | +17.60 [+15.86, +19.40] | -4.17 [-5.90, -2.34] |
| B0_rm_mean_dir | +1.56 [+0.23, +2.94] | +11.87 [+9.76, +13.94] |
| B0_rm_random1 | -0.05 [-0.14, +0.00] | +13.48 [+11.29, +15.63] |
| LEACE_para_only | +6.77 [+4.81, +8.70] | +6.66 [+4.64, +8.70] |
| LEACE_pair_authors_n200 | +8.91 [+7.43, +10.46] | +4.53 [+2.55, +6.45] |
| LEACE_canon_full | +3.20 [+1.73, +4.71] | +10.23 [+8.08, +12.38] |

#### meta-llama/Llama-2-7b-hf — holdout (5/5 seeds)

| Arm | Lift over B0 (arm - B0, pp) | H0 gap (M_authors - arm, pp) |
| --- | --- | --- |
| M_authors | +13.49 [+11.38, +15.64] | — (ref) |
| B0 | — (ref) | +13.49 [+11.38, +15.64] |
| LEACE_pair_full | +11.49 [+9.62, +13.35] | +2.00 [+0.01, +3.92] |
| LEACE_pair_orth | +13.82 [+12.07, +15.55] | -0.33 [-2.25, +1.65] |
| LEACE_pair_noaffine | -7.57 [-9.72, -5.29] | +21.05 [+18.80, +23.29] |
| B0_centered | -36.87 [-38.99, -34.59] | +50.36 [+47.95, +52.80] |
| B0_rm_top1 | +14.83 [+13.14, +16.52] | -1.34 [-3.28, +0.48] |
| B0_rm_top2 | +17.63 [+15.95, +19.44] | -4.14 [-5.92, -2.31] |
| B0_rm_mean_dir | +2.03 [+0.62, +3.53] | +11.46 [+9.53, +13.52] |
| B0_rm_random1 | +0.00 [+0.00, +0.00] | +13.49 [+11.25, +15.61] |
| LEACE_para_only | +8.97 [+7.01, +10.98] | +4.52 [+2.51, +6.53] |
| LEACE_pair_authors_n200 | +10.17 [+8.65, +11.67] | +3.32 [+1.16, +5.32] |
| LEACE_canon_full | +4.58 [+2.98, +6.17] | +8.91 [+6.79, +11.00] |

### (c) Edit diagnostics (mean over seeds)

#### gpt2 — confirmatory (5/5 seeds)

| Arm | Mean rel. query change | sv2/sv1 | \|cos(edit, mean dir)\| | \|cos(edit, PC1)\| |
| --- | --- | --- | --- | --- |
| LEACE_pair_full | 0.2737 | 3.33e-08 | 0.9835 | 0.9998 |
| LEACE_pair_orth | 0.3129 | 3.38e-08 | 0.9835 | 0.9998 |
| LEACE_pair_noaffine | 0.4989 | 1.11e-08 | 0.9835 | 0.9998 |
| B0_centered | 1.1686 | 2.25e-09 | 1.0000 | 0.9837 |
| B0_rm_top1 | 0.9706 | 1.90e-09 | 0.9837 | 1.0000 |
| B0_rm_top2 | 0.9727 | 2.56e-02 | 0.9848 | 0.9987 |
| B0_rm_mean_dir | 0.9926 | 6.72e-10 | 1.0000 | 0.9837 |
| B0_rm_random1 | 0.0235 | 1.90e-06 | 0.0231 | 0.0224 |
| LEACE_para_only | 0.2803 | 2.27e-08 | 0.9834 | 0.9999 |
| LEACE_pair_authors_n200 | 0.1974 | 4.70e-08 | 0.9833 | 0.9996 |
| LEACE_canon_full | 0.1127 | 5.98e-08 | 0.9824 | 0.9992 |

#### gpt2 — holdout (5/5 seeds)

| Arm | Mean rel. query change | sv2/sv1 | \|cos(edit, mean dir)\| | \|cos(edit, PC1)\| |
| --- | --- | --- | --- | --- |
| LEACE_pair_full | 0.2610 | 3.62e-08 | 0.9835 | 0.9998 |
| LEACE_pair_orth | 0.3161 | 3.17e-08 | 0.9835 | 0.9998 |
| LEACE_pair_noaffine | 0.4376 | 1.16e-08 | 0.9835 | 0.9998 |
| B0_centered | 1.1645 | 2.28e-09 | 1.0000 | 0.9838 |
| B0_rm_top1 | 0.9706 | 1.87e-09 | 0.9838 | 1.0000 |
| B0_rm_top2 | 0.9729 | 2.58e-02 | 0.9849 | 0.9987 |
| B0_rm_mean_dir | 0.9925 | 6.68e-10 | 1.0000 | 0.9838 |
| B0_rm_random1 | 0.0163 | 2.42e-06 | 0.0163 | 0.0197 |
| LEACE_para_only | 0.2663 | 2.48e-08 | 0.9835 | 0.9999 |
| LEACE_pair_authors_n200 | 0.1997 | 4.69e-08 | 0.9829 | 0.9996 |
| LEACE_canon_full | 0.1086 | 6.03e-08 | 0.9824 | 0.9991 |

#### meta-llama/Llama-2-7b-hf — confirmatory (5/5 seeds)

| Arm | Mean rel. query change | sv2/sv1 | \|cos(edit, mean dir)\| | \|cos(edit, PC1)\| |
| --- | --- | --- | --- | --- |
| LEACE_pair_full | 0.3186 | 6.27e-08 | 0.9971 | 0.9999 |
| LEACE_pair_orth | 0.3972 | 4.63e-08 | 0.9971 | 0.9999 |
| LEACE_pair_noaffine | 0.4943 | 1.51e-08 | 0.9971 | 0.9999 |
| B0_centered | 1.2497 | 4.97e-09 | 1.0000 | 0.9975 |
| B0_rm_top1 | 0.9917 | 1.13e-09 | 0.9975 | 1.0000 |
| B0_rm_top2 | 0.9944 | 2.28e-02 | 0.9988 | 0.9987 |
| B0_rm_mean_dir | 0.9956 | 4.64e-10 | 1.0000 | 0.9975 |
| B0_rm_random1 | 0.0090 | 4.59e-06 | 0.0089 | 0.0087 |
| LEACE_para_only | 0.3270 | 3.79e-08 | 0.9971 | 0.9999 |
| LEACE_pair_authors_n200 | 0.1670 | 9.86e-08 | 0.9970 | 0.9998 |
| LEACE_canon_full | 0.1390 | 9.92e-08 | 0.9968 | 0.9998 |

#### meta-llama/Llama-2-7b-hf — holdout (5/5 seeds)

| Arm | Mean rel. query change | sv2/sv1 | \|cos(edit, mean dir)\| | \|cos(edit, PC1)\| |
| --- | --- | --- | --- | --- |
| LEACE_pair_full | 0.3188 | 6.30e-08 | 0.9971 | 0.9999 |
| LEACE_pair_orth | 0.4031 | 4.67e-08 | 0.9971 | 0.9999 |
| LEACE_pair_noaffine | 0.6182 | 1.02e-08 | 0.9971 | 0.9999 |
| B0_centered | 1.2529 | 5.50e-09 | 1.0000 | 0.9975 |
| B0_rm_top1 | 0.9917 | 1.13e-09 | 0.9975 | 1.0000 |
| B0_rm_top2 | 0.9944 | 2.24e-02 | 0.9988 | 0.9987 |
| B0_rm_mean_dir | 0.9956 | 4.67e-10 | 1.0000 | 0.9975 |
| B0_rm_random1 | 0.0115 | 3.19e-06 | 0.0115 | 0.0113 |
| LEACE_para_only | 0.3245 | 3.88e-08 | 0.9971 | 1.0000 |
| LEACE_pair_authors_n200 | 0.1794 | 8.92e-08 | 0.9969 | 0.9998 |
| LEACE_canon_full | 0.1387 | 9.51e-08 | 0.9967 | 0.9998 |

### (d) Held-out erasure diagnostics (mean over seeds)

#### gpt2

| Split | Eraser | Class-mean gap before | Class-mean gap after | Gap ratio | CV AUC before | CV AUC after |
| --- | --- | --- | --- | --- | --- | --- |
| confirmatory | LEACE_pair_full | 0.4289 | 0.0572 | 0.1334 | 0.9981 | 0.7159 |
| confirmatory | LEACE_para_only | 0.4289 | 0.0151 | 0.0351 | 0.9981 | 0.6443 |
| confirmatory | LEACE_canon_full | 0.2606 | 0.0183 | 0.0701 | 0.9732 | 0.6180 |
| holdout | LEACE_pair_full | 0.4331 | 0.0631 | 0.1456 | 0.9981 | 0.6806 |
| holdout | LEACE_para_only | 0.4331 | 0.0237 | 0.0546 | 0.9981 | 0.5983 |
| holdout | LEACE_canon_full | 0.2647 | 0.0194 | 0.0734 | 0.9786 | 0.5840 |

#### meta-llama/Llama-2-7b-hf

| Split | Eraser | Class-mean gap before | Class-mean gap after | Gap ratio | CV AUC before | CV AUC after |
| --- | --- | --- | --- | --- | --- | --- |
| confirmatory | LEACE_pair_full | 0.5339 | 0.0920 | 0.1723 | 0.9994 | 0.8193 |
| confirmatory | LEACE_para_only | 0.5339 | 0.0255 | 0.0478 | 0.9994 | 0.7098 |
| confirmatory | LEACE_canon_full | 0.3243 | 0.0255 | 0.0786 | 0.9865 | 0.6573 |
| holdout | LEACE_pair_full | 0.5381 | 0.0944 | 0.1755 | 0.9990 | 0.8127 |
| holdout | LEACE_para_only | 0.5381 | 0.0308 | 0.0572 | 0.9990 | 0.6908 |
| holdout | LEACE_canon_full | 0.3336 | 0.0291 | 0.0871 | 0.9880 | 0.6474 |

### (e) Table-6 templated lookup (%)

| Model / Source | Lookup | Full (%) | H0_sheaf_20d (%) | LEACE_preserved (%) | LEACE - Full (pp) |
| --- | --- | --- | --- | --- | --- |
| gpt2 | easy | 85.33 | 96.67 | 85.00 | -0.33 |
| gpt2 | hard | 85.33 | 96.67 | 85.00 | -0.33 |
| Paper Table 6 (gpt2) | paper ref | 85.3 | 95.7 | 85.0 | -0.3 |

### (f) Parity vs stored v4 files

| Model | Split | Seeds exact / compared | Max item diff | M_authors (exact, max item, max pp) | B0 (exact, max item, max pp) | LEACE_pair_full (exact, max item, max pp) |
| --- | --- | --- | --- | --- | --- | --- |
| gpt2 | confirmatory | 4/5 | 1 | 5/5, 0, 0.000 pp | 5/5, 0, 0.000 pp | 4/5, 1, 0.230 pp |
| gpt2 | holdout | 5/5 | 0 | 5/5, 0, 0.000 pp | 5/5, 0, 0.000 pp | 5/5, 0, 0.000 pp |
| meta-llama/Llama-2-7b-hf | confirmatory | 0/5 | 16 | 4/5, 1, 0.228 pp | 5/5, 0, 0.000 pp | 0/5, 16, 0.924 pp |
| meta-llama/Llama-2-7b-hf | holdout | 0/5 | 6 | 2/5, 2, 0.232 pp | 5/5, 0, 0.000 pp | 1/5, 6, 0.447 pp |

## Pre-registered readings (R1–R7)

Mechanical labels computed by `scripts/aggregate_v4_controls.py` from the fixed thresholds in `docs/PREREG_v4_controls.md`:

### gpt2

| Reading | Combined / Overall | Confirmatory | Holdout |
| --- | --- | --- | --- |
| R1 (Concept-specific?) | `not_concept_specific` (within 1 pp both: B0_rm_top1, B0_rm_top2) | `not_concept_specific` (L=+17.51 pp; best=B0_rm_top2 +10.20 pp vs pair) | `not_concept_specific` (L=+19.52 pp; best=B0_rm_top2 +7.67 pp vs pair) |
| R2 (Oblique vs orth) | `inconclusive` | `inconclusive` (orth-pair=+6.96 [+5.23, +8.65] pp) | `inconclusive` (orth-pair=+6.98 [+5.40, +8.63] pp) |
| R3 (Origin shift) | `origin_shift_drives_lift` | `origin_shift_drives_lift` (noaffine-pair=-13.86 [-15.54, -12.22] pp) | `origin_shift_drives_lift` (noaffine-pair=-11.90 [-13.51, -10.36] pp) |
| R4 (Concept dependence) | `inconclusive` | `inconclusive` (para-pair=-2.25 [-3.89, -0.60] pp; para-canon=+10.86 [+8.58, +13.28] pp) | `inconclusive` (para-pair=-2.52 [-4.21, -0.91] pp; para-canon=+10.34 [+7.97, +12.69] pp) |
| R5 (Fit size n=200) | `report_only` | n200-pair=+0.00 [-1.83, +1.97] pp (n_pair=1050, dtype=float32) | n200-pair=-0.59 [-2.37, +1.24] pp (n_pair=1050, dtype=float32) |
| R6 (Table 6 templated) | `reproduced_within_3pp_both` | easy LEACE-Full=-0.33 pp, hard LEACE-Full=-0.33 pp; CF lift conf=+17.51 pp | CF lift hold=+19.52 pp; paper ref LEACE-Full=-0.3 pp |
| R7 (Held-out erasure) | LEACE_pair_full: `generalises_both_splits`; LEACE_para_only: `generalises_both_splits`; LEACE_canon_full: `generalises_both_splits` | LEACE_pair_full: `generalises_gap_ratio_le_20pct` (ratio=0.133, AUC 0.998->0.716); LEACE_para_only: `generalises_gap_ratio_le_20pct` (ratio=0.035, AUC 0.998->0.644); LEACE_canon_full: `generalises_gap_ratio_le_20pct` (ratio=0.070, AUC 0.973->0.618) | LEACE_pair_full: `generalises_gap_ratio_le_20pct` (ratio=0.146, AUC 0.998->0.681); LEACE_para_only: `generalises_gap_ratio_le_20pct` (ratio=0.055, AUC 0.998->0.598); LEACE_canon_full: `generalises_gap_ratio_le_20pct` (ratio=0.073, AUC 0.979->0.584) |

### meta-llama/Llama-2-7b-hf

| Reading | Combined / Overall | Confirmatory | Holdout |
| --- | --- | --- | --- |
| R1 (Concept-specific?) | `not_concept_specific` (within 1 pp both: B0_rm_top1, B0_rm_top2) | `not_concept_specific` (L=+9.92 pp; best=B0_rm_top2 +7.68 pp vs pair) | `not_concept_specific` (L=+11.49 pp; best=B0_rm_top2 +6.14 pp vs pair) |
| R2 (Oblique vs orth) | `inconclusive` | `inconclusive` (orth-pair=+2.52 [+1.28, +3.76] pp) | `inconclusive` (orth-pair=+2.34 [+1.09, +3.61] pp) |
| R3 (Origin shift) | `origin_shift_drives_lift` | `origin_shift_drives_lift` (noaffine-pair=-13.81 [-15.42, -12.11] pp) | `origin_shift_drives_lift` (noaffine-pair=-19.05 [-20.97, -17.19] pp) |
| R4 (Concept dependence) | `inconclusive` | `inconclusive` (para-pair=-3.15 [-4.30, -2.01] pp; para-canon=+3.57 [+1.64, +5.49] pp) | `inconclusive` (para-pair=-2.52 [-3.74, -1.29] pp; para-canon=+4.39 [+2.52, +6.24] pp) |
| R5 (Fit size n=200) | `report_only` | n200-pair=-1.01 [-2.39, +0.45] pp (n_pair=1050, dtype=float64) | n200-pair=-1.32 [-2.68, +0.09] pp (n_pair=1050, dtype=float64) |
| R6 (Table 6 templated) | `not_run` | — | — |
| R7 (Held-out erasure) | LEACE_pair_full: `generalises_both_splits`; LEACE_para_only: `generalises_both_splits`; LEACE_canon_full: `generalises_both_splits` | LEACE_pair_full: `generalises_gap_ratio_le_20pct` (ratio=0.172, AUC 0.999->0.819); LEACE_para_only: `generalises_gap_ratio_le_20pct` (ratio=0.048, AUC 0.999->0.710); LEACE_canon_full: `generalises_gap_ratio_le_20pct` (ratio=0.079, AUC 0.987->0.657) | LEACE_pair_full: `generalises_gap_ratio_le_20pct` (ratio=0.175, AUC 0.999->0.813); LEACE_para_only: `generalises_gap_ratio_le_20pct` (ratio=0.057, AUC 0.999->0.691); LEACE_canon_full: `generalises_gap_ratio_le_20pct` (ratio=0.087, AUC 0.988->0.647) |

## What the controls say

- **a. Lift is not concept-specific on these two models (`R1: not_concept_specific`).** Label-free removal of the top-1 principal direction of the mean-centred fit rows (`B0_rm_top1`) — which is nearly collinear with the fit-row mean direction (`|cos(PC1, mean dir)|` = `0.9837` confirmatory / `0.9838` holdout on GPT-2; `0.9975` on both splits on Llama-2-7B) — raises raw cosine accuracy *more* than `LEACE_pair_full`: `B0_rm_top1 − LEACE_pair_full` is `+7.69 [+5.90, +9.51]` pp (confirmatory) and `+6.53 [+4.92, +8.14]` pp (holdout) on GPT-2, and `+5.08 [+3.85, +6.27]` pp (confirmatory) and `+3.34 [+2.15, +4.50]` pp (holdout) on Llama-2-7B. Removing the top-2 principal directions (`B0_rm_top2`) goes further: `+10.20 [+8.43, +12.07]` / `+7.67 [+6.03, +9.40]` pp above `LEACE_pair_full` on GPT-2 and `+7.68 [+6.36, +8.97]` / `+6.14 [+4.81, +7.42]` pp on Llama-2-7B. By contrast, projecting out only the exact fit-row mean direction (`B0_rm_mean_dir`) gives a small lift (`+2.25` / `+3.74` pp on GPT-2; `+1.56` / `+2.03` pp on Llama-2-7B), projecting out a random direction (`B0_rm_random1`) does nothing (`+0.05 [-0.09, +0.23]` / `+0.05 [-0.14, +0.28]` pp on GPT-2; `-0.05 [-0.14, +0.00]` / `+0.00 [+0.00, +0.00]` pp on Llama-2-7B), and subtracting the fit mean (`B0_centered`) destroys accuracy (`-15.20 [-17.12, -13.27]` / `-15.01 [-16.80, -13.00]` pp on GPT-2; `-36.98 [-39.36, -34.82]` / `-36.87 [-38.99, -34.59]` pp on Llama-2-7B). Note the sensitivity: PC1 of the fit rows and the fit-row mean direction are almost collinear (|cos| about 0.98 on GPT-2, 0.9975 on Llama-2-7B), yet projecting out the exact mean direction gives only the small lift above while projecting out PC1 gives the large one, so the effect depends on the small residual difference between the two directions, and the mechanism is not established.
- **b. Comparison against H⁰ (`M_authors` minus `B0_rm_top1` / `B0_rm_top2`).** On Llama-2-7B, these label-free full-dimension baselines sit at or above the paper's 20-D H⁰: `M_authors − B0_rm_top1` is `-1.57 [-3.35, +0.13]` pp (confirmatory; `83.56%` vs `85.12%`) and `-1.34 [-3.28, +0.48]` pp (holdout; `82.59%` vs `83.94%`), and `M_authors − B0_rm_top2` is `-4.17 [-5.90, -2.34]` pp (confirmatory; `83.56%` vs `87.73%`) and `-4.14 [-5.92, -2.31]` pp (holdout; `82.59%` vs `86.73%`). On GPT-2, H⁰ still wins on both splits: `M_authors − B0_rm_top1` is `+16.58 [+14.44, +18.73]` pp (confirmatory) and `+17.21 [+15.02, +19.33]` pp (holdout), and `M_authors − B0_rm_top2` is `+14.06 [+12.05, +16.03]` pp (confirmatory) and `+16.06 [+13.98, +18.17]` pp (holdout). Caveat: `B0_rm_top1` and `B0_rm_top2` are not LEACE, operate at full hidden dimension rather than 20-D, and are not the paper's comparison; they show how weak the raw-cosine baseline is.
- **c. Oblique vs orthogonal (`R2: inconclusive`).** The mechanical label is `inconclusive` under the fixed thresholds (`|orth − pair| <= 2` pp vs `orth − pair < -5` pp) because orthogonal rank-1 removal (`LEACE_pair_orth`) sits *above* oblique LEACE (`LEACE_pair_full`) by more than 2 pp on both models and splits: `+6.96 [+5.23, +8.65]` pp (confirmatory) and `+6.98 [+5.40, +8.63]` pp (holdout) on GPT-2, and `+2.52 [+1.28, +3.76]` pp (confirmatory) and `+2.34 [+1.09, +3.61]` pp (holdout) on Llama-2-7B. Inverse-covariance weighting is not what produces the lift.
- **d. Origin shift (`R3: origin_shift_drives_lift`).** Dropping the affine shift (`LEACE_pair_noaffine`) pulls accuracy far below `LEACE_pair_full`: `-13.86 [-15.54, -12.22]` pp (confirmatory) and `-11.90 [-13.51, -10.36]` pp (holdout) on GPT-2, and `-13.81 [-15.42, -12.11]` pp (confirmatory) and `-19.05 [-20.97, -17.19]` pp (holdout) on Llama-2-7B (below raw `B0` by `-3.90` / `-7.57` pp on Llama-2-7B). The affine (fit-mean-anchored) form is needed for the lift. Any specific mechanism beyond this (such as a "massive activation" coordinate) is only suggested by the edit diagnostics (`|cos(edit, PC1)| >= 0.9998`, `|cos(edit, mean dir)| = 0.9835` on GPT-2 and `0.9971` on Llama-2-7B), not proven here.
- **e. Why the gap depends on the concept (`R4: inconclusive`).** Accuracies and mean relative query changes `‖x − e(x)‖ / ‖x‖` (confirmatory / holdout):
  - GPT-2: `LEACE_canon_full` `49.06% / 49.62%` (edit `0.1127 / 0.1086`), `LEACE_para_only` `59.92% / 59.96%` (edit `0.2803 / 0.2663`), `LEACE_pair_full` `62.17% / 62.48%` (edit `0.2737 / 0.2610`).
  - Llama-2-7B: `LEACE_canon_full` `73.33% / 73.68%` (edit `0.1390 / 0.1387`), `LEACE_para_only` `76.90% / 78.08%` (edit `0.3270 / 0.3245`), `LEACE_pair_full` `80.04% / 80.59%` (edit `0.3186 / 0.3188`).
  All three concepts edit essentially the same rank-1 direction (`|cos(edit, PC1)| = 0.9991–0.9999` on GPT-2 and `0.9998–1.0000` on Llama-2-7B; `sv2/sv1 <= 9.92e-8`). Larger edit size goes with larger lift between `LEACE_canon_full` and the two paraphrase concepts in both models (`~0.11–0.14` vs `0.26–0.33`), but does **not** hold monotonically between `LEACE_para_only` and `LEACE_pair_full`: `LEACE_para_only` has a slightly larger mean relative query change than `LEACE_pair_full` in both models and both splits while scoring lower. Removing the overlap/duplication quirk of the authors' recipe (`LEACE_para_only − LEACE_pair_full`) accounts for only part of the pair-vs-canonical gap: `-2.25 [-3.89, -0.60]` / `-2.52 [-4.21, -0.91]` pp out of `13.11 / 12.86` pp on GPT-2 (`LEACE_para_only − LEACE_canon_full = +10.86 [+8.58, +13.28]` / `+10.34 [+7.97, +12.69]` pp), and `-3.15 [-4.30, -2.01]` / `-2.52 [-3.74, -1.29]` pp out of `6.71 / 6.91` pp on Llama-2-7B (`LEACE_para_only − LEACE_canon_full = +3.57 [+1.64, +5.49]` / `+4.39 [+2.52, +6.24]` pp).
- **f. Fit size (`R5: report_only`).** Comparing `LEACE_pair_authors_n200` (`n = 200` positive pairs, float32 on GPT-2 and float64 fallback on Llama-2-7B) against `LEACE_pair_full` (`n = 1050` positive pairs, float64) gives `+0.00 [-1.83, +1.97]` pp (confirmatory) and `-0.59 [-2.37, +1.24]` pp (holdout) on GPT-2, and `-1.01 [-2.39, +0.45]` pp (confirmatory) and `-1.32 [-2.68, +0.09]` pp (holdout) on Llama-2-7B. Fit-set size changes accuracy by at most ~1.3 pp (all CIs include 0) and does not drive the lift.
- **g. Table-6 templated setting (`R6`).** On GPT-2 (`reproduced_within_3pp_both`), running the authors' unchanged `LeaceTemplated` reproduces the paper's Table 6 `Full` and `LEACE_preserved`: our run gives `Full = 85.33%`, `H0_sheaf_20d = 96.67%`, `LEACE_preserved = 85.00%` (`LEACE − Full = -0.33 pp`) on both easy and hard lookup, matching the paper's `Full = 85.3%`, `H0 = 95.7%`, `LEACE_preserved = 85.0%` (`-0.3 pp`). On CounterFact, the same construction lifts GPT-2 by `+17.51 [+15.19, +19.85]` pp (confirmatory) and `+19.52 [+17.28, +21.78]` pp (holdout). The lift is therefore specific to the CounterFact fit/eval distribution, not a property of `fit_pair_eraser` in general. Llama-2-7B templated did **not** run (`not_run`): the authors' unchanged `fit_pair_eraser` fails with torch 2.5.1 CPU `linalg.eigh: Argument 8 has illegal value` in float32 at hidden size 4096 (the same limitation noted for v3 in `harness/v3_run.py::fit_paper_leace`); it was not retried because Llama-2-7B is not in the paper's Table 6 (report-only reading) and retrying would have required modifying the authors' code.
- **h. Held-out erasure (`R7: generalises_both_splits`).** On held-out test-fact prompts, the class-mean gap after erasure is small relative to before for all three erasers, well below the 20% threshold (confirmatory / holdout): on GPT-2, `LEACE_pair_full` `0.4289 → 0.0572` (ratio `0.1334`) / `0.4331 → 0.0631` (`0.1456`), `LEACE_para_only` `0.4289 → 0.0151` (`0.0351`) / `0.4331 → 0.0237` (`0.0546`), `LEACE_canon_full` `0.2606 → 0.0183` (`0.0701`) / `0.2647 → 0.0194` (`0.0734`); on Llama-2-7B, `LEACE_pair_full` `0.5339 → 0.0920` (`0.1723`) / `0.5381 → 0.0944` (`0.1755`), `LEACE_para_only` `0.5339 → 0.0255` (`0.0478`) / `0.5381 → 0.0308` (`0.0572`), `LEACE_canon_full` `0.3243 → 0.0255` (`0.0786`) / `0.3336 → 0.0291` (`0.0871`). However, the 5-fold fact-grouped CV AUC of a standardised L2 logistic probe after erasure remains well above `0.5` for every eraser (confirmatory / holdout): on GPT-2, `LEACE_pair_full` `0.9981 → 0.7159` / `0.9981 → 0.6806`, `LEACE_para_only` `0.9981 → 0.6443` / `0.9981 → 0.5983`, `LEACE_canon_full` `0.9732 → 0.6180` / `0.9786 → 0.5840`; on Llama-2-7B, `LEACE_pair_full` `0.9994 → 0.8193` / `0.9990 → 0.8127`, `LEACE_para_only` `0.9994 → 0.7098` / `0.9990 → 0.6908`, `LEACE_canon_full` `0.9865 → 0.6573` / `0.9880 → 0.6474`. The in-sample linear guarantee does not make the concept unrecoverable out of sample.
- **i. Numerical reproducibility vs stored v4 files.** Comparing per-seed `correct` vectors against `runtime/v4_real_leace/{confirmatory,holdout}/`: `B0` matches item for item on both models and splits (`5/5` exact, 0 items different, `0.000 pp`). `M_authors` matches item for item on GPT-2 (`5/5` exact on both splits) and differs by at most 1–2 items on Llama-2-7B (`4/5` exact on confirmatory, max `1` item / `0.228 pp`, mean `-0.046 pp`; `2/5` exact on holdout, max `2` items / `0.232 pp`, mean `-0.001 pp`). `LEACE_canon_full` matches item for item on GPT-2 confirmatory (`5/5` exact) and differs by at most 1 item elsewhere (`4/5` exact on GPT-2 holdout, max `0.231 pp`, mean `+0.046 pp`; `4/5` exact on Llama-2-7B confirmatory and holdout, max `0.225` / `0.224 pp`, mean `+0.045` / `+0.045 pp`). `LEACE_pair_full` differs by at most 1 item on GPT-2 (`4/5` exact on confirmatory, max `1` item / `0.230 pp`, mean `-0.046 pp`; `5/5` exact on holdout, `0.000 pp`), but on Llama-2-7B differs by up to `16` items on confirmatory (`0/5` exact; per-seed item diffs `[6, 7, 4, 16, 2]`, max `0.924 pp`, mean accuracy difference `-0.504 pp`) and up to `6` items on holdout (`1/5` exact; per-seed item diffs `[3, 6, 0, 5, 5]`, max `0.447 pp`, mean accuracy difference `-0.049 pp`). The `d > n` (`4096 > 2100`) float64 LEACE fit on a 4096-dim state across containers (`NVIDIA A10` in v4 vs `NVIDIA A10G` here) is numerically sensitive at that level.

## What this does and does not change

- The v4 label (`fails` on the primary pair concept; `supported` on canonical and relation) is unchanged. These two-model exploratory controls do not make an unqualified falsification claim against the sheaf method; for the repository-wide scoped verdict on the paper's Table-2 headline comparison and the 8-model PC-removal follow-up, see `docs/VERDICT.md` and `docs/V4_PCBASELINE.md`.
- The pair-concept LEACE is a legitimate working LEACE (it satisfies the fit-row erasure check and cuts the held-out class-mean gap by >82%), but it is a stronger baseline than raw cosine plausibly because its rank-1 edit removes part of a single dominant direction (almost collinear with PC1 of the fit rows), and the "gap to LEACE" depends on how much of that direction the chosen concept removes and on keeping the affine origin shift.
- No claim is made about the paper's other contributions (the sheaf construction itself, 20-D compression, other tables, or non-retrieval tasks).
- **Limitations:** 2 models only (`gpt2`, `meta-llama/Llama-2-7b-hf`), 5 seeds per split, single layer (`floor(0.67 L)`), hard same-relation retrieval only, one erased-concept family (paraphrase/canonical binary labels), and no Llama-2-7B Table-6 templated run.

## Canonical claim (see `docs/VERDICT.md`)

> The paper's Table-2 LEACE arm is an identity map (an official-code bug), so its +17.1 pp headline for 20-D H0 is a margin over raw full-state cosine (observed +16.5 / +16.9 pp on confirmatory / hold-out seeds). With a working LEACE (the authors' Table-6 construction) the margin falls to +10.1 / +9.9 pp (CI excludes 17.1; concept-dependent: canonical and relation concepts would be supported under the same rule), and against a pre-registered label-free baseline that removes the top principal direction from raw cosine it falls to +6.7 / +6.6 pp over all 8 models (about 60% of the gap removed; the mechanical pre-registered label is largely_explained at T = 8.55 pp; H0 still beats the baseline on 6 of 8 models, loses on Llama-2-7B and ties Llama-3-8B; architecture-level 95% CI [+1.4, +12.0]).

Specifically, these two-model exploratory controls (GPT-2 and Llama-2-7B, 5 seeds per split) motivated the 8-model PC-removal follow-up (`docs/V4_PCBASELINE.md`) by showing that the working-LEACE lift is not concept-specific, depends on the affine shift along a single dominant direction, and contrasts sharply with standard mean-centring (`B0_centered`, which collapsed accuracy by `-15` to `-37 pp`) and exact fit-row mean-direction removal (`B0_rm_mean_dir`, `+1.6` to `+3.7 pp`).
