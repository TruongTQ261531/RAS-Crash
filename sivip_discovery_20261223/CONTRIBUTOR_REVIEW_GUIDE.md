# RAS-Crash × SIViP — Comprehensive Contributor Review & Audit Guide

**Target Journal:** *Signal, Image and Video Processing* (SIViP, Springer Nature — Scopus/SJR **Q2** `0.561` [2025]; Clarivate WoS/JCR **Q3** `IF 2.7` [2025]; max 10 pages 2-col `sn-jnl`, Page 10 references only).  
**Branch:** `sivip-discovery-20261223` (original `main` branch preserved untouched).  
**Current Technical & Editorial Status:** **Verdict `A. KEEP_V1_AND_FINALIZE`** — Frozen K-MRDS v1 algorithm + full independent Stage J audit + compiled 10-page **`manuscript_v1_1/main.pdf`** ready for contributor/peer review *(verbatim v1 archived untouched; real author names/affiliations/funding placeholders in `manuscript_v1_1/main.tex` intentionally left for final author sign-off prior to journal upload)*.

---

## 1. End-to-End Research Lineage (What Happened & Where Everything Lives)

| Program Phase | Directory | Summary & Outcome |
|---|---|---|
| **0. Historical RAS-Crash (QAF-SV / PAA)** | Root `main` branch (`docs/`, `src/`) | Preserved unchanged as historical evidence; not claimed as signal-restoration proof. |
| **1. Retired VIBR S0c Program (Negative Finding)** | `rescue/` (`s0c_preserved/`, `s0c_final_unblock_20261223/`, `s0c_timing_uncertainty_pilot_20261223/`) | Legitimate archived negative finding: Boreas-RT camera timing failed `<= 5 ms` gate (`-24.5` vs `-11.0 ms`, `13.5 ms` cross-route dispersion); timing-aware VIBR failed Gate N2 (`0%` interval-width gain vs B3, worse MAE than linear interpolation). |
| **2. SIViP Discovery & K-MRDS v1 (Stages A–I)** | `sivip_discovery_20261223/` (`stage_a/`–`stage_h/`, `kmrds/`, `manuscript/`, `artifact/`) | Literature review, portfolio scoring, baseline-first screening, prospectively SHA-256-locked confirmatory evaluation on 10 untouched Boreas-RT Tunnel sequences (`33` real DMU41 dropouts, `40` fault windows, `9` ablations, stress sweeps, semi-synthetic Boreas-2021 & KITTI transfer), 8/8 unit tests, and v1 manuscript/artifact. **All 59/59 v1 files preserved byte-for-byte untouched.** |
| **3. Independent Scientific Audit & Hardening (Stage J, Phases 0–7)** | `sivip_discovery_20261223/stage_j_hardening/` | Full adversarial review: clean-room artifact audit, 22-entry Crossref/DataCite bibliography check (caught 9 errors in v1), closest-prior-art audit (all 3 starting URLs resolved, including `IEEE 10875661` = Mounier et al. 2025 `10.1109/JSEN.2025.3536806`), independent mathematical re-derivation of Proposition 1 & KKT optimality, data lineage/leakage audit, matched-preprocessing controls (`B4_Matched`, `B7_Matched`, `MMCC_DualRTS_NoParity`), $N=10$ sequence-cluster Holm ($m=16$) statistics, external 2-IMU dataset survey, and prospectively SHA-256-locked confirmation on **4 untouched GNSS-locked outdoor Boreas-RT routes** (`47` natural dropouts, `16` windows). |
| **4. Revised Manuscript v1.1 (Submission Candidate)** | `sivip_discovery_20261223/manuscript_v1_1/` | Applies 100% of Priority 1 & Priority 2 fixes from `stage_j_hardening/MANUSCRIPT_CORRECTION_PLAN.md`: 24/24 `doi.org`-verified BibTeX entries (0 HTTP 404s), corrected Proposition 1 prose (`124.6 / 17.9 / 7.52` $\sigma_{1,\mathrm{eff}}$) and local scope, reframed native vs matched `B4_M` vertical $a_z$ finding, removed `"Cramér–Rao"`, corrected Boreas-RT driver/jerk-sync terminology, $N=10$ sequence-cluster Holm $p$-values, and Phase 5 outdoor confirmation. **Compiled to exact 10 pages A4 (`sn-jnl`), Page 10 = 100% References only, 0 errors/warnings.** |

---

## 2. Key Files for Reviewers & Contributors (Recommended Reading Order)

1. **Manuscript v1.1 PDF & Change Log:**
   - `sivip_discovery_20261223/manuscript_v1_1/main.pdf` (10 pages, submission candidate)
   - `sivip_discovery_20261223/manuscript_v1_1/V1_1_REVISION_LOG.md` (exact diff rationale vs. v1)
   - `sivip_discovery_20261223/manuscript_v1_1/references.bib` (24/24 live `doi.org` verified)
2. **Independent Audit Verdict & Gate Receipts:**
   - `sivip_discovery_20261223/stage_j_hardening/HARDENING_VERDICT.md`
   - `sivip_discovery_20261223/stage_j_hardening/INDEPENDENT_AUDIT.md`
   - `sivip_discovery_20261223/stage_j_hardening/FINAL_EVIDENCE_GATE.json`
   - `sivip_discovery_20261223/stage_j_hardening/CLAIM_PROVENANCE_MAP_UPDATED.md`
3. **Deep-Dive Technical Audits:**
   - Artifact & Clean-Room Replay: `stage_j_hardening/REPRODUCIBILITY_REPORT.md`, `ARTIFACT_AUDIT.json`, `CLAIM_VERIFICATION.csv`
   - Bibliography & Novelty Gap: `stage_j_hardening/RESEARCH_GAP_AUDIT.md`, `ref_verification.csv`, `NOVELTY_MATRIX.csv`
   - Mathematics & Proposition 1: `stage_j_hardening/MATHEMATICAL_AUDIT.md`, `phase2_math_audit.json`
   - Data Lineage & Leakage: `stage_j_hardening/DATA_LINEAGE_AND_LEAKAGE_AUDIT.md`, `REFERENCE_PROVENANCE.csv`, `EVALUATION_GROUPS.csv`
   - Fairness & Sequence-Cluster Stats: `stage_j_hardening/STATISTICAL_AUDIT.md`, `BASELINE_FAIRNESS.csv`, `CLUSTER_LEVEL_RESULTS.csv`
   - External Dataset Survey & Prospective Outdoor Confirmation: `stage_j_hardening/EXTERNAL_REAL_2IMU_SURVEY.md`, `EXTERNAL_PROTOCOL.json`, `EXTERNAL_EVIDENCE_REPORT.md`
4. **Core Frozen Algorithm & Evaluation Code:**
   - `sivip_discovery_20261223/kmrds/solver.py`, `baselines.py`, `data_io.py`, `test_kmrds.py`
   - `sivip_discovery_20261223/stage_f/FROZEN_PROTOCOL.json`, `PROTOCOL_SHA256.txt`
   - `sivip_discovery_20261223/stage_g/` (all locked CSV/JSON outputs + figure generation scripts)

---

## 3. Single-Command Verification Suite (No Raw Data Needed)

Run from `sivip_discovery_20261223/`:

```bash
# 1. Verify all 59 protected v1 files remain 100% byte-identical
sha256sum -c stage_j_hardening/V1_PROTECTED_SHA256_BEFORE.txt
diff -u stage_j_hardening/V1_PROTECTED_SHA256_BEFORE.txt stage_j_hardening/V1_PROTECTED_SHA256_AFTER.txt

# 2. Verify all 8 independent unit & synthetic checks (Prop. 1, lever arm, async recovery, dense equivalence)
PYTHONPATH=. python3 kmrds/test_kmrds.py

# 3. Verify derived-output tables, unit replay, and vector figures via clean-room script
python3 reproduce.py

# 4. Re-run Phase 2 independent mathematical audit (KKT optimality, SE(3) chain, O(N) scaling)
python3 stage_j_hardening/run_phase2_math_audit.py

# 5. Verify Manuscript v1.1 SHA-256 sums
(cd manuscript_v1_1 && sha256sum -c SHA256SUMS.txt)
```

> **Raw Dataset Exclusion Note:** Raw Boreas-RT, Boreas-2021, and KITTI sensor payloads (`1,669.04 MB` total cached during experiments: `raw_cache/`, `stage_j_hardening/phase5_cache/`, `rescue/raw_sample/`) and oversized S3 object inventory dumps (`OBJECT_INVENTORY.csv.gz`) are excluded from Git via `.gitignore` per repository policy. Full end-to-end replay from public S3/KITTI endpoints is supported via `stage_g/download_locked_and_external.py` and `stage_j_hardening/run_phase5_bounded_confirmation.py`.

---

## 4. Honest Scientific Boundaries & Remaining Pre-Submission Checklist

- **Real Dual-IMU Vehicle Platform Scope:** All 80 real natural DMU41 driver dropouts (`33` Tunnel + `47` outdoor across 5 routes and 14 sequences) come from **one physical vehicle platform** (UTIAS Boreas-RT), because our public dataset survey verified no second public automotive dataset provides two rigidly co-mounted 6-axis IMUs plus an independent high-rate 6-axis INS reference. Cross-platform transfer is evaluated via semi-synthetic Boreas-2021 and KITTI Raw OXTS.
- **Documented Failure Boundaries:** Common-mode simultaneous dual-IMU faults (`M=2` unidentifiable), low-SNR frozen lateral accelerometer (`a_y F8`, `F1 = 0.040–0.059`), isolated rail-clipped spikes on low-saturation city drives (`KITTI F7`), and modest bumpy outdoor `a_y F5` edge vs `B7_Matched` (`-9.5%`, `p = 0.464`).
- **Remaining Author Actions Before Springer Upload:**
  1. Replace placeholder author names, affiliations, email, funding, and author contributions in `sivip_discovery_20261223/manuscript_v1_1/main.tex` (L24–26, L302) and recompile.
  2. Directly verify Springer's live `https://link.springer.com/journal/11760/submission-guidelines` page before portal upload.
