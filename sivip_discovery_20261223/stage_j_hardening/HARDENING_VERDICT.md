# Phase 7 — Final Hardening Verdict (`HARDENING_VERDICT.md`)

**Date:** 2026-12-25  
**Workspace:** `/home/antigravity/TruongTQ261531/RAS-Crash/sivip_discovery_20261223/stage_j_hardening/`

---

## 1. Formal Decision Among Options A / B / C / D

### **SELECTED VERDICT: `A. KEEP_V1_AND_FINALIZE`** *(after bounded Phase 5 confirmation completed; Phase 6 `KEEP_V1`; verbatim v1 PDF submission HELD strictly pending mandatory manuscript/bibliography edits in `MANUSCRIPT_CORRECTION_PLAN.md`)*

**Why Option A (`KEEP_V1_AND_FINALIZE`) — and NOT B, C, or D:**
- **Why NOT B (`ADD_BOUNDED_CONFIRMATION`)?** The bounded confirmation gap identified after Phase 4 (single GNSS-denied Tunnel route + prospective matched `B4_Matched_VibLP_QGap` and `MMCC_DualRTS_NoParity` baselines) has **ALREADY been executed and completed** inside Phase 5 (`EXTERNAL_PROTOCOL.json`, SHA-256 locked before downloading `355.65 MB` across 4 untouched GNSS-locked outdoor routes spanning Dec 2024–Jan 2025; `1,669.04 MB / 2,000 MB` cumulative). No second public rigid-body dual-IMU + independent high-rate INS automotive dataset exists (`EXTERNAL_REAL_2IMU_SURVEY.md`).
- **Why NOT C (`V2_JUSTIFIED`)?** K-MRDS v1 is mathematically sound, leak-free, and prospectively confirmed across both GNSS-denied Tunnel (`N=10` seqs, `33` gaps, `40` windows) and 4 untouched GNSS-locked outdoor routes (`47` natural gaps, `16` windows) against all matched baselines including closest prior art `MMCC_DualRTS_NoParity` (Lu et al. 2021). Neither H1 (run-length saturation gate) nor H2 (cross-axis freeze coupling) is required to substantiate v1's bounded contribution, and introducing heuristic v2 gates would weaken v1's clean prospectively locked evidence base.
- **Why NOT D (`SCIENTIFIC_HOLD`)?** There is **zero** data leakage, **zero** fabricated data, **zero** experimental mismatch across 379 audited claims, **zero** overlap subsuming K-MRDS across all resolved prior art (including `IEEE 10875661` = Mounier et al. 2025, `10.1109/JSEN.2025.3536806`), and strong sequence-level ($N=10$, Holm $m=16$) + untouched multi-route confirmation of every bounded core claim. All v1 manuscript/bibliography defects are editorial/bibliographic/framing fixes addressed in `manuscript_v1_1/` without touching the 59 protected v1 files.

---

## 2. Explicit Separation of Readiness Dimensions

| Dimension | Status | Exact Meaning & Remaining Requirement |
|---|---|---|
| **1. Technical & Scientific Evidence Readiness** | **READY (BOUNDED SCOPE)** | Frozen K-MRDS v1 algorithm, unit tests (`8/8`), leak-free Stage F/G Tunnel evaluation (`N=10` clusters, `33` real gaps, `40` windows), Study 3 ablations, Phase 4 matched controls (`B4_Matched`, `MMCC_NoParity`), and Phase 5 prospective outdoor confirmation (`4` untouched routes, `47` gaps, `16` windows) form a defensible SIViP signal-processing contribution strictly within its bounded 1-vehicle-platform real dual-IMU + semi-synthetic cross-platform scope. |
| **2. Venue Eligibility (SIViP)** | **ELIGIBLE (SJR Q2 / JCR Q3)** | Strong scope fit for *Signal, Image and Video Processing* (Springer Nature). Scopus/SCImago **Q2** (`SJR 0.561`, 2025, Signal Processing & EEE); Clarivate WoS/JCR **Q3** (`IF 2.7`, 2025, EEE). Author must directly re-verify live `link.springer.com/journal/11760/submission-guidelines` (10-page 2-col limit, page 10 references only) before uploading. **No acceptance odds or Q2 publication guarantee is claimed.** |
| **3. Verbatim v1 Manuscript vs. Revised v1.1** | **v1 BLOCKED / v1.1 PREPARED** | **DO NOT submit v1 `manuscript/main.pdf` or `references.bib` verbatim** (archived untouched for audit provenance). All Priority 1 & Priority 2 fixes from `MANUSCRIPT_CORRECTION_PLAN.md` have been applied into the separate `manuscript_v1_1/` directory (compiled to 10 pages, page 10 references only, 100% `doi.org`-verified bibliography). |
| **4. Author Final Submission Readiness** | **PENDING AUTHOR METADATA** | `IEEE 10875661` is **RESOLVED** (Mounier et al. 2025, `10.1109/JSEN.2025.3536806`, no subsuming overlap). Before portal upload, the author still must: (i) replace placeholder author names, affiliations, email, funding, and author contributions in `manuscript_v1_1/main.tex`; (ii) directly verify live Springer SIViP guidelines; and (iii) perform final human sign-off before journal submission. |

---

## 3. Protection & Governance Confirmation

- **Protected v1 Files:** All **59/59** protected v1 source, protocol, Stage F/G/H, manuscript, and ZIP artifact files remain **100% byte-identical** (`V1_PROTECTED_SHA256_BEFORE.txt` vs `V1_PROTECTED_SHA256_AFTER.txt` zero diff).
- **Git & Publication Boundary:** No `git push`, no merge, no visibility change, no edits to v1 manuscript, and no external submission performed.
- **Stop State:** Stopping cleanly at final evidence-based verdict and handing verified results to the author.
