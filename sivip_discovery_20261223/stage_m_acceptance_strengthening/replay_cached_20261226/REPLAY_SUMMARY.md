# Stage M — Cached Raw-Replay Verification Summary (`replay_cached_20261226`)

**Date:** 2026-12-26  
**Base Commit:** `0c38596`  
**Classification:** `post-hoc diagnostic on accessed Stage K recordings` (not prospective validation; no retuning; zero new downloads; zero edits to Stage K/L or prior Stage M files).

---

## 1. Cache & Replay Integrity Receipts

- **Local raw cache verified (`cache.json`):** `8/8 MATCH` (`status: VERIFIED`, `255,591,214` bytes total, `downloaded_bytes: 0`), matching `stage_m_acceptance_strengthening/validation/CACHE_AUDIT.json` and Stage K receipts byte-for-byte.
- **Historical manifests verified before and after:**
  - `stage_l_final_validation/INPUT_SHA256.txt`: `42/42 OK`
  - `stage_m_acceptance_strengthening/SHA256SUMS.txt`: `11/11 OK`
  - `stage_m_acceptance_strengthening/validation/INTEGRATION_SHA256.txt`: `10/10 OK`
- **Replay receipt (`receipt.json`):**
  - `status`: **`COMPLETE`**
  - `groups`: **`440`** (`32` windows across NavINST 5A-1, NavINST 5A-2, and Boreas-RT 5B-2)
  - `unique_rows`: **`6,160`** (`440 × 14` methods)
  - `issues`: **`[]`** (zero issues)
  - `scores_sha256`: `ee8ee6d333a0002545143243745813838c88743c90034c1d919e90f1ac6d248d`
- **Historical score verification (`5,720 / 5,720` rows vs `stage_k_scientific_strengthening/PROSPECTIVE_EVALUATION.csv`):**
  - `max |delta rmse_all| = 0.000e+00`
  - `max |delta rmse_fault| = 0.000e+00`
  - Empty-mask null agreement: `100%` (`True`)
- **New `Gaussian_Censored_Likelihood` solver diagnostics (`440` solves):**
  - Statuses: `326 CONVERGED_LINEAR`, `114 CONVERGED_NEWTON` (`0` holds/failures)
  - Censored rail samples: `20,632` across `114` active groups
  - `max gradient_inf = 1.515e-07`, `max iterations = 8`

---

## 2. Diagnostic Comparison: `Gaussian_Censored_Likelihood` vs Existing Controls & `KMRDS_Cand_AB` (Mean Full-Window `rmse_all`)

### 2.1 NavINST Track 5A-1 (True 3-IMU Non-Circular: Xsens + Livox vs Independent KVH1750 FOG, `N = 12`)

| Ch | Scenario | `B4_M_SatMask` | `Gauss_Censored` | `B6_SatMask` | `MMCC_SatMask` | `KMRDS_v1` | `KMRDS_Cand_AB` |
|---|---|---:|---:|---:|---:|---:|---:|
| $\omega_z$ | F1 Drop | 0.00323 | 0.00323 | **0.00287** | 0.00306 | 0.00310 | 0.00310 |
| $\omega_z$ | F4 Sat | 0.00389 | 0.00389 | **0.00357** | 0.00373 | 0.00377 | 0.00377 |
| $\omega_z$ | F5 Jump | 0.06230 | 0.06230 | 0.08217 | 0.08248 | **0.00357** | **0.00357** |
| $\omega_z$ | F7 Comp | 0.00617 | 0.01413 | **0.00373** | 0.00386 | 0.02373 | 0.00518 |
| $\omega_z$ | F8 Froz | 0.02120 | 0.02120 | 0.02741 | 0.02741 | **0.00558** | **0.00558** |
| $a_y$ | F1 Drop | 0.32724 | 0.32724 | **0.24039** | 0.24231 | 0.24359 | 0.24359 |
| $a_y$ | F4 Sat | 0.57290 | 0.38325 | 0.52402 | 0.52841 | **0.28908** | 0.29976 |
| $a_y$ | F5 Jump | 1.19411 | 1.19411 | 1.36219 | 1.36639 | **0.89491** | **0.89491** |
| $a_y$ | F7 Comp | 0.59042 | 0.46413 | 0.54889 | 0.55328 | **0.41846** | 0.42075 |
| $a_y$ | F8 Froz | **0.70425** | **0.70425** | 0.73916 | 0.73794 | 0.72467 | 0.72467 |

### 2.2 NavINST Track 5A-2 (200 Hz KVH1750 + 100 Hz Xsens, `N = 12`)

| Ch | Scenario | `B4_M_SatMask` | `Gauss_Censored` | `B6_SatMask` | `MMCC_SatMask` | `KMRDS_v1` | `KMRDS_Cand_AB` |
|---|---|---:|---:|---:|---:|---:|---:|
| $\omega_z$ | F1 Drop | 0.00112 | 0.00112 | **0.00109** | 0.00114 | 0.00113 | 0.00113 |
| $\omega_z$ | F2 Spk | 0.02509 | 0.02509 | **0.00074** | 0.00080 | 0.00080 | 0.00080 |
| $\omega_z$ | F3 A-Spk | 0.00664 | 0.00664 | **0.00073** | 0.00079 | 0.00081 | 0.00081 |
| $\omega_z$ | F4 Sat | 0.00113 | 0.00114 | **0.00111** | 0.00116 | 0.00115 | 0.00115 |
| $\omega_z$ | F5 Jump | 0.07431 | 0.07431 | 0.08118 | 0.08125 | **0.00164** | **0.00164** |
| $\omega_z$ | F6 A-Jmp | 0.00954 | 0.00954 | **0.00074** | 0.00080 | 0.00079 | 0.00079 |
| $\omega_z$ | F7 Comp | 0.01192 | 0.01929 | **0.00126** | 0.00130 | 0.03943 | 0.00129 |
| $\omega_z$ | F8 Froz | 0.02591 | 0.02591 | 0.02817 | 0.02810 | **0.00411** | **0.00411** |
| $a_y$ | F1 Drop | **0.18372** | **0.18372** | 0.19315 | 0.19500 | 0.19595 | 0.19595 |
| $a_y$ | F2 Spk | 0.50490 | 0.50490 | 0.11968 | 0.15505 | **0.11647** | **0.11647** |
| $a_y$ | F3 A-Spk | 0.04353 | 0.04353 | **0.00954** | 0.01375 | 0.01424 | 0.01424 |
| $a_y$ | F4 Sat | 0.22734 | **0.16883** | 0.26521 | 0.27245 | 0.18469 | 0.20524 |
| $a_y$ | F5 Jump | 1.32548 | 1.32548 | 1.36737 | 1.36811 | **0.83969** | **0.83969** |
| $a_y$ | F6 A-Jmp | 0.06039 | 0.06039 | **0.00930** | 0.01304 | 0.01342 | 0.01342 |
| $a_y$ | F7 Comp | 0.28370 | 0.31114 | 0.32314 | 0.32969 | 0.31359 | **0.27675** |
| $a_y$ | F8 Froz | 0.67067 | 0.67067 | 0.68817 | 0.68737 | **0.57411** | **0.57411** |

### 2.3 Boreas-RT Track 5B-2 (Regional `boreas-2024-12-10-12-56`, `N = 8`)

| Ch | Scenario | `B4_M_SatMask` | `Gauss_Censored` | `B6_SatMask` | `MMCC_SatMask` | `KMRDS_v1` | `KMRDS_Cand_AB` |
|---|---|---:|---:|---:|---:|---:|---:|
| $\omega_z$ | F1 Drop | 0.00120 | 0.00120 | 0.00120 | 0.00121 | 0.00120 | 0.00120 |
| $\omega_z$ | F2 Spk | 0.02382 | 0.02382 | **0.00105** | 0.00108 | 0.00107 | 0.00107 |
| $\omega_z$ | F3 A-Spk | 0.00703 | 0.00703 | **0.00105** | 0.00107 | 0.00106 | 0.00106 |
| $\omega_z$ | F4 Sat | **0.00224** | **0.00224** | 0.00239 | 0.00243 | 0.00244 | 0.00244 |
| $\omega_z$ | F5 Jump | 0.07432 | 0.07432 | 0.08185 | 0.08190 | **0.00163** | **0.00163** |
| $\omega_z$ | F6 A-Jmp | 0.00956 | 0.00956 | **0.00104** | 0.00106 | 0.00105 | 0.00105 |
| $\omega_z$ | F7 Comp | 0.01768 | 0.02581 | **0.00240** | 0.00244 | 0.02853 | 0.00244 |
| $\omega_z$ | F8 Froz | 0.06909 | 0.06909 | 0.07604 | 0.07611 | **0.00405** | **0.00405** |
| $a_y$ | F1 Drop | **0.12813** | **0.12813** | 0.13704 | 0.13220 | 0.13255 | 0.13255 |
| $a_y$ | F2 Spk | 0.46577 | 0.46577 | **0.20986** | 0.24362 | 0.25925 | 0.25925 |
| $a_y$ | F3 A-Spk | 0.07839 | 0.07839 | 0.07490 | **0.06220** | 0.06231 | 0.06231 |
| $a_y$ | F4 Sat | 0.26309 | **0.16978** | 0.34470 | 0.34972 | 0.22203 | 0.21406 |
| $a_y$ | F5 Jump | 1.32726 | 1.32726 | 1.36984 | 1.36971 | **0.58175** | **0.58175** |
| $a_y$ | F6 A-Jmp | 0.08774 | 0.08774 | 0.07631 | **0.06400** | 0.06413 | 0.06413 |
| $a_y$ | F7 Comp | **0.31333** | 0.32097 | 0.40774 | 0.41248 | 0.36675 | 0.32948 |
| $a_y$ | F8 Froz | 0.61489 | 0.61489 | 0.63604 | 0.63480 | **0.60071** | **0.60071** |

---

## 3. Honest Diagnostic Takeaways
1. **Pure saturation (`ay F4`) under primary-truth scoring (`5A-2`, `5B-2`):** The exact convex Gaussian Tobit/censored likelihood (`Gaussian_Censored_Likelihood`) outperforms both `B4_Matched_SatMask` and `KMRDS_Cand_AB` (`0.16883` vs `0.20524` on NavINST 5A-2; `0.16978` vs `0.21406` on Boreas-RT 5B-2), showing that pure rail-only censoring without outliers is better modeled by an exact Gaussian censored likelihood than by the 15 ms-gated MCC hinge.
2. **Non-circular 3-IMU (`5A-1 ay F4`) & compound/outlier/sustained faults (`F2, F3, F5, F6, F7, F8`):** On real cross-sensor noise (`5A-1 ay F4`), `KMRDS_Cand_AB` beats `Gaussian_Censored_Likelihood` (`0.29976` vs `0.38325`, `-21.8%`); on compound spikes+saturation (`wz F7`), `Gaussian_Censored_Likelihood` degrades `2.7×–15.0×` vs `KMRDS_Cand_AB` (`0.01413–0.02581` vs `0.00129–0.00518`); and on spikes (`F2/F3`), step jumps (`F5/F6`), and frozen (`F8`), `Gaussian_Censored_Likelihood` collapses identically to `B4_Matched_SatMask` (`17×–46×` worse than `KMRDS_Cand_AB` on `wz F5`).
