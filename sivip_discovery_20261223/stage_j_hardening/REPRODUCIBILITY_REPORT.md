# Phase 0 — Independent Artifact & Reproducibility Audit Report

**Audit Date:** 2026-12-25  
**Scope:** Independent verification of K-MRDS v1 deliverables in `sivip_discovery_20261223/` without modifying any protected v1 file.  
**Structured Receipts:** `stage_j_hardening/ARTIFACT_AUDIT.json`, `stage_j_hardening/CLAIM_VERIFICATION.csv`, `stage_j_hardening/V1_PROTECTED_SHA256_BEFORE.txt`.

---

## 1. Archive & Checksum Verification

| Protected Artifact | Expected (from v1 Receipt / Lock) | Independent Check | Status |
| :--- | :--- | :--- | :--- |
| `artifact/research_artifact.zip` SHA-256 | `31f9102f...2cf5f15` (1,903,959 B, 52 files) | Exact match; `zipfile.testzip()` = OK | **PASS** |
| `manuscript/main.pdf` SHA-256 | `92a5dd6e...0ba595d` (10 pages, A4) | Exact match; Page 10 references-only (`[10]–[22]`) | **PASS** |
| `manuscript/main.tex` SHA-256 | `97ad46c9...70636d51` | Exact match | **PASS** |
| `stage_f/PROTOCOL_SHA256.txt` (6 files) | 6 locked hashes (`kmrds/*.py`, `FROZEN_PROTOCOL.json`, `PROTOCOL_SUMMARY.md`) | `6/6 OK` both in workspace and inside clean-room unzip | **PASS** |
| `stage_h/FINAL_EVIDENCE_GATE.json` | `PASS_FOR_STAGE_I_MANUSCRIPT` | Present and consistent with v1 Stage H audit | **PASS** |
| Privacy & Hygiene inside ZIP | No `raw_cache`, no credentials, no personal paths | Verified across all 52 entries | **PASS** |

---

## 2. Clean-Room Execution & Honest Classification of `reproduce.py`

`artifact/research_artifact.zip` was extracted into a fresh empty temporary directory (`/tmp/kmrds_phase0_cleanroom_*`, deleted after execution) and `python3 reproduce.py` ran cleanly (`returncode = 0`):

1. **Stage F Lock Verification:** `6/6 OK`.
2. **Standalone Unit & Numerical Tests (`kmrds/test_kmrds.py`):** **8/8 PASS** in clean-room (~2.4 s), independently verifying Proposition 1 thresholds (`<1e-12`), analytic 3D lever-arm transport (`1.55e-6 m/s^2`), noiseless asynchronous recovery (`1.67e-5`), high-vibration dual-scale false-positive/recall checks, and dense `numpy.linalg.solve` equivalence (`8.42e-14`).
3. **Manuscript-to-Frozen-CSV Consistency Check:** Passed.
4. **Vector PDF Figure Regeneration (`stage_g/generate_figures.py`):** Regenerated all 4 vector PDFs (`fig1`–`fig4`) cleanly from frozen `stage_g/*.csv` and `stage_g/traces_for_figures.npz`.

### Critical Reproducibility Boundary (MUST BE STATED HONESTLY)

- **Exact Classification:** `reproduce.py` performs **derived-output verification + unit-test replay + figure regeneration from precomputed frozen CSV/NPZ artifacts** (`DERIVED_OUTPUT_VERIFICATION_PLUS_UNIT_TESTS_AND_FIGURE_REGENERATION`).
- **It does NOT perform end-to-end replay from raw sensor streams.** The portable 1.82 MB ZIP intentionally excludes the ~1.32 GB of third-party raw CSV payloads (`dmu_imu.csv`, `aeva_imu.csv`, `gps_post_process.csv`, `KITTI oxts/*.txt`) for size and licensing hygiene.
- **Exact Missing Inputs for End-to-End Raw Replay from the ZIP Alone:**
  - 10 locked Boreas-RT `Tunnel` sequences (`658.06 MB`, `s3://boreas`, CC BY 4.0) + 3 Dev + 3 `Skyway` calibration sequences (`601.20 MB`).
  - 2 Boreas-2021 Glen Shields sequences (`50.25 MB`, `s3://boreas`, CC BY 4.0).
  - 2 KITTI Raw OXTS Karlsruhe drives `0009` & `0051` (`7.33 MB`, CC BY-NC-SA 3.0).
- **Reproducibility Path Provided:** All download (`download_locked_and_external.py`) and full raw-to-CSV evaluation scripts (`run_confirmatory_eval.py`, `run_studies_2_to_5.py`, `run_study5_and_traces.py`) ARE included inside `research_artifact.zip`, and the local VM retains `raw_cache/` outside the ZIP (totaling the downloaded files). However, any statement describing `python3 reproduce.py` MUST clearly distinguish **offline derived-artifact verification** from **online end-to-end raw-sensor re-execution**.

---

## 3. Exhaustive Claim-to-CSV Verification Summary (`CLAIM_VERIFICATION.csv`)

Every single table cell in Tables 1, 2, 3, and 4, plus headline Study 0–5 prose numbers and Proposition 1 concrete numerical examples in `manuscript/main.tex`, was programmatically audited (**379 checks total**):

- **376 / 379 MATCH**: Every cell of Table 1 (Study 1), Table 2 (Study 2), Table 3 (Study 3), Table 4 (Study 5), Study 0 sync/NTP values, Study 1 open-loop drifts, Study 2 runtime (`220.46 ms` mean / `200.91 ms` median), and Study 4 stress sweeps matches the frozen Stage G CSV/JSON artifacts to reported rounding precision.
- **3 / 379 MINOR_DISCREPANCY (Caught in Proposition 1 prose, `manuscript/main.tex` Line 102):**
  - The proof of Proposition 1 correctly defines the closed-loop basin-stability effective ratio as $\tilde{\alpha} = \frac{\gamma}{1-\gamma}\alpha$ (which equals $\alpha/9$ for $\gamma=0.1$, matching `fig1_proposition1.pdf` line 56 `9.0 / alphas`).
  - However, the concrete numerical illustration on `manuscript/main.tex` line 102 plugged in $\gamma\alpha = \alpha/10$ instead of $\frac{\gamma}{1-\gamma}\alpha = \alpha/9$, yielding `139`, `18.9`, and `7.6` $\sigma_1$ instead of the exact values **`124.6` (or `121.1` at $\alpha=0.10$), `17.9` (or `17.7`), and `7.52` (or `7.50`) $\sigma_1$**.
  - Flagged for exact correction in `MANUSCRIPT_CORRECTION_PLAN.md` (analyzed further in Phase 2).
- **0 / 379 MISMATCH** across experimental tables.
