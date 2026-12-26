# Stage K — Phase 4 Development Selection & Centered Sensitivity Report (`DEVELOPMENT_SELECTION_REPORT.md`)

**Development/Calibration Data Used (Strictly Non-Test):** 6 eligible Boreas-RT Dev/Cal sequences (`3 Dev: Regional, Suburbs, Industrial` + `3 Cal: Skyway`, zero overlap with Tunnel, KITTI, Boreas-2021, Phase 5 Outdoor, NavINST, or untouched Boreas-RT `12-10-12-56`).  
**Supporting Receipts:** `phase4_devcal_centered_sensitivity.csv`, `phase2_devcal_candidate_screening.csv`, `CANDIDATE_DECISION.md`, `FROZEN_CONFIRMATION_PROTOCOL.json`, `SHA256SUMS.txt`.

---

## 1. Centered Hyperparameter Sensitivity (Separated by Gyro & Accel Nominal Configs)

All sweeps were explicitly centered on the actual frozen nominal parameters (`c_mcc = 2.5`, `q_d2_gap = 20.0` gyro / `3.0` accel, `q_d2_obs = 0.8` gyro / `0.05` accel, `vib_lp_hz = 12.0` accel, `jump_asymmetry_ratio = 1.6`, `min_sat_dur_s = 0.015 s`), fixing the bug in earlier sensitivity grids that omitted `c_mcc = 2.5` or mixed gyro/accel `q_d2_gap`.

### 1.1 Gyroscope ($\omega_z$, Nominal: `c_mcc=2.5, q_d2_gap=20.0, q_d2_obs=0.8, jump_ratio=1.6, min_sat_dur=0.015 s`)
- **`c_mcc` (`1.75 .. 3.50`, `0.7×–1.4×`):** Mean 4-scenario RMSE varies smoothly across `0.00195–0.00227 rad/s` (nominal `2.50` = `0.00197 rad/s`, inside the flat optimum plateau).
- **`q_d2_gap` (`5.0 .. 80.0`, `0.25×–4×`):** Flat plateau across `10..40` (`0.00197–0.00202 rad/s`; under-regularized `5.0` degrades F7 to `0.01194`).
- **`jump_asymmetry_ratio` (`1.2 .. 2.0`):** Completely invariant across `1.2..1.6` (`0.00197 rad/s`); raising to `1.8–2.0` begins missing mild F5 step edges (`F5: 0.00119 -> 0.00787`). Nominal `1.6` sits at the upper safe edge of the plateau.
- **`min_sat_dur_s` (`0.000 .. 0.040 s`):** Dropping from `0.000 s` (v1) to `0.010–0.015 s` reduces F7 RMSE **7.6×** (`0.03022 -> 0.00398 rad/s`) with **0.00000** change on F1, F4, F5; increasing to `0.025–0.040 s` slightly degrades F7 (`0.00532–0.00535`).

### 1.2 Accelerometer ($a_y$, Nominal: `c_mcc=2.5, q_d2_gap=3.0, q_d2_obs=0.05, vib_lp_hz=12.0, min_sat_dur=0.015 s`)
- **`c_mcc` (`1.75 .. 3.50`):** **Direct empirical validation of Proposition 1!** Because $u_{\mathrm{iso}}^{\mathrm{MCC}} = c\sqrt{2\ln(1/\tilde{\alpha})}$ scales linearly with $c$, increasing $c$ beyond `2.5` progressively compromises F5 basin retention (`c=2.50`: `0.3026`, `2.75`: `0.4185`, `3.00`: `0.6968`, `3.50`: `1.3634 m/s²`), whereas tightening $c$ below `2.5` slightly raises F7 (`0.327 -> 0.357`). Nominal `2.5` is retained **without retuning** to preserve full continuity with frozen v1.
- **`q_d2_gap` (`0.75 .. 12.0`, `0.25×–4×`), `q_d2_obs` (`0.025 .. 0.10`), `vib_lp_hz` (`8 .. 18 Hz`):** Smooth, well-conditioned variation (`±4%` across 4× sweeps).
- **`min_sat_dur_s` (`0.000 .. 0.040 s`):** `0.015 s` reduces F7 (`0.3504 -> 0.3271`) with only minor F4 trade-off (`0.2150 -> 0.2207`, `+2.6%`), while `0.040 s` substantially hurts F4 (`0.2536`) by suppressing genuine short-duration road-bump clips.

---

## 2. Frozen Candidate Selection & Pre-Lock Verification

- **Selected Candidate:** `KMRDS_Cand_AB` (`candidate_kmrds/solver_cand.py`), combining ONLY verified defects Candidate A (exact rail-band + pseudo-observation RHS) and Candidate B (`min_sat_dur_s = 0.015 s`), with **zero retuning of any v1 hyperparameter**.
- **Pre-Download SHA-256 Lock:** `SHA256SUMS.txt` freezes `FROZEN_CONFIRMATION_PROTOCOL.json`, `candidate_kmrds/solver_cand.py`, `navinst_bag_reader.py`, and `run_phase5_prospective_confirmation.py` prior to downloading ANY Priority A (NavINST) or Priority B (untouched Boreas-RT) payloads.
