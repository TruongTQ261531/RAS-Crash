# SIViP Q2 Autonomous Discovery & Validation — Master Execution Status

**Branch**: `sivip-discovery-20261223`  
**Workspace**: `sivip_discovery_20261223/`  
**Scope Lock**: Strictly within **RAS-Crash × SIViP** (vehicle motion and automotive sensor signal processing: restoration, reconstruction, denoising, or robust estimation).  
**Selected & Validated Direction**: **K-MRDS** (*Kinematic-Coupled Maximum-Correntropy Multi-Rate Dual-IMU Smoother*).  
**Historical Artifacts Preserved Untouched**: `P03-F`, `QAF-SV`, `PAA`, `rescue/s0c_preserved/`, `rescue/s0c_final_unblock_20261223/`, `rescue/s0c_timing_uncertainty_pilot_20261223/` (VIBR archived as `FAIL_FEASIBILITY`).  
**FINAL STOP STATE**: **`SUBMISSION_HOLD`** — Scientifically validated contribution, prospectively SHA-256-locked confirmatory evaluation, 10-page Springer Nature `sn-jnl` manuscript (Page 10 references-only), and clean-room verified research artifact are complete; held strictly for human author metadata/declarations confirmation, GitHub privacy decision, and explicit submission approval.

## Resource Envelope Tracking
- **Hardware**: 4 CPU cores (x86-64), 15 GiB RAM, No GPU.
- **Additional Public Dataset Download Cap**: 2,000.00 MB (2 GB).
  - **Actual Cumulative Downloads**: **1,316.84 MB (65.8% of cap)** — Dev Boreas-RT (`376.57 MB`) + Cal `Skyway` (`224.63 MB`) + Locked Test `Tunnel`/`Freeway` (`658.06 MB`) + External `Boreas-2021` (`50.25 MB`) + External `KITTI Raw OXTS` (`7.33 MB`), all SHA-256 receipted and excluded from Git & portable ZIP.
- **Compute Cap (Cycle 1)**: 6.0 hours. **Actual Compute Used**: ~0.40 hours (<7% of cap).

## Stage Checkpoints

| Stage | Status | Key Outputs | Verification Summary |
|---|---|---|---|
| **Stage 0 — Historical Recovery & Setup** | **DONE** | `DATA_RT_REFERENCE.md`, `boreas_rt_sensor_inventory.json` | 60 Boreas-RT sequences (9 routes) inventoried; 32 have `aeva_imu.csv` (31 non-empty across 5 routes); VIBR negative finding archived. |
| **Stage A — Venue Fit & Literature** | **DONE** | `stage_a/VENUE_FIT_MATRIX.md`, `stage_a/RELATED_WORK_MATRIX.csv`, `stage_a/NOVELTY_GAP_REPORT.md` | SIViP verified (Scopus/SJR **Q2**, CiteScore 3.9; WoS/JCR **Q3**, IF 2.7; 10-page `sn-jnl`, Page 10 references-only); 16 SIViP + 20 domain primary papers audited (`VERIFIED`/`PARTIAL`). |
| **Stage B — Research Portfolio** | **DONE** | `stage_b/CANDIDATE_MATRIX.csv`, `stage_b/RESEARCH_PORTFOLIO.md` | 4 distinct automotive signal-restoration candidates scored (`C3`: 88.25, `C1`: 74.50, `C2`: 68.75, `C4`: rejected for POSPac DMI GT circularity). |
| **Stage C/D — Baseline-First Screening & R&D Loop** | **DONE** | `stage_c_d/`, `EXPERIMENT_LEDGER.jsonl` | `C1` retired (`METHOD_FORMULATION_LIMIT + BASELINE_TOO_STRONG`); `C2` retired standalone (`NOVELTY_INSUFFICIENT`, 15–50 Hz roof-vibration finding absorbed into `C3`); `C3` refined across R1–R2c revealing Proposition 1 precision-heterogeneity breakdown. |
| **Stage E — Candidate Selection** | **DONE** | `stage_e/CANDIDATE_SELECTION_REPORT.md` | Selected **C3 (`K-MRDS`)** with closed-form Maximum Correntropy scaling (`O(sqrt(ln alpha^-1))`), 3D lever arm, exact async `H1/H2`, and $M=2$ parity breaking. |
| **Stage F — Calibration & Prospective Lock** | **DONE** | `kmrds/`, `stage_f/FROZEN_PROTOCOL.json`, `stage_f/PROTOCOL_SHA256.txt` | Untouched `Skyway` calibration caught & fixed 18 ms Aeva lag sign error (`-11.0 ms` frozen); `8/8` unit/dense-solver tests PASS (`8.42e-14`); 6 code/protocol files SHA-256 locked BEFORE any locked test download. |
| **Stage G — Locked Confirmatory Evaluation** | **DONE** | `stage_g/study0..5*`, `stage_g/MATHEMATICAL_FORMULATION.md`, `stage_g/figures/fig1..4.pdf` | `PROTOCOL_SHA256.txt` `6/6 OK`; header-only 23 B `Freeway` excluded transparently; Study 1 (`33` real dropouts, `-49.8%` to `-69.6%` gyro / `-22.5%` to `-38.4%` accel vs B0; `+28.3%` vs B4 on `az`); Study 2 (`40` locked windows, `47×–62×` gyro fault gains, `15×` unseen frozen); Study 3 ablations directly prove Prop. 1; Study 4 stress + `S5` common-mode boundary; Study 5 zero-retuning transfer (`Boreas-2021` + `KITTI`); measured `220.5 ms` mean (`22.7×` real time). |
| **Stage H — Independent Hard Review** | **DONE** | `stage_h/HARD_REVIEW_REPORT.md`, `stage_h/CLAIM_PROVENANCE_MAP.md`, `stage_h/THREATS_TO_VALIDITY.md`, `stage_h/FINAL_EVIDENCE_GATE.json` | Adversarial reviewer audit passed (`verdict: PASS_FOR_STAGE_I_MANUSCRIPT`); all failure modes (`ay F8`, `KITTI F7`, clean-dropout L2 trade-off, `S5`) documented transparently. |
| **Stage I — Manuscript & Clean-Room Artifact** | **DONE (`SUBMISSION_HOLD`)** | `manuscript/main.tex`, `manuscript/main.pdf`, `manuscript/references.bib`, `artifact/research_artifact.zip`, `CLAIM_PROVENANCE_MAP.md`, `REPRODUCTION_RECEIPT.json`, `SUBMISSION_CHECKLIST.md` | Exact 10-page two-column `sn-jnl` PDF (Page 10 references-only, 0 errors, 0 overfull hboxes, all 10 pages visually verified, all tables programmatically verified vs CSVs); 52-file 1.82 MB clean-room ZIP passed `python3 reproduce.py` + clean LaTeX rebuild in fresh empty temp dir. Held solely for author metadata/declarations/privacy review. |
