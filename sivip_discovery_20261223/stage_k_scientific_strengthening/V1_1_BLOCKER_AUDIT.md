# Stage K — Phase 1: Comprehensive v1.1 Scientific Blocker Audit (`V1_1_BLOCKER_AUDIT.md`)

**Baseline Reference:** `TruongTQ261531/RAS-Crash`, commit `e0d4ad3` (K-MRDS v1 + Stage J + `manuscript_v1_1`).  
**Supporting Receipts:** `PRIOR_ART_COMPARISON.csv`, `MATCHED_INFORMATION_AUDIT.json`, `STATISTICAL_REASSESSMENT.csv`, `phase1b_saturation_fairness_f47.csv`, `phase1b_consistent_tau_all_scenarios.csv`, `phase1c_reference_alignment_sensitivity.csv`.

---

## 1. Phase 1A — Closest Prior-Art Audit (`PRIOR_ART_COMPARISON.csv`)

All five specified closest prior-art works were verified via Crossref, OpenAlex, and institutional/publisher metadata. Because IEEE Xplore and ScienceDirect full texts are paywalled (`OA: False`), all five are explicitly marked `PARTIAL_ABSTRACT_METADATA` or `PARTIAL_METADATA_PAYWALL`, and **we do not assert complete non-overlap where full-text equations could not be inspected**.

| Work | Verified Core Mechanism | Honest Overlap & Access Caveat | Non-Subsumed K-MRDS Contribution |
|---|---|---|---|
| **Xiao & Lu (2021)**, *RCAE*, `10.1109/RCAE53607.2021.9638917` | Asymmetric RINS (FOG INS + MEMS INS), sequential Sage-Husa KF, piecewise SPRT + velocity numerical differentiation for fault diagnosis (simulations). | Establishes asymmetric-precision FOG+MEMS redundant INS FDI. Full text paywalled. | Operates on causal INS navigation/velocity states rather than raw asynchronous 6-axis multi-rate waveform restoration, sparse batch MCC smoothing, Prop. 1 M-estimator IRLS weight-dominance scaling, or rail declipping. |
| **Xiao et al. (2024)**, *IEEE Sensors J.* 24(17):28100–28110, `10.1109/JSEN.2024.3425589` | **Closest prior art on asymmetric dual-IMU ($M=2$) FDD:** Asymmetric Dual Redundant IMU (ARIMU: high- + low-precision sensors in orthogonal dual structure), centered parity vectors, combined GLT + fading SPRT (FSPRT) + deviation-consistency-test diagnosis (simulations + semi-physical tests). | **Critical overlap caveat:** Directly targets asymmetric dual-IMU FDD. Because full text is paywalled, we cannot verify whether their deviation-consistency test overlaps with temporal variance/jump parity checks. **K-MRDS MUST cite Xiao & Lu (2021) and Xiao et al. (2024) and MUST NOT claim to be the first asymmetric dual-IMU FDI work.** | K-MRDS solves a distinct signal-restoration problem: joint asynchronous multi-rate continuous waveform + slow relative bias estimation ($\mathbf{H}_1, \mathbf{H}_2$ + 3D lever-arm transport + natural dropouts), derives Prop. 1 local IRLS breakdown scaling across Huber/Student-$t$/MCC under $\alpha \ll 1$, includes one-sided rail saturation handling, and validates on real on-road automotive multi-IMU drives. |
| **Wang et al. (2021)**, *IEEE TAC* 66(3):1270–1277, `10.1109/TAC.2020.2997315` | Recursive fixed-interval Maximum Correntropy RTS (MC-RTS) smoother for nonlinear systems under shot/multimodal noise. | Establishes fixed-interval MCC smoothing; MCC smoothing alone is **not novel**. | Single-sensor / synchronous recursive framework; no heterogeneous dual-sensor precision breakdown ($\alpha \ll 1$), no asynchronous $\mathbf{H}_1/\mathbf{H}_2$ + lever-arm bias model, no $M=2$ persistent fault symmetry breaker, no saturation rail model. |
| **Lu et al. (2021)**, *Signal Processing* 188:108215, `10.1016/j.sigpro.2021.108215` | Maximum Mixture Correntropy (MMCC) multi-bandwidth nonlinear filter and smoother. | Establishes multi-bandwidth MCC smoothing; directly implemented as `MMCC_DualRTS_NoParity`. | Empirically verified in Stage J Phase 4 & 5 that matched MMCC without $M=2$ parity breaking still collapses on sustained primary step/freeze faults ($\omega_z$ F5: `0.0818` vs `0.0012`; F8: `0.0508` vs `0.0031`). |
| **Mounier et al. (2025)**, *IEEE Sensors J.* 25(6):9998–10014, `10.1109/JSEN.2025.3536806` | Bank of auxiliary KFs + Differential Evolution (DE) FDI threshold optimization for **homogeneous multi-IMU ($M \ge 3$ MEMS)** urban road navigation. | Real automotive road-test multi-IMU FDI. Full text paywalled (abstract verified). | Targets causal positioning with homogeneous $M\ge 3$ MEMS arrays and offline DE tuning; does not address minimal $M=2$ heterogeneous precision asymmetry, raw multi-rate waveform restoration, Prop. 1 breakdown, or rail declipping. |

**Phase 1A Blocker Verdict:** **`PARTIAL -> ACTIONABLE`** — Must add Xiao & Lu (2021) and Xiao et al. (2024) to Related Work and Bibliography, narrow all novelty phrasing so K-MRDS never claims first asymmetric dual-IMU FDI, and explicitly note full-text paywall verification boundaries where applicable.

---

## 2. Phase 1B — Saturation Metadata (`tau1_arg`) & Comparison Fairness Audit

### 2.1 Structural Fairness Defect Identified in Study 2 & Phase 5
Inspecting `stage_g/run_confirmatory_eval.py` (L152, L179, L202) and `stage_j_hardening/run_phase5_bounded_confirmation.py` (L222–223) reveals a **material information asymmetry** in v1/v1.1:
1. **Scenario-label-dependent `tau1_arg`:** `clip_tau` (`0.20 rad/s` for $\omega_z$, `1.8 m/s²` for $a_y$) is an **artificial scenario-injected clipping threshold** (far below the DMU41 physical datasheet range of $\pm 8.55\,\mathrm{rad/s}$ and $\pm 98.1\,\mathrm{m/s^2}$). It was passed as `tau1_arg = clip_tau` **only** during `F4_DMU_Saturation` and `F7_Compound_Drop_Spikes_Sat`, and set to `None` in `F1, F2, F3, F5, F6, F8`.
2. **Comparator asymmetry:** `tau1_arg` was supplied **exclusively** to `KMRDS_Proposed`, while **zero** baselines (`B0–B7`, `B4_Matched`, `B7_Matched`, `MMCC_NoParity`) received `tau1_arg`.

### 2.2 Quantitative Post-Hoc Matched-Information Diagnostic (40 Previously Accessed Tunnel Windows)
*(Explicitly labeled post-hoc diagnostic on exposed Tunnel data; all historical v1 F4/F7 CSVs preserved untouched.)*

| Channel & Scenario | `KMRDS_v1` (with `tau1`) | `KMRDS_v1` (`tau1=None`) | `KMRDS_SatMaskOnly` | `B4_Matched` (no `tau1`) | **`B4_Matched_SatMask`** | **`B6_StudT_SatMask`** | **`MMCC_SatMask`** |
|---|---:|---:|---:|---:|---:|---:|---:|
| **$\omega_z$ F4 Sat** | `0.00121` | `0.01991` | `0.00121` | `0.05693` | **`0.00121`** | **`0.00118`** | **`0.00121`** |
| **$\omega_z$ F7 Comp** | `0.02701` | `0.02090` | **`0.00211`** | `0.06165` | `0.01621` | **`0.00203`** | **`0.00210`** |
| **$a_y$ F4 Sat** | **`0.19923`** | `0.27092` | `0.31533` | `0.26483` | `0.27713` | `0.31748` | `0.31721` |
| **$a_y$ F7 Comp** | `0.31832` | `0.32046` | `0.35758` | `0.35587` | **`0.30788`** | `0.35796` | `0.36198` |

**Three Critical Mechanistic Findings:**
1. **$\omega_z$ F4 `+97.9%` advantage over `B4_Matched`/`MMCC` was 100% driven by unequal rail metadata (`tau1`)!** When `B4_Matched`, `B6_StudT`, and `MMCC` receive the exact same `tau1 = 0.20` via simple rail censoring (`|y1| >= tau1 - tol`), ALL of them achieve `0.00118–0.00121 rad/s`, matching or edging `KMRDS_v1` (`0.00121`). Conversely, without `tau1`, `KMRDS_v1_NoTau` (`0.01991`) still beats `B4_Matched_NoTau` (`0.05693`) and `MMCC_NoTau` (`0.06180`) by `~65–68%` via $M=2$ parity breaking, but does NOT achieve `0.00121`.
2. **$\omega_z$ F7 (`0.02701`) is actually HURT by v1's one-sided hinge!** Simple rail censoring reduces K-MRDS error on $\omega_z$ F7 by **12.8×** (`0.02701 -> 0.00211`, matching `MMCC_SatMask = 0.00210` and `B6_StudT_SatMask = 0.00203`) because isolated rail-clipped spikes at $y_1 = \pm\tau_1$ while $x_{\mathrm{true}} \approx 0$ activate v1's wide-scale (`sat_sc1 = 0.20*tau1 = 0.04`) one-sided hinge and pull $\hat{x}$ toward the rail!
3. **Genuine regime where the one-sided hinge helps (`a_y F4`):** On noisy lateral acceleration `a_y F4`, simple rail censoring (`SatMask`: `0.2771–0.3175`) discards useful lower-bound information and performs *worse* than `NoTau`, whereas K-MRDS's one-sided hinge (`0.19923`) outperforms BOTH `NoTau` (`0.2648–0.2709`, `-24.8%`) and `SatMask` (`0.2771–0.3175`, `-28.1%` to `-37.2%`).
4. **Scenario-agnostic consistent `tau1` exposes severe v1 defect (`phase1b_consistent_tau_all_scenarios.csv`):** Passing `tau1 = 0.20 / 1.8` consistently across all F1–F8 causes v1 to blow up on unclipped scenarios where `|y1| > tau1` (`mean 183–409 samples/window` strictly exceed `tau1`!): `wz F2` degrades **30×** (`0.00087 -> 0.02600`), `wz F5` degrades **28×** (`0.00120 -> 0.03405`), and `ay F5` degrades **3.2×** (`0.3653 -> 1.1778`) — directly triggering the out-of-rail RHS bug (`solver.py` L459 uses `y1` instead of `±tau1`) AND misclassifying unclipped signals as hardware saturation!

**Phase 1B Blocker Verdict:** **`FAIL (CRITICAL FAIRNESS & IMPLEMENTATION DEFECT)`** — Must (i) NEVER pass scenario-label-derived `tau1` asymmetrically to K-MRDS alone in new evaluations, (ii) explicitly disclose the historical F4/F7 `tau1` asymmetry and matched `SatMask` numbers in the manuscript, and (iii) evaluate Candidate A/B in Phase 2 to fix the out-of-rail RHS bug and distinguish genuine flat-topped rail clipping from unclipped excursions/spikes.

---

## 3. Phase 1C — Reference Integrity & Window-Median Alignment Audit

Applanix `gps_post_process.csv` columns verified: `GPSTime, easting, northing, altitude, vel_east, vel_north, vel_up, roll, pitch, heading, angvel_z, angvel_y, angvel_x, accelz, accely, accelx, latitude, longitude`.

- **Zero Solver Leakage Confirmed:** Applanix `a_g, w_g` never enter `solve_kmrds_1d` or any baseline (`B0–B7`, `B4_Matched`, `B7_Matched`, `MMCC_NoParity`).
- **Window-Specific Median Alignment (`gt_med = a_g + median(y1 - a_g)` on observed 4 s margins):** Because Applanix `accelx/y/z` is gravity-removed linear acceleration whereas DMU41/Aeva measure specific force ($\mathbf{f} = \mathbf{a} - \mathbf{g}$), Study 1 and Phase 5 added a per-window scalar median shift (`+9.786 m/s²` on $a_z$, `-0.156 / +0.074 m/s²` on $a_x / a_y$ in Tunnel; `+9.788 / -0.098 / +0.063 m/s²` in Outdoor Phase 5).
- **Impact Assessment (`phase1c_reference_alignment_sensitivity.csv`):** Replacing per-window median alignment with **pure physics-based gravity projection** (`gt_phys = a_g + R_body_world(roll, pitch) @ [0, 0, g]`, ZERO `y1` alignment!) or gravity projection plus static DMU-vs-Applanix sensor bias (`gt_phys_debias`) yields:

| Cohort & Axis | Method | `gt_med` (existing) | `gt_phys` (zero `y1` shift) | `gt_phys_debias` (grav + static bias) |
|---|---|---:|---:|---:|
| **Tunnel $a_x$ (33)** | `B0` / `B4_M` / `K-MRDS` | `0.4553 / 0.2725 / 0.2806` | `0.5173 / 0.4037 / 0.4093` | `0.4528 / 0.2742 / 0.2817` |
| **Tunnel $a_y$ (33)** | `B0` / `B4_M` / `K-MRDS` | `0.3560 / 0.2242 / 0.2496` | `0.4410 / 0.3631 / 0.3885` | `0.3559 / 0.2270 / 0.2524` |
| **Tunnel $a_z$ (33)** | `B0` / `B4_M` / `K-MRDS` | `0.2890 / 0.2194 / 0.2239` | `0.2888 / 0.2208 / 0.2255` | `0.2893 / 0.2194 / 0.2239` |
| **Outdoor $a_x$ (47)** | `B0` / `B4_M` / `K-MRDS` | `0.6099 / 0.4045 / 0.4625` | `0.6577 / 0.4647 / 0.5193` | `0.6122 / 0.4066 / 0.4641` |
| **Outdoor $a_y$ (47)** | `B0` / `B4_M` / `K-MRDS` | `0.5034 / 0.3210 / 0.3347` | `0.5767 / 0.3997 / 0.4144` | `0.5071 / 0.3220 / 0.3351` |
| **Outdoor $a_z$ (47)** | `B0` / `B4_M` / `K-MRDS` | `0.4121 / 0.3127 / 0.3228` | `0.4110 / 0.3129 / 0.3228` | `0.4120 / 0.3127 / 0.3228` |

**Findings:**
1. On $a_z$, `gt_med` and `gt_phys` agree to within `0.0016 m/s²` (`mean_phys_res = -0.013 m/s²`, intra-window gravity variation `0.005–0.007 m/s²`).
2. On horizontal $a_x, a_y$, `gt_phys` includes a static DMU41-vs-Applanix mounting tilt/bias residual (`-0.196 / -0.023 m/s²` in Tunnel; `-0.069 / +0.056 m/s²` outdoor) that shifts all methods' RMSE upward equally by `~0.06–0.13 m/s²`; once static bias is removed (`gt_phys_debias`), RMSE agrees with `gt_med` to within `0.003 m/s²` despite `~0.17 m/s²` intra-window pitch/roll gravity swing.
3. **Every relative method ranking is 100% invariant** across all three reference definitions. Nevertheless, the per-window median alignment on accelerometer evaluation targets MUST be explicitly disclosed in the manuscript as a shared evaluation-target convention (not solver leakage).

**Phase 1C Blocker Verdict:** **`PASS WITH MANDATORY DISCLOSURE`**.

---

## 4. Phase 1D — Comprehensive 16-Cell Statistical Reassessment (`STATISTICAL_REASSESSMENT.csv`)

### 4.1 Complete Reconciliation of All 16 Study 2 Cells (`N=10` Sequence Clusters, Holm $m=16$)

| Comparator Selection Rule | Post-Hoc Selected from Test Mean? | K-MRDS-Favorable Sig. ($p_{\mathrm{holm}} \le 0.05$) | Comparator-Favorable Sig. ($p_{\mathrm{holm}} \le 0.05$) | Non-Significant ($p_{\mathrm{holm}} > 0.05$) |
|---|---:|---:|---:|---:|
| **`BEST_MATCHED`** (Stage J) | **YES** (selection bias!) | **5** (`wz F4,F5,F8`; `ay F4,F5`) | **6** (`wz F1,F2,F3,F6`; `ay F1,F2`) | **5** (`wz F7`; `ay F3,F6,F7,F8`) |
| **`BEST_ORIG`** (v1 pool) | **YES** (selection bias!) | **5** (`wz F4,F5,F8`; `ay F4,F5`) | **5** (`wz F1,F2,F3,F6`; `ay F2`) | **6** (`wz F7`; `ay F1,F3,F6,F7,F8`) |
| **`FIXED: B4_Matched_VibLP_QGap`** | NO (pre-specified) | **11** | **1** (`ay F1`) | **4** |
| **`FIXED: B5_Huber_MR_DualRTS`** | NO (pre-specified) | **8** | **3** (`wz F2,F6`; `ay F2`) | **5** |
| **`FIXED: B6_StudentT_MR_DualRTS`** | NO (pre-specified) | **5** (`wz F4,F5,F8`; `ay F4,F5`) | **5** (`wz F2,F6`; `ay F2` + 2 small) | **6** |
| **`FIXED: B7_Matched_VibLP`** | NO (pre-specified) | **12** | **2** (`wz F1,F3`) | **2** |
| **`FIXED: MMCC_DualRTS_NoParity`** | NO (pre-specified) | **5** (`wz F4,F5,F8`; `ay F4,F5`) | **1** (`wz F3`) | **10** |

### 4.2 Distinguishing Statistical Significance vs. Practical Severity (All 6 Comparator-Favorable Cells under `BEST_MATCHED`)
Reporting ONLY the 5 K-MRDS-favorable cells in `manuscript_v1_1` was **statistically incomplete**. Under `BEST_MATCHED`, all 6 comparator-favorable significant cells must be disclosed alongside their **absolute error magnitude**:
- **Four gyroscope cells with sub-millirad/s absolute differences (statistically significant at $N=10$ because K-MRDS's tiny smoothing regularization is systematic, yet negligible in absolute magnitude):**
  - `wz F1` vs `B7`: `0.000983` vs `0.000702 rad/s` (`diff = -0.000281 rad/s`, `p_holm = 0.0313`)
  - `wz F2` vs `B6`: `0.000872` vs `0.000829 rad/s` (`diff = -0.000043 rad/s`, `p_holm = 0.0313`)
  - `wz F3` vs `B7`: `0.000867` vs `0.000412 rad/s` (`diff = -0.000455 rad/s`, `p_holm = 0.0313`)
  - `wz F6` vs `B6`: `0.000852` vs `0.000810 rad/s` (`diff = -0.000042 rad/s`, `p_holm = 0.0313`)
- **Two accelerometer cells with practically modest comparator edges:**
  - `ay F1` vs `B4_Matched`: `0.1235` vs `0.1074 m/s²` (`diff = -0.0161 m/s²`, `-15.0%`, `p_holm = 0.0352`)
  - `ay F2` vs `B6`: `0.2373` vs `0.1961 m/s²` (`diff = -0.0412 m/s²`, `-21.0%`, `p_holm = 0.0313`) — caused by K-MRDS's redescending MCC kernel slightly over-rejecting sharp legitimate road bumps compared to Student-$t$'s gentler polynomial tail.
- **By contrast, the 5 K-MRDS-favorable cells reflect catastrophic baseline collapse (orders of magnitude larger absolute errors):**
  - `wz F5` (`0.00120` vs `0.07431`, `+0.0731 rad/s`), `wz F8` (`0.00307` vs `0.04614`, `+0.0431 rad/s`), `ay F5` (`0.3653` vs `0.8510`, `+0.4857 m/s²`), plus `wz F4` (`+0.0557 rad/s`, **noting the Phase 1B `tau1` metadata confound!**) and `ay F4` (`+0.0656 m/s²`, **retained even against `SatMask`!**).
- **Important statistical discipline:**
  1. Selecting `BEST_ORIG` or `BEST_MATCHED` from test-set means introduces **post-hoc comparator selection bias** (making the comparator rule an optimistic per-cell oracle across 9 methods). All new prospective experiments (Phase 4–5) MUST predeclare **fixed** comparator families (`K-MRDS` vs each fixed baseline separately, e.g., `B4_Matched`, `B6`, `B7_Matched`, `MMCC_NoParity`, and `B4_Matched_SatMask` / `MMCC_SatMask` when rail metadata is provided).
  2. Non-significant cells (`p_holm > 0.05`) are NOT proofs of equivalence (especially at $N=10$ clusters where exact Wilcoxon power is discrete).

**Phase 1D Blocker Verdict:** **`PARTIAL -> ACTIONABLE`** — Full 16-cell breakdown + fixed-comparator Holm reporting mandatory in revised manuscript and Phase 4 protocol.
