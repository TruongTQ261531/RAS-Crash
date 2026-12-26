# SIViP VIBR — S0c Timing-Uncertainty Amendment & Dev Pilot Handoff Report (2026-12-23)

## 1. Gate Statuses

| Gate | Status | Evidence / Source |
|---|---|---|
| Preserved Manifests (`s0c_preserved/`, `s0c_final_unblock_20261223/`) | **PASS** | 7/7 + 16/16 SHA-256 verified untouched |
| Original `<= 5 ms` Timing Calibration Gate | **FAILED (PRESERVED)** | Cross-route dispersion `19.5 ms` (`-29.0` to `-9.5 ms`) |
| Gate T2 — Multi-Window Timing Audit & Option B Envelope | **COMPLETE (`TIMING_UNCERTAINTY_MODE`)** | `TIMING_WINDOW_RESULTS.csv`, `TIMING_ENVELOPE_RECEIPT.json` (`D = [-34.0, -4.5] ms`) |
| Gate U — Timing-Aware VIBR & Synthetic Verification | **`PASS_CONDITIONAL_MODEL`** | 7/7 synthetic tests + independent vertex checker (`SYNTHETIC_UNIT_TEST_REPORT.txt`) |
| Gate N2 — Locked Dev Feasibility Pilot | **`FAIL_FEASIBILITY`** | `0.00%` median width reduction vs B3 (`< 10%` target); `B0_linear` MAE `0.00286` < VIBR `0.00390 rad/s` |
| **Overall Decision (`S0C_DECISION_UPDATED.json`)** | **`FAIL_FEASIBILITY / GATE_S1=HOLD`** | `GO_FOR_S1_PREFLIGHT = false`, `TRAIN = HOLD`, `HELD_OUT_TEST = HOLD`, `SUBMISSION = HOLD` |

## 2. Main Pilot Comparison (`D = [-34.0, -4.5] ms`, 5 Windows × 4 Durations = 20 Cases)

| Method | Acceptance | MAE (rad/s) | RMSE (rad/s) | Containment | Median Width (rad/s) | Mean Width (rad/s) |
|---|---:|---:|---:|---:|---:|---:|
| `B0_linear` | 1.000 | **0.00286** | **0.00341** | — | — | — |
| `B1_imu_only_smoother` | 0.900 | 0.00859 | 0.00971 | 1.000 | 0.16984 | 0.15807 |
| `B2_camera_div_dt` | 0.776 | 0.00703 | 0.00827 | 1.000 | 0.08900 | 0.08900 |
| `B3_single_strip_timing_aware` | 0.979 | 0.00434 | 0.00539 | 1.000 | 0.13651 | 0.12788 |
| `B4_joint_camera_imu_smoother` | 1.000 | 0.01072 | 0.01219 | 0.941 | 0.08900 | 0.08900 |
| `VIBR_multi_interval_timing_aware` | 0.980 | 0.00390 | 0.00483 | 1.000 | 0.13651 | 0.12587 |

- **What worked:** Conservative union propagation over `D` achieved `100.0%` empirical containment on both `[-34.0, -4.5] ms` and the `[-100, +100] ms` stress test (`97.25%` acceptance), and reduced 400 ms gap MAE by `24.6%` vs B3 (`0.00601 -> 0.00453 rad/s`) and `63.6%` vs B4 (`0.01072 -> 0.00390 rad/s`).
- **Why N2 failed:** Under realistic `l_max = 2.0 rad/s²` and `29.5 ms` timing uncertainty, multi-interval coupling yielded `0.00%` median width reduction (`1.57%` mean) over single-strip `B3`, failing the predeclared `>= 10%` feasibility bar, while `B0_linear` achieved the lowest point error (`0.00286 rad/s`) on smooth 20–400 ms gaps.

## 3. Budget & Repository Hygiene

- Additional downloaded bytes: **`68,926,233 B`** (`<= 80,000,000 B`).
- Cumulative downloaded bytes: **`125,060,728 B`** (`<= 136,134,495 B`).
- No push or merge performed. Historical QAF-SV/PAA artifacts untouched. Raw images (`rescue/raw_sample/`) excluded from Git.
