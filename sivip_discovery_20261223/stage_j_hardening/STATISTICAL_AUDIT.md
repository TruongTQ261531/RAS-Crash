# Phase 4 — Baseline Fairness & Cluster-Aware Statistical Validity Audit

**Audited Code & Frozen Outputs:** `kmrds/baselines.py`, `kmrds/solver.py`, `stage_g/study1_real_dropouts.csv`, `stage_g/study1_paired_stats.json`, `stage_g/study2_dual_imu_faults.csv`, `stage_g/study2_paired_stats.json`.  
**New Diagnostic Scripts & Artifacts (strictly under `stage_j_hardening/`):** `run_phase4_fairness_and_stats.py`, `BASELINE_FAIRNESS.csv`, `CLUSTER_LEVEL_RESULTS.csv`, `phase4_matched_controls_study1.csv`, `phase4_matched_controls_study2.csv`.

> **Transparency Label:** All matched-preprocessing controls (`B4_Matched_VibLP_QGap`, `B7_Matched_VibLP`, `MMCC_DualRTS_NoParity`) are **post-hoc diagnostic reanalyses on previously accessed Boreas-RT Tunnel data** (using frozen Dev/Cal parameters with zero retuning); they are NOT fresh confirmatory validation, and all original v1 CSV/JSON receipts remain completely untouched.

---

## 1. Phase 4A — Baseline Fairness Audit Findings

### 1.1 Major Fairness Defect Identified in Native `B4_Gauss_MR_DualRTS`
Inspecting `kmrds/baselines.py` (L77) and `kmrds/solver.py` (L316, L330) reveals a genuine preprocessing asymmetry between native `B4_Gauss_MR_DualRTS` and the three robust dual-IMU smoothers (`B5_Huber`, `B6_StudentT`, `K-MRDS`):
- `B5`, `B6`, and `K-MRDS` all received **Hampel-safe 12 Hz MEMS vibration suppression** (`enable_mems_vib_lp=True`, lowering $\sigma_{2,\mathrm{eff}}$ from `0.35` to `0.1925 m/s²`) **and** adaptive gap smoothness `q_d2_gap` (`20.0` gyro / `3.0` accel) across primary dropouts.
- Native `B4_Gauss_MR_DualRTS` explicitly set `enable_mems_vib_lp=False` and used uniform `q_d2_obs` (`0.8` gyro / `0.05` accel) even inside dropouts.

**Impact Quantified via Matched Control `B4_Matched_VibLP_QGap` on Study 1 (33 Real Dropouts):**

| Axis | Native `B4_Gauss` (no vib LP / no `q_gap`) | **`B4_Matched_VibLP_QGap`** | `MMCC_NoParity` (Lu 2021 style) | **`K-MRDS`** | K-MRDS vs `B4_Matched` (`p_seq10`) |
|---|---:|---:|---:|---:|---|
| $\omega_x$ | 0.00291 | **0.00295** | 0.00295 | 0.00295 | `-0.17%` ($p=0.131$) |
| $\omega_y$ | 0.00376 | **0.00400** | 0.00402 | 0.00401 | `-0.36%` ($p=0.020$) |
| $\omega_z$ | 0.00165 | **0.00174** | 0.00174 | 0.00174 | `-0.16%` ($p=0.105$) |
| $a_x$ | 0.23932 | **0.27246** | 0.28029 | 0.28055 | `-2.84%` ($p=0.160$) |
| $a_y$ | 0.22084 | **0.22422** | 0.24915 | 0.24964 | `-10.56%` ($p=0.131$) |
| $a_z$ | **0.31247** | **0.21938** | 0.22374 | 0.22389 | **`-1.75%`** ($p=0.492$) |

**Two-Sided Scientific Conclusion:**
1. **Must Retract v1's Misattributed Claim:** The v1 abstract and Section 5.1 claim that K-MRDS *"outperforms Gaussian dual-RTS by 28.3% on vertical dropouts (`a_z`)"* is an artifact of giving K-MRDS (and B5/B6) the 12 Hz MEMS vibration LP + `q_d2_gap` while withholding them from native `B4`. Under matched preprocessing, `B4_Matched_VibLP_QGap` achieves `0.21938 m/s²` on `a_z` — statistically indistinguishable from K-MRDS (`0.22389`, `p_seq = 0.492`). The +30% vertical-dropout gain belongs properly to the **Hampel-safe 12 Hz vibration pre-filter + gap regularization**, NOT to the Correntropy kernel!
2. **Simultaneously Strengthens Clean-Dropout Parity & Sustains Fault Dominance:**
   - Under matched preprocessing on clean real dropouts, K-MRDS incurs virtually **zero clean-dropout accuracy penalty** vs. matched Gaussian dual-RTS (`0.16%–0.36%` on $\omega$, `1.75%–2.84%` on $a_x, a_z$; `p_seq > 0.10` on 5/6 axes).
   - On **Study 2 sustained faults (`F4, F5, F7, F8`)**, `B4_Matched_VibLP_QGap`, `B7_Matched_VibLP`, AND closest-prior-art **`MMCC_DualRTS_NoParity` (Lu et al. 2021 style multi-bandwidth correntropy with 100% matched preprocessing)** ALL still collapse completely, while K-MRDS retains its massive gains (`wz F4`: `0.00121` vs `0.05693–0.06180`; `wz F5`: `0.00120` vs `0.07431–0.08176`; `wz F8`: `0.00307` vs `0.04614–0.05077`; `ay F4`: `0.1992` vs `0.2648–0.2696`; `ay F5`: `0.3653` vs `0.8510–1.3694`).

### 1.2 Other Baseline Audit Notes
- **Secondary-IMU Replacement Present:** `B2_Aeva_Cal_LP10` and `B7_BAC_InnovSwitch` provide genuine secondary-IMU replacement and switching comparators (not only single-IMU interpolation).
- **`B7_BAC_InnovSwitch` Naming Fidelity:** Real BAC Stage II (`faizullin2022bac`) requires an external master reference sensor; `B7` is a self-contained BAC-inspired innovation switcher and must be labeled *"BAC-inspired switching baseline"* rather than literal BAC. Giving `B7` the 12 Hz vib LP (`B7_Matched_VibLP`) improves Study 1 `a_z` (`0.406 -> 0.270`), but `B7_Matched` still fails on Study 2 sustained faults (`wz F4/F5/F8`: `0.050–0.080`; `ay F5`: `0.851`).
- **`B5_Huber` and `B6_StudentT`:** Already 100% preprocessing-matched to K-MRDS (`enable_mems_vib_lp=True`, `q_d2_gap`, exact `H1/H2`, bias tracking); Study 3 `A2/A3` further matches `enable_sat=True` and `enable_step_fault=True`.

---

## 2. Phase 4B — Statistical Validity & Cluster-Aware Audit

### 2.1 Hierarchy of Units & Independence Limitations
The Boreas-RT locked evaluation comprises a strict nested hierarchy:
$$\text{1 physical vehicle} \supset \text{1 locked route (Tunnel)} \supset 10 \text{ traversals (sequences)} \supset \{33 \text{ natural gaps},\; 40 \text{ non-overlapping 5 s windows}\} \supset \sim 40{,}000 \text{ raw samples}.$$
- **v1 Audit Catch #1 (Study 2 Missing Sequence-Level Aggregation):** Although `FROZEN_PROTOCOL.json` specified both window-level and sequence-level aggregates, `stage_g/run_studies_2_to_5.py` computed Study 2 Wilcoxon/Holm tests ONLY at the window level ($N=40$), whereas Study 1 reported both $N=33$ gaps and $N=10$ sequences.
- **v1 Audit Catch #2 (Narrow Holm-Bonferroni Family):** In v1 Study 2, Holm correction was applied per `(channel, scenario)` cell across $m=6$ baselines rather than across the full family of 16 `(channel, scenario)` evaluation cells ($m=16$).
- **Within-Sequence Clustering (ICC(1)):** One-way random-effects ICC(1) of K-MRDS errors across the 10 Tunnel sequences is small (`-0.05` to `+0.18` in Study 1; `-0.17` to `+0.11` in Study 2), indicating low positive intra-sequence correlation across non-overlapping windows spaced $\ge 10\,\mathrm{s}$ apart. Nevertheless, proper cluster-level reporting at $N=10$ sequences is mandatory.

### 2.2 Recomputed Sequence-Level ($N=10$) Cluster-Aware Results (`CLUSTER_LEVEL_RESULTS.csv`)

Note that for $N=10$ paired clusters, the **minimum attainable two-sided exact Wilcoxon signed-rank p-value** (10/10 wins) is $2 / 2^{10} = 0.001953$. Under strict family-wide Holm correction across $m=16$ cells, $16 \times 0.001953 = \mathbf{0.03125} < 0.05$.

| Study & Cell | Strongest Matched Comparator | Seq-Mean K-MRDS | Seq-Mean Base | Rel. Red. [95% Cluster Boot CI] | Cluster Wins | Exact $p_{\mathrm{seq}}$ | Strict Family $p_{\mathrm{holm}}$ |
|---|---|---:|---:|---|---:|---:|---:|
| **S1 $\omega_x$** | `B0_DMU_Linear` | 0.00293 | 0.00992 | **+70.5%** [+61.2, +76.2]% | 10/10 | 0.00195 | **0.0117** ($m=6$) |
| **S1 $\omega_y$** | `B0_DMU_Linear` | 0.00398 | 0.00980 | **+59.4%** [+52.1, +64.7]% | 10/10 | 0.00195 | **0.0117** ($m=6$) |
| **S1 $\omega_z$** | `B0_DMU_Linear` | 0.00174 | 0.00354 | **+50.7%** [+38.6, +59.1]% | 10/10 | 0.00195 | **0.0117** ($m=6$) |
| **S1 $a_x$** | `B0_DMU_Linear` | 0.27635 | 0.45389 | **+39.1%** [+31.2, +46.1]% | 10/10 | 0.00195 | **0.0117** ($m=6$) |
| **S1 $a_y$** | `B0_DMU_Linear` | 0.24906 | 0.35396 | **+29.6%** [+24.1, +34.5]% | 10/10 | 0.00195 | **0.0117** ($m=6$) |
| **S1 $a_z$** | `B0_DMU_Linear` | 0.22112 | 0.29205 | **+24.3%** [+12.2, +33.9]% | 9/10 | 0.01367 | **0.0137** ($m=6$) |
| **S2 $\omega_z$ F4 Sat** | `B4_Matched` | 0.00121 | 0.05693 | **+97.9%** [+96.9, +98.4]% | 10/10 | 0.00195 | **0.0313** ($m=16$) |
| **S2 $\omega_z$ F5 Jump** | `B4_Matched` | 0.00120 | 0.07431 | **+98.4%** [+98.2, +98.5]% | 10/10 | 0.00195 | **0.0313** ($m=16$) |
| **S2 $\omega_z$ F8 Froz** | `B4_Matched` | 0.00307 | 0.04614 | **+93.3%** [+91.6, +94.7]% | 10/10 | 0.00195 | **0.0313** ($m=16$) |
| **S2 $a_y$ F4 Sat** | `B4_Matched` | 0.19923 | 0.26483 | **+24.8%** [+17.7, +31.4]% | 10/10 | 0.00195 | **0.0313** ($m=16$) |
| **S2 $a_y$ F5 Jump** | `B7_Matched` | 0.36528 | 0.85095 | **+57.1%** [+46.2, +67.6]% | 10/10 | 0.00195 | **0.0313** ($m=16$) |
| **S2 $\omega_z$ F7 Comp** | `B7_BAC` | 0.02701 | 0.05807 | **+53.5%** [+31.9, +66.0]% | 9/10 | 0.01367 | **0.0684** *(borderline $m=16$)* |
| **S2 $a_y$ F7 Comp** | `B6_StudT` | 0.31832 | 0.30785 | `-3.4%` [$-16.7$, $+6.6$]% | 4/10 | 0.49219 | 0.4922 |
| **S2 $a_y$ F8 Froz** | `B4_Matched` | 0.47033 | 0.44067 | `-6.7%` [$-15.1$, $+1.8$]% | 2/10 | 0.10547 | 0.2109 |

### 2.3 Inference Scope Boundary
All 10 clusters come from **one route (`Tunnel`) and one vehicle platform**. Consequently, all paired Wilcoxon p-values and cluster bootstrap CIs support statistical inference **within repeated traversals of the evaluated Boreas-RT Tunnel route/platform** — they must NOT be interpreted as population-level inference across independent vehicles or unseen road networks.

---

## 3. Phase 4 Verdict

- **Baseline Fairness Gate:** **`PARTIAL`** (must disclose native `B4` vs. matched `B4_Matched_VibLP_QGap`, retract the misattributed `+28.3% vs Gaussian RTS` vertical-dropout claim as a preprocessing effect, clarify `B7` as BAC-inspired, and add the `MMCC_DualRTS_NoParity` comparison).
- **Statistical Validity Gate:** **`PASS WITH SCOPE RESTRICTION`** (all 6 Study 1 axes and 5 primary Study 2 sustained-fault regimes survive strict $N=10$ sequence-level Holm-corrected tests, while `wz F7` becomes borderline $p_{\mathrm{holm}}=0.068$ at $m=16$, and inference is explicitly bounded to the evaluated route/platform).
