# Springer Nature SIViP Submission Checklist (`SUBMISSION_CHECKLIST.md`)

**Target Journal:** *Signal, Image and Video Processing* (SIViP), Springer Nature (`https://link.springer.com/journal/11760`)  
**Indexing Note (Verified Stage A):** Scopus / SJR **Q2** (SJR 0.561, CiteScore 3.9); WoS / JCR **Q3** (2025 IF 2.7).  
**Current Stop State:** `SUBMISSION_HOLD` — Scientific evidence, compiled manuscript, and clean-room artifact are complete; external submission and any public repository push remain held pending human author items below.

---

## 1. Automated Technical & Editorial Checks (PASSED)

- [x] **Official Springer Nature LaTeX Template**: Compiled with `sn-jnl.cls` (v3, `iicol` two-column mode) and `sn-mathphys-num.bst`.
- [x] **Strict Page Limit Compliance**: `manuscript/main.pdf` is **exactly 10 pages** (A4), and **Page 10 contains ONLY References (`[10]–[22]`)**, matching SIViP's 10-page final two-column limit (page 10 references-only).
- [x] **Clean Compilation & Visual QA**: Zero LaTeX errors, zero BibTeX errors, zero undefined citations, zero overfull hboxes; all 10 rendered pages visually inspected for margin/table/equation/figure integrity.
- [x] **Vector Figures**: All 4 figures (`fig1`–`fig4`) are vector PDFs generated directly from frozen Stage G outputs with zero hardcoded values.
- [x] **Claim-to-Artifact Provenance**: Every metric, table cell, and statistical test in `manuscript/main.tex` verified programmatically against frozen Stage G CSV/JSON artifacts (`CLAIM_PROVENANCE_MAP.md`, `reproduce.py`).
- [x] **Prospective Protocol Integrity**: All 6 files in `stage_f/PROTOCOL_SHA256.txt` verified `6/6 OK` before and after Stage G and inside clean-room extraction.
- [x] **Honest Limitation & Failure Reporting**: Clean-dropout L2 efficiency trade-off (`a_x, a_y`), low-SNR `a_y F8` frozen sensor (`F1=0.040`), `KITTI F7` rail-clipped spikes, 23-byte `Freeway` exclusion, $M=2$ common-mode boundary (`S5`), and offline 5 s windowing are explicitly reported in Section 6.
- [x] **Clean-Room Reproducibility**: `artifact/research_artifact.zip` (52 files, 1.82 MB, zero raw payloads/credentials/personal paths) extracted into a fresh empty directory and passed `python3 reproduce.py` + full `pdflatex/bibtex` rebuild (`REPRODUCTION_RECEIPT.json`).
- [x] **Data & Code Licensing**: Boreas-RT / Boreas-2021 (`CC BY 4.0`) and KITTI Raw OXTS (`CC BY-NC-SA 3.0`) properly cited; no restricted raw data bundled.
- [x] **AI-Assisted Technologies Statement**: Included in Declarations per current Springer Nature policy.

---

## 2. Pending Human Author Actions (Required Before Lifting `SUBMISSION_HOLD`)

- [ ] **Author Metadata (`manuscript/main.tex` lines 16–22)**: Replace placeholder author names (`First Author`, `Second Author`), institutional affiliation(s), city/country, ORCIDs, and corresponding author email (`corresponding.author@institution.edu`).
- [ ] **Declarations (`manuscript/main.tex` line 294)**:
  - Confirm **Funding** statement (currently placeholder `None`).
  - Fill concrete **Author contributions** (CRediT roles).
  - Verify **Competing interests** and **Ethics approval** statements.
- [ ] **Repository / Code Availability Decision**: Since `TruongTQ261531/RAS-Crash` is on GitHub, decide whether to keep unpublished manuscript/artifact private locally until review/acceptance, upload `artifact/research_artifact.zip` as private supplementary material in Springer Nature's submission portal (SNAPP), or publish to a dedicated public repository/Zenodo DOI upon submission.
- [ ] **Final Recompile After Author Metadata Edit**: After replacing author placeholders, rerun `pdflatex` + `bibtex` + `pdflatex` ×2 and confirm total length remains **≤10 pages** with **Page 10 references-only** (check that title/author block length does not push body text onto Page 10!).
- [ ] **External Submission Approval**: Explicit human author sign-off before submitting via Springer Nature SNAPP.
