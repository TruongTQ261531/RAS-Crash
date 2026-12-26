# Stage K — Phase 5 External Validity & Prospective Confirmation Report

**Date:** 2026-12-26  
**Scope:** Independent multi-vehicle hardware confirmation (**NavINST**, Kingston, ON, Canada) and genuinely untouched same-platform confirmation (**Boreas-RT Regional**, Toronto, ON, Canada) under frozen Stage K parameters (`FROZEN_CONFIRMATION_PROTOCOL.json`, `SHA256SUMS.txt`, `SHA256SUMS_V2_RFU_FIX.txt`).  
**Zero Retuning:** All K-MRDS hyperparameters (`q_gyro`, `q_accel`, `q_gap_mult`, `sig1_nom`, `sig2_nom`, `c_mcc = 2.5`, `min_sat_dur_s = 0.015 s`) were frozen strictly from Boreas-RT Dev/Cal data before any Phase 5 payload was downloaded or evaluated.

---

## 1. Data Provenance, Download Budget & Frame Alignment Audit

| Cohort | Dataset & License | Sequence / Segment | Hardware Streams | Bytes Downloaded | Status Before Phase 5 |
|---|---|---|---:|---:|---|
| **Priority A (Distinct Vehicle)** | **NavINST** (Queen's Univ., Kingston ON; IEEE Access 2025; CC BY 4.0 `doi:10.20383/103.01089`) | `Urban02/2023-11-03-11-07-11-Day/imus.bag` (chunks `100..299`, `t = 249.9–749.7 s`, 499.8 s) | KVH1750 FOG (`200 Hz`, `/novatel/imu`), Xsens MTi-670G MEMS (`100 Hz`, `/xsens/imu`), Livox Mid-360 MEMS (`202 Hz`, `/livox/imu`) | `164,982,223` (`164.98 MB`) | Genuinely untouched distinct physical vehicle |
| **Priority B (Same Platform)** | **Boreas-RT** (UTIAS, Toronto ON; arXiv:2602.16870v3; CC BY-NC-SA 4.0) | `boreas-2024-12-10-12-56` (Regional route) | DMU41 (`200.2 Hz`), Aeva MEMS (`100 Hz`), Applanix POS LV (`200 Hz` ref) | `90,608,991` (`90.61 MB`) | Genuinely untouched Boreas-RT run (1 of 11 unused dual-IMU runs) |
| **Stage K Subtotal** | — | — | — | **`255,591,214`** (`255.59 MB`) | — |
| **Cumulative Project Total** | Prior (`1,669.04 MB`) + Stage K (`255.59 MB`) | — | — | **`1,924,628,623`** (`1,924.63 MB`) | **Under `2,000.00 MB` cap (`75.37 MB` remaining)** |

### 1.1 Critical Physical Frame Verification on NavINST
Prior to running confirmatory evaluation, a 60 s physical-correlation audit (`phase5_navinst_verified_alignment.json`) detected that while `setup_transformations_1.txt` listed `R = I` for `KVH -> XSENS`, the live ROS topics use **NovAtel RFU** (`+x` right, `+y` forward, `+z` up) on `/novatel/imu` versus **ROS FLU** (`+x` forward, `+y` left, `+z` up) on `/xsens/imu` and `/livox/imu`. Applying the exact coordinate-frame convention $R_z(+90^\circ) = [[0,-1,0],[1,0,0],[0,0,1]]$ from FLU to RFU restores cross-sensor correlation to:
- **Xsens -> KVH:** gyro `(+0.9964, +0.9939, +0.9936)`, accel `(+0.9949, +0.9963, +0.9765)`.
- **Livox -> KVH:** gyro `(+0.9613, +0.9225, +0.9756)`, accel `(+0.9708, +0.9776, +0.8588)` (scaled from $g$ to $\mathrm{m/s^2}$).

An initial v1 script launched before this audit was terminated without producing results; the corrected evaluator (`run_phase5_prospective_confirmation_v2.py`) was SHA-256 locked (`SHA256SUMS_V2_RFU_FIX.txt`) prior to running.

### 1.2 Explicit Distinction of Fault Provenance
- **Natural acquisition dropouts (real):** 12 contiguous raw DMU41 driver dropouts (`269.7–309.7 ms`, median `282.2 ms`) in untouched Boreas-RT `boreas-2024-12-10-12-56` (Track 5B-1). No severe natural IMU faults (beyond acquisition dropouts and normal vibration/noise) were observed in the inspected NavINST `Urban02` segment.
- **Injected fault stresses (controlled on real vehicle recordings):** Tracks 5A-1, 5A-2, and 5B-2 inject F1–F8 onto real physical multi-IMU driving waveforms. Track 5A-1 is **strictly non-circular 3-IMU evaluation**: the solver receives ONLY Xsens (primary) + Livox (secondary) and is scored against the completely independent third physical KVH1750 FOG IMU.
- **Matched information & rail controls:** All applicable baselines (`B4_Matched_SatMask`, `B6_SatMask`, `MMCC_SatMask`) receive the exact same scenario-agnostic clipping threshold `tau1` (`0.20 rad/s` gyro, `1.8 m/s^2` accel) via rail-band censoring, eliminating the v1/v1.1 `tau1_arg` asymmetry audited in Phase 1B.

---

## 2. Priority A — Distinct Physical Vehicle Confirmation (NavINST, Kingston ON)

### 2.1 Track 5A-1: True 3-Physical-IMU Non-Circular Evaluation (Xsens 100 Hz + Livox 202 Hz, Scored vs Independent KVH1750 200 Hz FOG, $N = 12$ non-overlapping 5 s windows)

| Channel | Scenario | `B0_Linear` | `B4_M_SatMask` | `B6_SatMask` | `MMCC_SatMask` | `KMRDS_v1_ScenTau` | `KMRDS_v1_ConsTau` | **`KMRDS_Cand_AB`** | vs `MMCC_SatMask` | vs `v1_ScenTau` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| $\omega_z$ | F1 (500 ms drop) | 0.00312 | 0.00323 | **0.00287** | 0.00306 | 0.00310 | 0.00391 | **0.00310** | -1.4% | 0.0% |
| $\omega_z$ | F4 (Saturation) | 0.03215 | 0.00389 | **0.00357** | 0.00373 | 0.00377 | 0.00377 | **0.00377** | -0.9% | 0.0% |
| $\omega_z$ | F5 (Step bias) | 0.08290 | 0.06230 | 0.08217 | 0.08248 | **0.00357** | 0.02112 | **0.00357** | **-95.7%** ($p_{\mathrm{H}}=0.0049$) | 0.0% |
| $\omega_z$ | F7 (Compound) | 0.04613 | 0.00617 | **0.00373** | 0.00386 | 0.02373 | 0.02373 | **0.00518** | -34.0% ($p_{\mathrm{H}}=0.061$) | **-78.2%** ($p_{\mathrm{H}}=0.0049$) |
| $\omega_z$ | F8 (Frozen) | 0.02847 | 0.02120 | 0.02741 | 0.02741 | **0.00558** | 0.01294 | **0.00558** | **-79.7%** ($p_{\mathrm{H}}=0.064$) | 0.0% |
| $a_y$ | F1 (500 ms drop) | 0.33655 | 0.32724 | **0.24039** | 0.24231 | 0.24359 | 0.37550 | **0.24359** | -0.5% | 0.0% |
| $a_y$ | F4 (Saturation) | 0.34382 | 0.57290 | 0.52402 | 0.52841 | **0.28908** | **0.28908** | **0.29976** | **-43.3%** ($p_{\mathrm{H}}=0.0049$) | -3.7% ($p_{\mathrm{H}}=0.189$) |
| $a_y$ | F5 (Step bias) | 1.37447 | 1.19411 | 1.36219 | 1.36639 | **0.89491** | 1.34890 | **0.89491** | **-34.5%** ($p_{\mathrm{H}}=0.064$) | 0.0% |
| $a_y$ | F7 (Compound) | 0.49240 | 0.59042 | 0.54889 | 0.55328 | **0.41846** | **0.41846** | **0.42075** | **-24.0%** ($p_{\mathrm{H}}=0.034$) | -0.5% ($p_{\mathrm{H}}=1.0$) |
| $a_y$ | F8 (Frozen) | 0.75525 | **0.70425** | 0.73916 | 0.73794 | 0.72467 | 0.76904 | **0.72467** | +1.8% ($p_{\mathrm{H}}=0.910$) | 0.0% |

**Key Track 5A-1 Findings:** Against an independent third physical FOG reference on a completely different vehicle, `KMRDS_Cand_AB` preserves K-MRDS's decisive sustained-fault recovery on $\omega_z$ F5 (`-95.7%`, 12/12 wins), $\omega_z$ F8 (`-79.7%`, 10/12 wins), $a_y$ F4 (`-43.3%`, 12/12 wins), $a_y$ F5 (`-34.5%`), and $a_y$ F7 (`-24.0%`, 10/12 wins), while slashing `KMRDS_v1`'s $\omega_z$ F7 error by **78.2%** (12/12 wins, $p_{\mathrm{H}} = 0.0049$) and eliminating all `v1_ConsistentTau` blowups. Honest limitation: on $\omega_z$ F7, pure rail censoring (`B6_SatMask = 0.00373`, `MMCC_SatMask = 0.00386`) still slightly outperforms `KMRDS_Cand_AB` (`0.00518`, 2/12 wins) because the 100 Hz primary Xsens stream has 2-sample clipped spikes (`20 ms >= 15 ms`) that pass the duration gate.

### 2.2 Track 5A-2: Heterogeneous 200 Hz FOG + 100 Hz MEMS (KVH1750 Primary + Xsens Secondary, $N = 12$ windows, Full F1–F8 Suite)

| Channel | Scenario | `B0_Linear` | `B4_M_SatMask` | `B6_SatMask` | `MMCC_SatMask` | `KMRDS_v1_ScenTau` | `KMRDS_v1_ConsTau` | **`KMRDS_Cand_AB`** | vs `MMCC_SatMask` | vs `v1_ScenTau` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| $\omega_z$ | F1 (500 ms drop) | 0.00210 | 0.00112 | **0.00109** | 0.00114 | 0.00113 | 0.00142 | **0.00113** | +0.6% ($p_{\mathrm{H}}=0.0078$) | 0.0% |
| $\omega_z$ | F2 (DMU spikes) | 0.05074 | 0.02509 | **0.00074** | 0.00080 | 0.00080 | 0.03658 | **0.00080** | +0.8% ($p_{\mathrm{H}}=0.0078$) | 0.0% |
| $\omega_z$ | F3 (Sec. spikes) | 0.00000 | 0.00664 | **0.00073** | 0.00079 | 0.00081 | 0.00117 | **0.00081** | -2.6% (NS) | 0.0% |
| $\omega_z$ | F4 (Saturation) | 0.03074 | 0.00113 | **0.00111** | 0.00116 | 0.00115 | 0.00115 | **0.00115** | +0.7% ($p_{\mathrm{H}}=0.0078$) | 0.0% |
| $\omega_z$ | F5 (Step bias) | 0.08215 | 0.07431 | 0.08118 | 0.08125 | **0.00164** | 0.02277 | **0.00164** | **-98.0%** ($p_{\mathrm{H}}=0.0078$) | 0.0% |
| $\omega_z$ | F6 (Sec. bias) | 0.00000 | 0.00954 | **0.00074** | 0.00080 | 0.00079 | 0.01286 | **0.00079** | +1.1% ($p_{\mathrm{H}}=0.0078$) | 0.0% |
| $\omega_z$ | F7 (Compound) | 0.04855 | 0.01192 | **0.00126** | 0.00130 | 0.03943 | 0.03943 | **0.00129** | **+0.9%** ($p_{\mathrm{H}}=0.0088$) | **-96.7%** ($p_{\mathrm{H}}=0.0078$) |
| $\omega_z$ | F8 (Frozen) | 0.02876 | 0.02591 | 0.02817 | 0.02810 | **0.00411** | 0.01813 | **0.00411** | **-85.4%** ($p_{\mathrm{H}}=0.0273$) | 0.0% |
| $a_y$ | F1 (500 ms drop) | 0.33857 | **0.18372** | 0.19315 | 0.19500 | 0.19595 | 0.25281 | **0.19595** | -0.5% (NS) | 0.0% |
| $a_y$ | F2 (DMU spikes) | 0.60867 | 0.50490 | 0.11968 | 0.15505 | **0.11647** | 0.48907 | **0.11647** | +24.9% (NS) | 0.0% |
| $a_y$ | F3 (Sec. spikes) | 0.00049 | 0.04353 | **0.00954** | 0.01375 | 0.01424 | 0.14801 | **0.01424** | -3.6% ($p_{\mathrm{H}}=0.0078$) | 0.0% |
| $a_y$ | F4 (Saturation) | 0.30234 | 0.22734 | 0.26521 | 0.27245 | **0.18469** | **0.18469** | **0.20524** | **+24.7%** ($p_{\mathrm{raw}}=0.016$) | **-11.1%** ($p_{\mathrm{H}}=0.0078$) |
| $a_y$ | F5 (Step bias) | 1.36916 | 1.32548 | 1.36737 | 1.36811 | **0.83969** | 1.34345 | **0.83969** | **+38.6%** ($p_{\mathrm{raw}}=0.021$) | 0.0% |
| $a_y$ | F6 (Sec. bias) | 0.00049 | 0.06039 | **0.00930** | 0.01304 | 0.01342 | 0.16732 | **0.01342** | -2.9% ($p_{\mathrm{H}}=0.0078$) | 0.0% |
| $a_y$ | F7 (Compound) | 0.45211 | 0.28370 | 0.32314 | 0.32969 | 0.31359 | 0.31359 | **0.27675** | +16.1% (NS) | **+11.7%** ($p_{\mathrm{raw}}=0.042$) |
| $a_y$ | F8 (Frozen) | 0.69031 | 0.67067 | 0.68817 | 0.68737 | **0.57411** | 0.70100 | **0.57411** | +16.5% (NS) | 0.0% |

**Key Track 5A-2 Findings (Including Honest Trade-Off Disclosure):**
1. **`KMRDS_v1_ConsistentTau` Catastrophe Eliminated:** Passing scenario-agnostic `tau1` to v1 blew up $\omega_z$ F2 by `46.0×` (`0.03658` vs `0.00080`), $\omega_z$ F5 by `13.9×`, $a_y$ F2 by `4.2×`, and $a_y$ F6 by `12.5×`. `KMRDS_Cand_AB` eliminates every single blowup with **0.00000% regression** vs `v1_ScenarioTau` across all non-saturated scenarios.
2. **Compound `wz F7` Collapse Eliminated (`30.6×` Reduction):** `KMRDS_Cand_AB` drops $\omega_z$ F7 RMSE from `0.03943` to `0.00129 rad/s` (`-96.7%`, 12/12 wins, $p_{\mathrm{H}} = 0.0078$), matching `B6_SatMask` (`0.00126`) and beating `MMCC_SatMask` (`0.00130`, 11/12 wins). On $a_y$ F7, `KMRDS_Cand_AB` (`0.27675`) beats BOTH `v1` (`0.31359`, `-11.7%`) and ALL matched baselines (`0.28370–0.32969`).
3. **Honest Boundary Trade-Off on `ay F4`:** On NavINST 5A-2 $a_y$ F4, `KMRDS_Cand_AB` (`0.20524 m/s^2`) is `+11.1%` higher than `v1_ScenarioTau` (`0.18469 m/s^2`, 0/12 wins), exceeding the strict predeclared `<=5%` non-regression threshold on this single cell because brief `1–2`-sample `ay` peaks clipping at `±1.8 m/s^2` (`5–10 ms < 15 ms`) are treated as outliers rather than sustained rails. Crucially, `KMRDS_Cand_AB` (`0.20524`) **still outperforms every matched comparator** (`B4_M_SatMask = 0.22734`, `B6_SatMask = 0.26521`, `MMCC_SatMask = 0.27245`).

---

## 3. Priority B — Genuinely Untouched Boreas-RT Confirmation (`boreas-2024-12-10-12-56`, Regional)

### 3.1 Track 5B-1: 12 Real Natural DMU41 Acquisition Dropouts (`269.7–309.7 ms`, median `282.2 ms`)

| Axis | `B0_Linear` | `B2_Sec_LP10` | `B4_Matched` | `B6_StudT` | `MMCC_NoPar` | `KMRDS_v1` | **`KMRDS_Cand_AB`** | Reduction vs `B0` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| $\omega_x$ (rad/s) | 0.00990 | 0.00325 | 0.00319 | 0.00318 | 0.00319 | 0.00319 | **0.00319** | **-67.8%** |
| $\omega_y$ (rad/s) | 0.00958 | 0.00434 | 0.00423 | 0.00422 | 0.00424 | 0.00424 | **0.00424** | **-55.7%** |
| $\omega_z$ (rad/s) | 0.00280 | 0.00189 | 0.00186 | 0.00186 | 0.00186 | 0.00186 | **0.00186** | **-33.6%** |
| $a_x$ ($\mathrm{m/s^2}$) | 0.40768 | 0.29383 | 0.28353 | 0.29476 | 0.29529 | 0.29624 | **0.29624** | **-27.3%** |
| $a_y$ ($\mathrm{m/s^2}$) | 0.33557 | 0.21832 | 0.21729 | 0.21831 | 0.21801 | 0.21784 | **0.21784** | **-35.1%** |
| $a_z$ ($\mathrm{m/s^2}$) | 0.34410 | 0.23852 | 0.23893 | 0.24131 | 0.23902 | 0.23897 | **0.23897** | **-30.6%** |

Combined with Tunnel (`33` dropouts across 10 runs) and Stage J Outdoor (`47` dropouts across 4 runs), K-MRDS has now been validated across **92 real natural Boreas-RT DMU41 driver dropouts spanning 15 runs and 4 route categories** (Tunnel, Skyway, Glen Shields, Regional). `KMRDS_Cand_AB` is bit-for-bit identical to `KMRDS_v1` on all 12 untouched natural dropouts.

### 3.2 Track 5B-2: Untouched Same-Platform Fault Suite ($N = 8$ non-overlapping windows)
- **`wz F7`:** `KMRDS_Cand_AB = 0.00244` vs `KMRDS_v1 = 0.02853` (**`-91.5%` / `11.7×` reduction**, 8/8 wins, $p_{\mathrm{raw}}=0.0078$), matching `MMCC_SatMask` (`0.00244`) and `B6_SatMask` (`0.00240`).
- **`ay F4`:** `KMRDS_Cand_AB = 0.21406` **improves** over `KMRDS_v1` (`0.22203`, `-3.6%`) AND beats ALL matched comparators (`B4_M_SatMask = 0.26309`, `B6_SatMask = 0.34470`, `MMCC_SatMask = 0.34972`, 8/8 wins vs `B6`/`MMCC`).
- **`ay F7`:** `KMRDS_Cand_AB = 0.32948` improves over `KMRDS_v1` (`0.36675`, `-10.2%`, 7/8 wins) and beats `B6_SatMask` (`0.40774`) and `MMCC_SatMask` (`0.41248`).
- **Sustained faults (`F5`, `F8`):** `wz F5 = 0.00163` vs `0.0743–0.0819` (`-98.0%`, 8/8 wins); `wz F8 = 0.00405` vs `0.0691–0.0761` (`-94.7%`, 8/8 wins); `ay F5 = 0.5818` vs `1.327–1.370` (`-57.5%`, 7–8/8 wins).

---

## 4. External Validity Scope & Explicit Limitations
1. **Multi-vehicle scope:** Confirmation now spans **two distinct physical vehicles, two cities, and five physical IMU models** (Toronto Boreas-RT: DMU41 + Aeva + Applanix; Kingston NavINST: KVH1750 + Xsens MTi-670G + Livox Mid-360). However, statistical inference within each platform remains bounded to the tested urban/regional driving sequences (12 windows per NavINST track from 1 `Urban02` traversal; 8 windows + 12 natural dropouts from 1 untouched Boreas-RT Regional traversal) and does not represent an exhaustive fleet-level guarantee.
2. **Natural-fault boundary:** Real observed faults across both datasets consist solely of natural DMU41 acquisition dropouts (driver-induced gaps). Severe bias jumps (F5), hardware saturation (F4), compound spikes+rails (F7), and frozen registers (F8) are evaluated via controlled injections onto real on-road multi-IMU waveforms.
3. **Low-excitation freeze (`ay F8`) boundary:** Across all three tracks, $a_y$ F8 remains near parity with matched baselines (`0.725` vs `0.704` in 5A-1; `0.574` vs `0.671` in 5A-2; `0.601` vs `0.615` in 5B-2) because straight-road lateral acceleration naturally hovers near $0\,\mathrm{m/s^2}$ with low parity SNR relative to MEMS vibration noise.
