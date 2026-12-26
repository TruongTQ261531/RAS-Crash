# Phase 7 — Precise Manuscript & Bibliography Correction Plan (`MANUSCRIPT_CORRECTION_PLAN.md`)

> **Important:** Per audit preservation rules, **NO v1 manuscript or BibTeX file has been modified.** This plan lists every exact correction required to elevate `manuscript/main.tex` and `manuscript/references.bib` to defensible SIViP submission standard after author approval, while preserving the 10-page two-column Springer Nature `sn-jnl` limit (Page 10 references only).

---

## Priority 1 — Mandatory Blocking Fixes (Must Complete Before Any Submission)

### P1.1 Fix All 9 Broken/Erroneous Entries in `manuscript/references.bib`
Source: `stage_j_hardening/ref_verification.csv` (verified via Crossref & DataCite).

1. **`huang2020robust` (404 DOI + conflated record)** $\to$ Replace with the actual 2016 Student-$t$ filter/smoother paper (and optionally cite the 2019 TSP Kalman filter separately):
```bibtex
@article{huang2016robust,
  author  = {Huang, Yulong and Zhang, Yonggang and Li, Ning and Chambers, Jonathon A.},
  title   = {Robust {Student's} $t$ based nonlinear filter and smoother},
  journal = {IEEE Transactions on Aerospace and Electronic Systems},
  volume  = {52},
  number  = {5},
  pages   = {2586--2596},
  year    = {2016},
  doi     = {10.1109/TAES.2016.150722}
}
```
2. **`nilsson2016arrays` (404 DOI + wrong venue)** $\to$ Fix venue, pages, and DOI:
```bibtex
@inproceedings{nilsson2016arrays,
  author    = {Nilsson, John-Olof and Skog, Isaac},
  title     = {Inertial sensor arrays---{A} literature review},
  booktitle = {Proceedings of the 2016 European Navigation Conference (ENC)},
  pages     = {1--10},
  year      = {2016},
  doi       = {10.1109/EURONAV.2016.7530551}
}
```
3. **`xuan2024memsarray`** $\to$ Fix 3rd & 4th authors: `Xuan, Jiawei and Zhu, Ting and Peng, Gao and Sun, Fayou and Dong, Dawei`.
4. **`dang2014saturation`** $\to$ Fix 1st author: `Dang, Quoc Khanh and Suh, Young Soo`.
5. **`wang2025herosgan`** $\to$ Fix authors & venue: `Wang, Yifeng and Zhao, Yi`, *Proceedings of the AAAI Conference on Artificial Intelligence*, vol. 39, no. 20, pp. 21348–21356, 2025 (`doi = {10.1609/aaai.v39i20.35435}`).
6. **`qiao2026sivip`** $\to$ Fix all 4 given names & add vol/no/art: `Qiao, Mingxing and Huang, Dongjian and Wang, Wenyuan and Yan, Wenxu`, `volume = {20}, number = {9}, pages = {493}`.
7. **`song2025sivip`** $\to$ Fix all 5 authors, order, article no., and DOI (rename key to `lv2025sivip` or keep key with corrected authors): `Lv, Shaohui and Xu, Wenjing and Shi, Jie and Song, Pucha and Zhao, Haiquan`, `volume = {19}, number = {13}, pages = {1108}, doi = {10.1007/s11760-025-04725-0}`.
8. **`liu2025sivip`** $\to$ Fix all 5 given names & add vol/no/art: `Liu, Shaodian and Ni, Hongyu and Zhong, Yuan and Yan, Wenxu and Wang, Wenyuan`, `volume = {19}, number = {1}, pages = {88}`.
9. **`amjad2024sivip`** $\to$ Fix 1st & 4th given names & year/vol (`Arslan Amjad ... Aamir Anwar`, `volume = {19}, number = {2}, pages = {105}, year = {2025}`) — **or better, replace this peripheral geriatric-frailty citation** with closer automotive multi-IMU / MC-RTS citations below to save bibliography space on Page 10!
10. **Minor fixes (`lisus2026boreasrt`, `ramirez2024sivip`)**: Expand `Preston-Krebs, Elliot` + add `doi = {10.48550/arXiv.2602.16870}`; add `volume = {18}, number = {5}, pages = {4425--4433}` to `ramirez2024sivip`.

### P1.2 Add Missing Closest-Prior-Art Citations & Narrow Novelty Framing (`main.tex` Section 2)
Add Crossref- and `doi.org`-verified BibTeX entries for:
- **Wang, Zhang, Wang (2021)**, *Maximum Correntropy Rauch–Tung–Striebel Smoother for Nonlinear and Non-Gaussian Systems*, *IEEE Trans. Automatic Control* 66(3):1270–1277 (`10.1109/TAC.2020.2997315`).
- **Lu, Feng, Zhang, Li (2021)**, *Maximum mixture correntropy based outlier-robust nonlinear filter and smoother*, *Signal Processing* 188:108215 (`10.1016/j.sigpro.2021.108215`).
- **Mounier, Karaim, Korenberg, Noureldin (2025)**, *Multi-IMU System for Robust Inertial Navigation: Kalman Filters and Differential Evolution-Based Fault Detection and Isolation*, *IEEE Sensors Journal* 25(6):9998–10014 (`10.1109/JSEN.2025.3536806`, official `doi.org` redirect to `https://ieeexplore.ieee.org/document/10875661/` — **RESOLVED**, no subsuming overlap).
- **Shan, Hao, Wang, Liu (2026)**, *A dual-adaptive maximum correntropy Kalman filter for robust GNSS/INS integration*, *Measurement* 278:121559 (`10.1016/j.measurement.2026.121559`).
- Explicitly state in Section 2 that MCC smoothing, MMCC multi-bandwidth smoothing, HQ-IRLS, lever-arm transport, and virtual IMU fusion are **established prior art**, and K-MRDS's contribution is specifically the **heterogeneous $M=2$ precision-breakdown characterization (Prop. 1), $M=2$ temporal symmetry breaking with self-healing dual-scale IRLS, one-sided redescending rail potential, and unified multi-rate automotive restoration**.

### P1.3 Retract/Reframe Misattributed `B4` Vertical-Dropout Claim & `"Cramér–Rao"` Wording (`main.tex` L24, L171, L289)
- **Abstract (L24) & Section 5.1 (L171) & Discussion (L289):**
  - **REMOVE** *"outperforms Gaussian dual-RTS by 28.3% on vertical dropouts"* as an MCC/K-MRDS advantage over matched Gaussian RTS.
  - **REPLACE WITH:** Explain clearly that native Gaussian dual-RTS (`B4`, without 12 Hz vibration pre-filtering or gap smoothness) degrades to `0.3125 m/s²` on vertical $a_z$ (`0.4064` outdoor), whereas adding K-MRDS's Hampel-safe 12 Hz MEMS vibration pre-filter and gap smoothness (`B4_Matched`) lowers Gaussian $a_z$ RMSE to `0.2194 m/s²` (`0.3127` outdoor), matching K-MRDS (`0.2239` Tunnel, $p_{\mathrm{seq}}=0.492$; `0.3228` outdoor, $p=0.879$) — showing K-MRDS preserves clean-dropout accuracy (`0.2%–2.8%` of `B4_Matched` on 5/6 Tunnel axes) while preventing the catastrophic sustained-fault collapse of both `B4_Matched` and `MMCC_NoParity`!
- **Section 5.1 (L171):** **REMOVE** *"retains a Cramér–Rao efficiency edge"*. **REPLACE WITH:** *"achieves lower empirical RMSE on outlier-free horizontal dropouts (`1.3%–6.8%` vs. native B4 on $\omega$, `0.2%–2.8%` vs. matched B4 on $\omega_{x,y,z}, a_x, a_z$)"*.

### P1.4 Fix Proposition 1 Prose Arithmetic & Local-Condition Scope (`main.tex` L89–103)
- **Line 102:** Replace `"139\sigma_1"`, `"18.9\sigma_1"`, `"7.6\sigma_1"` (buggy $\alpha/10$) with exact $\tilde{\alpha}=\frac{\gamma}{1-\gamma}\alpha=\alpha/9$ values in units of **$\sigma_{1,\mathrm{eff}}$**:
  - At exact $\alpha = 0.0972$: **`124.6\sigma_{1,\mathrm{eff}}` (Huber)**, **`17.9\sigma_{1,\mathrm{eff}}` (Student-$t$, unit-normalized $w(0)=1$; or `15.1` under `solver.py`'s $w(0)=(\nu+1)/\nu=1.4$)**, and **`7.52\sigma_{1,\mathrm{eff}}` (MCC)** (or at $\alpha=0.10$: `121.1`, `17.7` [`14.9`], `7.50`).
- **Lines 89–100:** Add 2 crisp sentences stating: (i) Proposition 1 is a **local single-sample weight-dominance / fixed-point-basin condition** (assuming $w(0)=1$, healthy IMU 2 $r_2\approx 0$, fixed $\sigma_{1,\mathrm{eff}}$, and initialization in the healthy basin — NOT a global convergence theorem); (ii) under multi-rate $f_2/f_1 = 0.5$ sampling, the per-unit-time ratio is effectively $\alpha_{\mathrm{eff}} = (f_2/f_1)\alpha$; (iii) monotonic descent post-warm-start is exact for unsaturated observations and active-set IRLS across rail boundaries, assuming rail-clipped measurements $|y_{1,i}|=\tau_1$ at saturated samples.

### P1.5 Correct Boreas-RT Factual Terminology & Reference Provenance (`main.tex` L138, L148–150, L171)
- **L148 heading & prose:** Change `"Real Hardware Dropouts"` $\to$ `"Real Driver-Induced Acquisition Dropouts"` (per Lisus et al. 2026 Sec. 7.1, `arXiv:2602.16870v3`).
- **L150:** Change `"DMU41 NTP clock shifts on two runs"` $\to$ `"inter-sequence DMU41 start/end jerk-alignment timing offsets on two runs"` (per Lisus et al. 2026 Sec. 7.1 — DMU41 did not use NTP).
- **L138:** Explicitly cite **Boreas-RT Table 3** explaining that `Freeway` (0/3 sequences) officially lacked Aeva hardware, reconciling the 23-byte empty file.
- **L144 / Section 4:** Explicitly document that Applanix `gps_post_process.csv` provides **gravity-removed body accelerations** aligned via non-gap window-median offset (`+9.786 m/s²` on $a_z$) solely during evaluation, with an uncompensated 0.15 m vertical Applanix-to-DMU lever-arm reference floor (`0.020–0.023 m/s²` mean RMS), and that Tunnel POSPac is GNSS-denied (IMU + wheel DMI batch smoother, 0.03°–0.06° orientation repeatability).
- **L144:** Relabel `B7` explicitly as **"BAC-inspired sliding-window innovation switching"** (noting that literal BAC Stage II in Faizullin & Ferrer 2022 requires an external master sensor).

---

## Priority 2 — High-Value Scientific Hardening Additions (Recommended Within 10-Page Budget)

1. **Add Sequence-Level ($N=10$) Cluster-Aware Stats + Matched `B4_Matched` / `MMCC_NoParity` Summary to Study 2 (`Section 5.2`):** Report explicitly that 5 primary sustained-fault cells (`wz F4/F5/F8`, `ay F4/F5`) pass strict 16-cell Holm correction at the $N=10$ sequence cluster level ($p_{\mathrm{holm}} = 0.0313$, 10/10 sequences win) against ALL matched baselines including `B4_Matched`, `B7_Matched`, and `MMCC_DualRTS_NoParity` (Lu et al. 2021 style), while `wz F7` is borderline ($p_{\mathrm{seq}}=0.0137, p_{\mathrm{holm}}=0.0684$ at $m=16$, 9/10 seqs). State clearly that $N=10$ Tunnel traversals support route/platform-level inference, not vehicle-population inference.
2. **Add Compact Summary Paragraph / Compact Rows for Phase 5 Untouched Multi-Route Outdoor Confirmation (`4` untouched sequences across `Skyway`, `Industrial`, `Regional` Dec 10, `Suburbs` Jan 8 2025; `47` natural dropouts vs GNSS-locked Applanix + `16` outdoor windows):** Strengthens multi-route/multi-date/GNSS-locked credibility and prospectively validates `K-MRDS` vs `B4_Matched` and `MMCC_NoParity` while honestly noting the single-vehicle-platform bound and bumpy `ay F5` vs `B7_Matched` (`-9.5%`, $p=0.464$).
3. **Clarify Reproducibility Boundary in `Declarations` (`main.tex` L296):** State clearly that the portable supplementary artifact reproduces all unit tests, summary tables, and vector figures from frozen derived CSV/NPZ outputs, while full end-to-end replay from the 1.31–1.67 GB raw Boreas-RT / Boreas-2021 / KITTI sensor files is supported via the included public download scripts (`download_locked_and_external.py`).
4. **Author Metadata & Live Venue Verification (`main.tex` L20–22, L296):** Replace placeholder author names, institution, email, funding, and author contributions; directly verify Springer's live SIViP `submission-guidelines` page before upload.
