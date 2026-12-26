# Stage F — Frozen Confirmatory Experimental Protocol (`SIVIP_KMRDS_CONFIRMATORY_V1`)

- **Frozen Timestamp**: `2026-12-23T07:32:00Z`
- **Method**: **K-MRDS** (*Kinematic-Coupled Maximum-Correntropy Multi-Rate Dual-IMU Smoother*)
- **Scope Lock**: RAS-Crash × SIViP (vehicle-motion and automotive sensor signal restoration, denoising, and two-sensor fault isolation).
- **Locked Test Leakage Status at Freeze**: **ZERO** Locked Test (`Tunnel`, `Freeway`) or External (`Boreas-2021`, `KITTI Raw OXTS`) files have been downloaded, inspected, or scored.

## 1. Pre-Freeze Calibration Audit (`Dev` + Untouched `Skyway` Calibration)
Before locking Stage F, an independent calibration verification (`stage_f/verify_calibration_skyway.py`) was executed on 3 previously untouched elevated-bridge sequences (`Skyway`: `boreas-2024-12-04-11-45`, `11-56`, `12-08`; 224.63 MB):
1. **Critical Synchronization Sign Verification**: Cross-correlation lag auditing revealed and corrected a sign convention error from the exploratory Stage C/D loader (`+9 ms` shifted Aeva in the wrong direction, increasing inter-IMU `wz` residual to `0.0024–0.0030 rad/s`). Under the physically consistent shift `t_aeva_aligned = t_aeva - 0.011 s`:
   - Dev DMU41-vs-Aeva lag: `-10.0, -13.0, -10.0 ms` (mean **`-11.0 ms`**, `wz` RMSE drops from `0.0020` to `0.00135 rad/s`).
   - Independent Cal `Skyway` DMU41-vs-Aeva lag: `-12.0, -11.5, -12.0 ms` (mean **`-11.8 ms`**, `r = 0.99976`, `wz` RMSE `0.00136 rad/s`), confirming sub-millisecond hardware group-delay invariance across unseen routes without using Applanix GT.
   - Exact 3D lever arm `|r_aeva - r_dmu| = 0.5192 m` verified identically on all 3 `Skyway` sequences.
2. **Self-Healing Dual-Scale Correntropy Fix (`kmrds/solver.py`)**: Dev diagnosis of `ay F5_DMU_StepBiasJump` revealed that 200 Hz road-roughness vibration inflated the broadband roughness scale `sig1_rob = 3*MAD(d2 y1)` to `0.50–1.03 m/s^2`, allowing a sustained `+2.5 m/s^2` DC jump to snap back during IRLS. Introducing dual-scale normalization (broadband roughness scale outside sustained parity segments; low-frequency nominal scale `sig_lf = sqrt(sig1_nom^2 + sig2_eff^2)` inside parity-flagged segments, which automatically self-heals to `w ~ 1` on any false flag) reduced `ay F5` RMSE from `1.379` to `0.301 m/s^2` on `Skyway` and `0.413 m/s^2` on Dev, while keeping `8/8` independent unit & dense-solver checks PASS (`max_diff = 8.42e-14`).

## 2. Frozen Splits and Budget
| Split | Routes / Datasets | Sequences | Status at Freeze |
| :--- | :--- | :---: | :--- |
| **Development** | Boreas-RT `Regional`, `Suburbs`, `Industrial` | 3 (376.6 MB) | Exploratory / calibrated |
| **Calibration** | Boreas-RT `Skyway` (elevated bridge) | 3 (224.6 MB) | Verified; frozen |
| **Locked Confirmatory Test** | Boreas-RT `Tunnel` (ALL 10, GNSS-denied winter) + `Freeway` (1, Jul 2025 summer) | **11 (~658.2 MB)** | **UNTOUCHED** |
| **External Cross-Platform (Semi-Synthetic)** | `Boreas-2021` (Glen Shields, 2 seqs, ~38 MB) + `KITTI Raw OXTS` (Karlsruhe, 2 drives, ~5 MB) | **4 (~43 MB)** | **UNTOUCHED** |
| **Cumulative Download Total** | — | 21 sequences (~1.30 GB) | Strictly ≤ 2.0 GB cap |

## 3. Pre-Registered Confirmatory Experiments & Decision Criteria
1. **Study 1 — Real Hardware DMU41 Driver Dropouts (Primary Confirmatory)**: All genuine `>50 ms` (~290 ms) DMU41 driver dropouts across ALL 11 untouched `Tunnel` + `Freeway` sequences, scored across all 6 axes (`wx, wy, wz, ax, ay, az`) + open-loop heading/velocity integration error against **100% independent 200 Hz Applanix RTK-INS** (`gps_post_process.csv`). Target: `>=20%` gap RMSE reduction over `B0_DMU_Linear` on `wz, ay, ax` and within `10%` of `B4_Gauss_MR_DualRTS` on clean dropouts.
2. **Study 2 — Controlled & Unseen Dual-IMU Fault Isolation (`F1–F8`)**: 40 strictly non-overlapping 5 s high-dynamic windows (spacing `>=10 s`, seed `20261226`: 3 per Tunnel seq + 10 on Freeway) evaluated across **8 matched baselines (`B0–B7`) + `K-MRDS`** on `F1` (500 ms drop), `F2` (DMU 2% spikes), `F3` (Aeva 3% spikes), `F4` (DMU saturation), `F5` (DMU step bias jump), `F6` (Aeva step bias jump), **unseen `F7` (Compound: 300 ms drop + 1.5% DMU spikes + saturation)**, and **unseen `F8` (DMU frozen/stuck 1.75 s)**. Metrics: Full-window RMSE/MAE, Fault-region RMSE, Peak Restoration Error (`F4`), Fault-Isolation Precision/Recall/F1, and runtime/memory.
3. **Study 3 — Component Ablation (`A1–A9`)**: Directly validates Proposition 1 (`Gaussian` vs `Huber` vs `Student-t` vs `Correntropy`) and isolates every mechanism (`No-LeverArm`, `No-BiasTrack`, `No-MemsVibLP`, `No-SatRail`, `No-StepParity`, `NearestBin`).
4. **Study 4 — Stress, Sensitivity & Failure Boundary**: Lag mismatch (`0, ±3, ±6, ±10, ±20 ms`), lever-arm mismatch (`0..0.5 m`), dropout duration (`100..1000 ms`), precision ratio $\alpha$ sweep, and explicit **simultaneous dual-sensor fault failure mode**.
5. **Study 5 — Cross-Platform External Transfer (`Boreas-2021` + `KITTI Raw OXTS`)**: Transparently labeled as **semi-synthetic cross-platform transfer** with frozen hyperparameters (`ZERO` retuning).
6. **Statistical Rigor**: Paired two-sided Wilcoxon signed-rank tests, 10,000-resample bootstrap 95% CIs, Cliff's delta, and Holm-Bonferroni correction computed strictly over non-overlapping windows and per-sequence aggregates.
