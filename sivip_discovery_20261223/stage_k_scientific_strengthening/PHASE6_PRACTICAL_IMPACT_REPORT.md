# Stage K — Phase 6 Practical Impact, Causal/Fixed-Lag Trade-Offs, Planar Kinematics & Runtime Report

**Date:** 2026-12-26  
**Cohort (Phase 6A/6B):** Eligible Boreas-RT Dev/Cal sequences (`N = 12` non-overlapping 5 s windows across 6 sequences: `boreas-2024-12-03-13-13`, `boreas-2024-12-05-14-25`, `boreas-2024-12-23-17-01`, `boreas-2024-12-04-11-45`, `boreas-2024-12-04-11-56`, `boreas-2024-12-04-12-08`; zero tuning on locked confirmatory cohorts).  
**Source Data:** `phase6_causal_and_kinematic.csv`, `phase6_runtime_latency.json`, `phase7_diagnostic_regression_accessed.csv`.

---

## 1. Phase 6A & 6B: Strictly Causal (0 ms) vs Fixed-Lag (500 ms) vs Offline (5 s) & Planar Kinematic Drift

**Strict Causality Guarantee:** `Causal_DualKF_MCC_0ms` accesses zero future samples and uses a strictly causal 2nd-order Butterworth IIR (`scipy.signal.lfilter`, NEVER `filtfilt`) for MEMS accelerometer vibration suppression, a stable 2-state `[x, b]` random-walk + slow-bias model with Joseph-form covariance updates, causal rail-band censoring, and causal MCC innovation weighting. `FixedLag_KMRDS_500ms` enforces a hard `500 ms` maximum future lookahead (`2.0 s` past + `0.5 s` lookahead, `0.25 s` stride).

### 1.1 Yaw Rate ($\omega_z$) Full-Window RMSE (rad/s) and 5 s Integrated Planar Heading Drift (deg)

| Scenario | `B0_Linear` (RMSE / deg) | `B4_Matched` (RMSE / deg) | `Causal_DualKF_MCC_0ms` (RMSE / deg) | `FixedLag_KMRDS_500ms` (RMSE / deg) | **`Offline_KMRDS_Cand_5s`** (RMSE / deg) |
|---|---:|---:|---:|---:|---:|
| F1 (500 ms drop) | 0.00239 / 0.149° | 0.00097 / 0.012° | 0.00140 / 0.069° | 0.00098 / 0.019° | **0.00097 / 0.012°** |
| F4 (Saturation) | 0.15999 / 26.37° | 0.14660 / 26.36° | 0.17219 / 39.97° | 0.00302 / **0.411°** | **0.00175 / 0.152°** |
| F5 (Step bias) | 0.08206 / 12.88° | 0.07432 / 12.88° | 0.07938 / 12.90° | 0.08312 / 13.23° | **0.00119 / 0.039°** |
| F7 (Compound) | 0.16629 / 26.47° | 0.14865 / 26.47° | 0.18353 / 43.45° | 0.07383 / 10.36° | **0.00177 / 0.151°** |
| F8 (Frozen) | 0.07215 / 10.48° | 0.06497 / 10.48° | 0.07312 / 11.75° | 0.06113 / 7.80° | **0.00312 / 0.277°** |

### 1.2 Lateral Acceleration ($a_y$) Full-Window RMSE ($\mathrm{m/s^2}$) and 5 s Integrated Planar Velocity Drift ($\Delta v_y$, m/s)

| Scenario | `B0_Linear` (RMSE / m/s) | `B4_Matched` (RMSE / m/s) | `Causal_DualKF_MCC_0ms` (RMSE / m/s) | `FixedLag_KMRDS_500ms` (RMSE / m/s) | **`Offline_KMRDS_Cand_5s`** (RMSE / m/s) |
|---|---:|---:|---:|---:|---:|
| F1 (500 ms drop) | 0.1916 / 0.163 | **0.0960 / 0.009** | 0.4711 / 0.060 | 0.0985 / 0.013 | 0.0990 / 0.011 |
| F4 (Saturation) | 0.3605 / 0.333 | 0.3482 / 0.333 | 0.5319 / 0.274 | 0.2227 / 0.151 | **0.2207 / 0.142** |
| F5 (Step bias) | 1.3676 / 3.746 | 1.3273 / 3.746 | 1.4445 / 3.773 | 1.3839 / 3.838 | **0.3026 / 0.335** |
| F7 (Compound) | 0.4732 / 0.343 | 0.4279 / 0.359 | 0.5437 / 0.286 | 0.3176 / 0.156 | **0.3153 / 0.144** |
| F8 (Frozen) | 0.7257 / 1.785 | 0.7044 / 1.785 | 0.9047 / 1.813 | 0.7237 / 1.786 | **0.5854 / 1.258** |

**Key Mechanistic Insights (Disentangling Algorithmic Effect from Offline Lookahead):**
1. **Dropouts (F1) and Rail Saturation (F4) work at 500 ms fixed lag:** `FixedLag_KMRDS_500ms` cuts $\omega_z$ F4 heading drift by **64.2×** (`26.36° -> 0.411°`) and $a_y$ F4/F7 lateral $\Delta v_y$ drift by **2.2×–2.3×** (`0.333 -> 0.151 m/s`; `0.359 -> 0.156 m/s`), matching offline 5 s K-MRDS on `F1`, `ay F4`, and `ay F7`.
2. **Sustained Unflagged Faults (F5, F8) fundamentally require multi-second bidirectional context:** Neither a strictly causal 0 ms KF nor a 2.5 s sliding window (`500 ms` lag) can reliably break $M=2$ symmetry when a 1.5–1.75 s fault spans most of the active window without both pre-fault and post-fault anchors. Offline 5 s K-MRDS cuts 5 s heading drift by **328×** on F5 (`12.88° -> 0.039°`), **174×** on F4 (`26.36° -> 0.152°`), **176×** on F7 (`26.47° -> 0.151°`), and **38×** on F8 (`10.48° -> 0.277°`), and cuts lateral $\Delta v_y$ drift by **11.2×** on $a_y$ F5 (`3.75 -> 0.335 m/s`).
3. **Explicit Kinematic Scope:** These metrics report single-axis planar heading ($\int |\hat{\omega}_z - \omega_z|\,dt$) and lateral velocity ($\int |\hat{a}_y - a_y|\,dt$) error proxies over 5 s ordinary driving segments—NOT full 3D INS position/attitude recovery or accident-reconstruction validation.

---

## 2. Phase 6C: CPU Runtime, Throughput & Latency Scaling

Measured on Linux x86\_64 (4-vCPU VM, Python 3.12, SciPy sparse LU, single-threaded solve, 5 repetitions per length):

| Grid Length $N$ | Window Duration (s) | Offline K-MRDS Mean (ms) | Median (ms) | p95 (ms) | Batch Throughput ($\times$ real time) | Algorithmic Latency |
|---:|---:|---:|---:|---:|---:|---|
| 250 | 1.25 | 38.43 | 38.04 | 40.62 | 32.5× | 1.25 s window + 38 ms compute |
| 500 | 2.50 | 41.89 | 41.57 | 43.31 | 59.7× | 2.50 s window + 42 ms compute |
| **1000** | **5.00** | **45.48** | **45.23** | **46.99** | **109.9×** | **5.00 s window + 45 ms compute** |
| 2000 | 10.00 | 72.23 | 72.04 | 74.11 | 138.4× | 10.0 s window + 72 ms compute |
| 4000 | 20.00 | 98.33 | 98.26 | 100.89 | 203.4× | 20.0 s window + 98 ms compute |

- Strictly causal 2-state KF (`N = 1000`): `49.96 ms` per 5 s (`50.0 µs/sample` pure Python loop; zero lookahead latency).
- **Clear Throughput vs Latency Distinction:** Offline K-MRDS achieves `109.9×` batch throughput on 5 s windows (`203.4×` at 20 s) with empirical $\mathcal{O}(N)$ scaling (`45.5 ms` -> `98.3 ms` for 4× length), suitable for offline mapping, post-event forensic analysis, and buffered monitoring; it is **not** a 0 ms closed-loop control filter.

---

## 3. Phase 7 Diagnostic Regression on Previously Accessed Cohorts (DIAGNOSTIC ONLY — NOT Fresh Confirmation)

Evaluated strictly as a non-confirmatory regression check on previously accessed `Tunnel_40w` and `OutdoorP5_16w` (`phase7_diagnostic_regression_accessed.csv`):

| Cohort / Channel / Scenario | `B4_M_SatMask` | `MMCC_SatMask` | `KMRDS_v1_ScenTau` | **`KMRDS_Cand_AB`** | Diagnostic Note |
|---|---:|---:|---:|---:|---|
| Tunnel 40w / $\omega_z$ / F7 | 0.01621 | **0.00210** | 0.02701 | **0.00305** | **8.86× reduction vs v1** (no regression on F1–F6, F8) |
| Tunnel 40w / $a_y$ / F4 | 0.27713 | 0.31721 | 0.19923 | **0.19869** | **-0.3% better than v1**; -28.3% vs `B4_M_SatMask` |
| Tunnel 40w / $a_y$ / F7 | 0.30788 | 0.36198 | 0.31832 | **0.27247** | **-14.4% better than v1**; beats ALL matched baselines |
| OutdoorP5 16w / $\omega_z$ / F7 | 0.01570 | **0.00204** | 0.03044 | **0.00376** | **8.10× reduction vs v1** (no regression on F1–F6, F8) |
| OutdoorP5 16w / $a_y$ / F4 | 0.25747 | 0.34306 | **0.23921** | 0.24428 | +2.1% vs v1; still beats `B4_M_SatMask` & `MMCC_SatMask` |
| OutdoorP5 16w / $a_y$ / F7 | 0.30587 | 0.41373 | 0.34639 | **0.31615** | **-8.7% better than v1**; beats `MMCC_SatMask` (-23.6%) |
| All non-saturated (F1–F3, F5–F6, F8) | — | — | Exact match | **Exact match** | `0.00000%` difference across every window |
