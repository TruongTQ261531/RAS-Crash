# Phase 3 — Data Provenance, Reference Independence & Leakage Audit

**Audited Code & Manifests:** `kmrds/data_io.py`, `kmrds/solver.py`, `kmrds/baselines.py`, `stage_c_d/audit_dev_streams.py`, `stage_f/verify_calibration_skyway.py`, `stage_f/FROZEN_PROTOCOL.json`, `stage_g/run_confirmatory_eval.py`, `stage_g/run_studies_2_to_5.py`, `stage_g/run_study5_and_traces.py`, `boreas_rt_sensor_inventory.json`.  
**Official Dataset Reference Verified:** Lisus et al. (2026), *Boreas Road Trip: A Multi-Sensor Autonomous Driving Dataset on Challenging Roads*, `arXiv:2602.16870v3` (full text verified).

---

## 1. Seven-Point Leakage & Provenance Verification

| # | Audit Check | Verdict | Verified Evidence & Code Trace |
|---|---|---|---|
| 1 | **DMU41 & Aeva are the sole solver measurement inputs** | **PASS** | `solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg, tau1, tau2)` and all baselines `B0–B7` accept only DMU41 (`t_d, w_d, a_d`) and Aeva (`t_a, w_a, a_a`) streams plus frozen static `calib/T_*.txt` extrinsics (`R_d, R_a, r_ad`). Lever-arm acceleration (`compute_lever_arm_accel`) uses secondary Aeva gyro `w_a` exclusively, never Applanix `w_g`. |
| 2 | **Applanix never enters solver, FDI, test parameter fitting, bias correction, or test alignment** | **PASS** | `rg` across `kmrds/solver.py` and `kmrds/baselines.py` confirms **0 references** to `gps_post_process`, `t_g`, `w_g`, or `a_g`. In `stage_g/run_confirmatory_eval.py`, `t_g, w_g, a_g` are used strictly read-only for Study 0 blind lag diagnostics (never fed back into `FROZEN_AEVA_LAG_S = -0.011`) and Study 1 evaluation target `gt`. |
| 3 | **Authorized Dev-stage Applanix inspection is documented & frozen** | **PASS** | During Stage C/D (`stage_c_d/audit_dev_streams.py`, 3 Dev sequences only: `Regional`, `Suburbs`, `Industrial`), Applanix was inspected to confirm frame-rotation sign conventions (`R_app_dmu`, `T_app_aev`) and raw lag diagnostics. `FROZEN_AEVA_LAG_S = -0.011` s was estimated from Dev DMU–Aeva `wz` cross-correlation (zero Applanix input), verified on Cal `Skyway` (`-11.8` ms), and SHA-256 frozen in `stage_f/PROTOCOL_SHA256.txt` before locked test downloads. |
| 4 | **Reference construction (columns, frames, gravity, units, interpolation, lever arm)** | **PASS WITH QUALIFICATION** | See Section 2 below and `REFERENCE_PROVENANCE.csv`. **Key finding:** Applanix `accelx/y/z` in `gps_post_process.csv` is **gravity-removed body acceleration** (`accelz` mean `+0.014 m/s²`), whereas DMU41 & Aeva measure **specific force** (`az` mean `+9.797 m/s²`). Study 1 aligns `gt` via per-window `median(y1 - interp(t1, t_g, a_g))` (mean `+9.786 m/s²` on `az`), which does NOT leak into solvers but introduces two small method-agnostic reference floors: (i) constant-median gravity cannot track intra-window pitch/roll changes, and (ii) the 0.15 m vertical Applanix-to-DMU lever arm (`T_applanix_dmu[:3,3] = [0, 0, -0.15]` m) contributes `0.023 / 0.020 / 0.0001 m/s²` mean RMS (`max 0.057 / 0.069 m/s²`) on `ax / ay / az`. |
| 5 | **GNSS-denied Tunnel reference uncertainty & sync limits** | **PASS WITH QUALIFICATION** | Per Boreas-RT Section 6 & Fig. 10 (`arXiv:2602.16870v3`), GPS is completely lost for ~50 s inside the Tunnel; Applanix POSPac relies on its independent internal IMU + rear-left wheel DMI + offline batch smoothing (position repeatability up to 15 cm, orientation 0.03°–0.06°). Furthermore, DMU41 timing uses offline start/end jerk cross-correlation (not NTP!), exhibiting inter-sequence offsets (`+4.5 ms` on `15-10`, `-17.0 ms` on `15-19`). Applanix is an **independent higher-grade INS reference**, not an exact zero-noise oracle. |
| 6 | **Sequence/group split, prior access history & independence** | **PARTIAL (SINGLE-ROUTE TEST)** | Route separation between Dev (`Regional/Suburbs/Industrial`), Cal (`Skyway`), and Locked Test (`Tunnel`) has **zero sequence or route overlap**. However, excluding `Freeway` leaves **10 traversals of 1 route (`Tunnel`) on 1 vehicle platform**, which must NEVER be described as 10 independent routes or 10 independent vehicles (see `EVALUATION_GROUPS.csv`). |
| 7 | **Real dropouts originate strictly from raw timestamps (`dmu_imu_infilled.csv` never used)** | **PASS** | `raw_cache/` contains **0 `*infilled*` files** (`BOREAS_RT_REQUIRED_FILES` downloads only raw `imu/dmu_imu.csv`). All 33 Study 1 dropouts come strictly from raw timestamp intervals `diff(t_d) > 50 ms` (`254.75–314.69 ms`, median `289.71 ms`, containing 51–63 Applanix reference samples and 25–32 Aeva samples per gap). |

---

## 2. Exact Reference Construction & Gravity / Lever-Arm Audit

1. **Gyroscope Reference (Study 1, `wx, wy, wz`):**
   - Source: `applanix/gps_post_process.csv` columns `angvel_x, angvel_y, angvel_z` (rad/s, 200 Hz, Applanix body frame, `GPSTime` in UTC seconds).
   - Preprocessing: strict monotonic timestamp deduplication (`diff(t_g) > 0`), linear interpolation `np.interp(t_grid, t_g, w_g[:, ch_i])`. No differentiation; rigid-body angular velocity is location-invariant (no lever-arm term).
2. **Accelerometer Reference (Study 1, `ax, ay, az`):**
   - Source: `applanix/gps_post_process.csv` columns `accelx, accely, accelz` (m/s², 200 Hz, Applanix body frame).
   - **Verified Gravity Convention:** Raw rotated DMU41 `az` averages `+9.797 m/s²` (specific force $\mathbf{f} = \mathbf{a} - \mathbf{g}$); Applanix `accelz` averages `+0.014 m/s²` (gravity-removed linear acceleration $\mathbf{a}$).
   - Reference alignment (`run_confirmatory_eval.py` L383): `gt = interp(t_grid, t_g, a_g) + median(y1 - interp(t1, t_g, a_g))`, adding mean offset `+9.7860 m/s²` (`az`) and `+0.0743 m/s²` (`ay`). Note that `y1` spans the 4 s window *outside* the 290 ms dropout; this shift is applied solely to the evaluation target `gt` and equally to every method `B0–B7` and `K-MRDS`.
   - **Quantified Applanix-to-DMU Lever-Arm Floor:** `T_applanix_dmu[:3, 3] = [0, 0, -0.150]` m. Evaluating $\dot{\boldsymbol{\omega}}\times\mathbf{r}_{d|\mathrm{app}} + \boldsymbol{\omega}\times(\boldsymbol{\omega}\times\mathbf{r}_{d|\mathrm{app}})$ across all 33 Tunnel gaps gives mean RMS `[0.0228, 0.0197, 0.0001] m/s²` (max `[0.0565, 0.0687, 0.0005] m/s²`) — about 8%–10% of the ~0.22–0.28 m/s² horizontal accelerometer gap RMSE and negligible on `az`.
3. **Fault-Injection Reference (Studies 2, 3, 4):**
   - Source: observed gap-free raw DMU41 (`imu/dmu_imu.csv`, rotated by `R_app_dmu`, interpolated to `t_grid`) prior to synthetic corruption. Clean DMU41 serves as the primary-sensor target so reconstruction error isolates fault-recovery fidelity relative to an uncorrupted tactical IMU.
4. **External Semi-Synthetic Transfer Reference (Study 5):**
   - Boreas-2021 (`applanix/imu_raw.csv`, 200 Hz) and KITTI Raw OXTS (`oxts_imu.csv`, 100 Hz, body-frame `wf/wl/wu`, `af/al/au`) serve as real primary trajectories paired with a **simulated** roof-mounted MEMS secondary stream (explicitly labeled `SEMI_SYNTHETIC_CROSS_PLATFORM_TRANSFER`, never real dual-IMU hardware).

---

## 3. Mandatory Factual Corrections Against Boreas-RT Official Documentation (`arXiv:2602.16870v3`)

1. **Freeway Exclusion Reconciled (`Table 3` & `Section 3`):**  
   Official Boreas-RT Table 3 explicitly reports that the Aeva sensor was only mounted on **31 of 60 sequences across 5 routes** (`Suburbs` 5/10, `Industrial` 5/5, `Tunnel` 10/10, `Skyway` 5/5, `Regional` 6/6) and **0/3 `Freeway` sequences** (as well as 0 `Farm`, 0 `Forest`, 0 `Urban`). Our S3 inventory matches Table 3 identically (`31/60`). Therefore, the 23-byte header-only `imu/aeva_imu.csv` in `boreas-2025-07-18-16-24` (`Freeway`) is an empty placeholder for an unmounted sensor, NOT a recording dropout or hardware fault.
2. **Driver Bug vs. Hardware Failure (`Section 7.1`):**  
   Lisus et al. (2026) Section 7.1 explicitly attributes the ~0.3–0.4 s DMU41 gaps to **"a bug in our driver implementation"**. All manuscript headings and prose saying *"Real Hardware Dropouts"* (`main.tex` L148, `stage_g_execution_receipt.json`) must be corrected to **"real acquisition / driver-induced recording dropouts"**.
3. **DMU41 Timing Mechanism (`Section 7.1`):**  
   Lisus et al. (2026) Section 7.1 explicitly states that the DMU41 did **NOT** use NTP synchronization; instead, it was time-aligned offline by cross-correlating start/end vehicle jerk against the Applanix IMU (`t = t_start + count / 200.2`), while Aeva used PTP via the host PC. Therefore, `main.tex` L150 saying *"DMU41 NTP clock shifts on two runs (`15-10`, `15-19`)"* is factually wrong and must be corrected to **"inter-sequence DMU41 start/end jerk-alignment timing offsets"**.

---

## 4. Explicit Taxonomy of Evidence Types

| Evidence Category | Studies & Datasets | Root Cause & Scientific Scope |
|---|---|---|
| **1. Real Observed Acquisition Dropouts** | Study 1 (`Tunnel`, 10 sequences, 33 gaps, 255–315 ms); Cal `Skyway` (3 sequences, 26 gaps) | Authentic DMU41 driver-bug packet drops evaluated against independent 200 Hz Applanix RTK-INS. |
| **2. Real Observed Anomalies (Unknown/Timing Root Cause)** | Study 0 (`Tunnel` `15-10` `+4.5 ms` and `15-19` `-17.0 ms` DMU timing shifts; roof MEMS 15–50 Hz structural vibration) | Authentic unmodeled timing and structural vibration artifacts present in raw Boreas-RT streams. |
| **3. Artificially Injected Faults on Real Dual-IMU Streams** | Study 2 & Study 3 (`Tunnel`, 40 non-overlapping 5 s windows, F1–F8); Study 4 (`Tunnel`, 15 windows, S1–S5) | Controlled injection of dropouts, spikes, saturation, step bias jumps, compound faults, and freezes onto genuine dual-IMU streams (`DMU41` + `Aeva`). |
| **4. Semi-Synthetic Cross-Platform Transfer** | Study 5 (`Boreas-2021` 12 windows; `KITTI Raw OXTS` 9 windows) | Real single-IMU vehicle trajectories paired with a physically simulated secondary MEMS IMU + synthetic faults. Does NOT constitute real physical dual-IMU cross-platform validation. |

---

## 5. Phase 3 Verdict

- **Leakage Gate:** **`PASS`** (zero Applanix or test-label leakage into solver, FDI, lag, or frozen parameters; zero use of `dmu_imu_infilled.csv`).
- **Data Lineage & Terminology Gate:** **`PARTIAL`** (requires correcting "hardware dropouts" $\to$ "driver-induced acquisition dropouts", correcting "NTP clock shifts" $\to$ "jerk-alignment timing offsets", explicitly documenting Applanix gravity-removed acceleration + 0.15 m lever-arm reference floor, reconciling `Freeway` exclusion with Boreas-RT Table 3, and restricting real dual-IMU claims to 1 vehicle platform / 1 locked test route).
