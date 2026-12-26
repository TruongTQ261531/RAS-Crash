# Phase 1 — Bibliography Verification & Closest-Prior-Art Research-Gap Audit

**Scope:** Independent verification of all 22 bibliography entries in `manuscript/references.bib` and a separate closest-prior-art audit against the K-MRDS v1 claims.

---

## 1. Phase 1A — Critical Bibliography Integrity Audit (22 Entries)

Every entry in `manuscript/references.bib` was independently checked against Crossref (`api.crossref.org`), DataCite (`api.datacite.org`), PubMed Central, MDPI, arXiv, and official publisher metadata.

**Summary Counts (22 total entries):**
- **Exact VERIFIED:** 11 entries (`burnett2023boreas`, `geiger2013kitti`, `liu2007correntropy`, `chen2017mckf`, `he2011mcc`, `nikolova2005hq`, `aravkin2017gks`, `faizullin2022bac`, `zaviska2021declipping`, `brossard2020denoise`, `voges2018iros`).
- **VERIFIED with minor formatting fixes:** 2 entries (`lisus2026boreasrt` — expand `Preston-Krebs, E.` to `Elliot Preston-Krebs` and add DataCite DOI; `ramirez2024sivip` — add `vol. 18, no. 5, pp. 4425–4433`).
- **CRITICAL BIBLIOGRAPHIC ERRORS REQUIRING MANDATORY CORRECTION BEFORE SUBMISSION:** **9 entries (40.9% of bibliography!)**:
  1. **`huang2020robust` (CONFLATED RECORD + BROKEN 404 DOI):** Cites non-existent DOI `10.1109/TAES.2019.2958176` (HTTP 404) and merges two distinct papers: (a) Huang, Zhang, Li, Chambers (2016), *"Robust Student's t based nonlinear filter and smoother"*, *IEEE TAES* 52(5):2586–2596 (`10.1109/TAES.2016.150722`); and (b) Huang, Zhang, Zhao, Chambers (2019), *"A Novel Robust Gaussian–Student's t Mixture Distribution Based Kalman Filter"*, *IEEE TSP* 67(13):3606–3620 (`10.1109/TSP.2019.2916755`).
  2. **`nilsson2016arrays` (WRONG VENUE, VOL, PAGES + BROKEN 404 DOI):** Cites non-existent DOI `10.1109/JSEN.2016.2564104` (HTTP 404) and wrong venue *IEEE Sensors Journal* 16(15):5812–5825. Actual Crossref record: *2016 European Navigation Conference (ENC)*, pp. 1–10, DOI `10.1109/EURONAV.2016.7530551`.
  3. **`song2025sivip` (ALL 5 AUTHORS & ORDER WRONG):** Cites `Song, Peng; Cai, Peng; Chen, Ying; Lin, Dong; Wang, Shiyuan`. Actual Crossref record (`10.1007/s11760-025-04725-0`): **Shaohui Lv, Wenjing Xu, Jie Shi, Pucha Song, Haiquan Zhao**, *SIViP* 19(13):1108 (2025).
  4. **`qiao2026sivip` (ALL 4 GIVEN NAMES WRONG):** Cites `Meng Qiao, Dong Huang, Wei Wang, Wei Yan`. Actual Crossref (`10.1007/s11760-026-05540-x`): **Mingxing Qiao, Dongjian Huang, Wenyuan Wang, Wenxu Yan**, *SIViP* 20(9):493 (2026).
  5. **`liu2025sivip` (ALL 5 GIVEN NAMES WRONG):** Cites `Shuang Liu, Hong Ni, Yi Zhong, Wei Yan, Wei Wang`. Actual Crossref (`10.1007/s11760-024-03610-6`): **Shaodian Liu, Hongyu Ni, Yuan Zhong, Wenxu Yan, Wenyuan Wang**, *SIViP* 19(1):88 (2025).
  6. **`amjad2024sivip` (2 GIVEN NAMES WRONG + YEAR/VOL):** Cites `Anum Amjad ... Adeel Anwar` (2024). Actual Crossref (`10.1007/s11760-024-03719-8`): **Arslan Amjad, Agnieszka Szczęsna, Monika Błaszczyszyn, Aamir Anwar**, *SIViP* 19(2):105 (2025; online Dec 2024).
  7. **`xuan2024memsarray` (2 GIVEN NAMES WRONG):** Cites `Guoliang Peng, Fuchun Sun`. Actual Crossref/MDPI (`10.3390/s24227140`): **Jiawei Xuan, Ting Zhu, Gao Peng, Fayou Sun, Dawei Dong**.
  8. **`dang2014saturation` (1st AUTHOR GIVEN NAME WRONG):** Cites `Quang Khai Dang`. Actual PMC (`PMC4062993`) / MDPI (`10.3390/s140508167`): **Quoc Khanh Dang** and Young Soo Suh.
  9. **`wang2025herosgan` (BOTH GIVEN NAMES WRONG + MISSING AAAI VENUE):** Cites `Yuhang Wang, Yifan Zhao` (arXiv only). Actual DataCite/AAAI: **Yifeng Wang, Yi Zhao**, *AAAI 2025*.

**Audit Gate Impact:** Submitting v1 `references.bib` verbatim would constitute a **blocking bibliographic integrity defect**. All 9 corrections are fully documented in `ref_verification.csv` and `MANUSCRIPT_CORRECTION_PLAN.md`.

---

## 2. Phase 1B — Closest Prior Art & Starting Reference Assessment

### 2.1 Resolution of Prompt Starting References
1. **`https://www.sciencedirect.com/science/article/pii/S016516842100253X`** -> **RESOLVED** via Crossref & Semantic Scholar:  
   **Chunguang Lu, Weike Feng, Yongshun Zhang, Zhihui Li (2021)**, *"Maximum mixture correntropy based outlier-robust nonlinear filter and smoother"*, *Signal Processing*, vol. 188, 108215, DOI: `10.1016/j.sigpro.2021.108215`.  
   *Access status:* `PARTIAL_METADATA_PAYWALL` (full text behind Elsevier paywall; method structure cross-verified via citing open-access MMCC literature, e.g., *Mathematics* 2026 `14(23):4330`).  
   *Overlap assessment:* Directly establishes **maximum-mixture-correntropy (multi-bandwidth Gaussian kernel) outlier-robust smoothing** five years before K-MRDS. K-MRDS's v1 manuscript **omitted this paper** and also omitted **Wang, Zhang, Wang (2021)** (*IEEE TAC* 66(3):1270–1277, *"Maximum Correntropy Rauch–Tung–Striebel Smoother"*) and **Wang et al. (2018)** (*IEEE Access* 6:70794–70807, HQ-MCC smoother). Both MUST be cited so the manuscript never implies that MCC smoothing or dual-scale correntropy is newly invented here.
2. **`https://www.sciencedirect.com/science/article/abs/pii/S0263224126012686`** -> **RESOLVED** via Crossref & Semantic Scholar:  
   **Shuyuan Shan, Feiyu Hao, Qianxin Wang, Zhen Liu (2026)**, *"A dual-adaptive maximum correntropy Kalman filter for robust GNSS/INS integration"*, *Measurement*, vol. 278, 121559, DOI: `10.1016/j.measurement.2026.121559`.  
   *Access status:* `PARTIAL_METADATA_PAYWALL`.  
   *Overlap assessment:* Online causal GNSS/INS filtering with dual-adaptive MCC kernel/covariance tuning for urban GNSS multipath. Confirms active 2026 navigation interest in adaptive MCC estimation, but addresses GNSS/INS localization rather than asynchronous dual-IMU raw waveform restoration, rigid-body lever-arm transport between two IMUs, rail saturation declipping, or $M=2$ sustained-fault parity breaking.
3. **`https://ieeexplore.ieee.org/document/10875661`** -> **RESOLVED** via official DOI registry redirect (`https://doi.org/10.1109/JSEN.2025.3536806` -> HTTP 302 `location: https://ieeexplore.ieee.org/document/10875661/`):  
   **Eslam Mounier, Malek Karaim, Michael Korenberg, Aboelmagd Noureldin (2025)**, *"Multi-IMU System for Robust Inertial Navigation: Kalman Filters and Differential Evolution-Based Fault Detection and Isolation"*, *IEEE Sensors Journal*, vol. 25, no. 6, pp. 9998–10014, March 2025, DOI: `10.1109/JSEN.2025.3536806`.  
   *Access status:* `PARTIAL_ABSTRACT_METADATA` (IEEE Xplore page blocked by Akamai WAF; full metadata & abstract cross-verified via Crossref, ResearchGate `388741950`, and SciProfiles `31881`).  
   *Overlap assessment:* Directly addresses real automotive multi-IMU fault detection and isolation using a bank of auxiliary Kalman filters with Differential Evolution-optimized FDI thresholds on urban road tests. Does **NOT** subsume K-MRDS: Mounier et al. target causal navigation positioning with homogeneous $M\ge 3$ MEMS IMU arrays and offline DE threshold tuning, whereas K-MRDS solves offline 6-axis raw waveform restoration under minimal heterogeneous $M=2$ redundancy ($\alpha\ll 1$), Proposition 1 breakdown scaling, temporal $M=2$ parity breaking, and one-sided rail declipping. MUST be cited and contrasted in Related Work.

### 2.2 Additional Closest Prior Art Identified
- **Maximum Correntropy RTS / Half-Quadratic / Two-Filter Smoothers:** Guoqing Wang, Yonggang Zhang, Xiaodong Wang (*IEEE TAC* 66(3):1270–1277, 2021, `10.1109/TAC.2020.2997315`, MC-RTS); Hongwei Wang et al. (*IEEE Access* 6:70794–70807, 2018, `10.1109/ACCESS.2018.2880618`, HQ-MCC cubature smoother); Yanbo Yang, Zhunga Liu, Yuemei Qin, Quan Pan (*IEEE TSMC: Systems* 54(6):3796–3808, 2024, `10.1109/TSMC.2024.3372384`, Maximum Correntropy Two-Filter Smoother).
- **Persistent / Consecutive Outliers in Correntropy Estimators:** *Sensors* 26(13):4013 (2026) explicitly documents that standard MCC-KF degrades sharply under consecutive dense outliers as filter residuals become contaminated — independently corroborating why K-MRDS cannot rely on bare MCC IRLS alone for sustained step/freeze faults.
- **Multi-IMU Fusion & Heterogeneous/Asymmetric-Precision FDI:** Mounier, Karaim, Korenberg, Noureldin (*IEEE Sensors J.* 25(6):9998–10014, Mar 2025, `10.1109/JSEN.2025.3536806` = IEEE `10875661`); Xiao & Lu (Nov 2021, *"Fault Detection and Isolation for Redundant INS Based on Asymmetric Precision"*); *Aerospace* 10(12):1024 (2023, heterogeneous INS/AHRS GLT FDI); Skog et al. (*IEEE TSP* 2016, inertial sensor arrays & lever-arm kinematics).

---

## 3. Honest Decomposition of Novelty vs. Reuse

To prevent overstated claims in SIViP peer review, K-MRDS must be positioned strictly as follows:

| Layer | Component | Honest Classification |
|---|---|---|
| **Established Reused Techniques** | Welsch/MCC loss (`liu2007correntropy`), Half-Quadratic IRLS (`nikolova2005hq`, `he2011mcc`), MCC/MMCC smoothing (`wang2021mcrtss`, `lu2021mmcc`, `yang2024mctfs`), sparse batch generalized Kalman smoothing (`aravkin2017gks`), piecewise-linear asynchronous observation matrices $\mathbf{H}_m$, 3D rigid-body tangential/centripetal lever-arm transport (`nilsson2016arrays`), random-walk bias state, Hampel median + zero-phase Butterworth pre-filtering. | **NOT NOVEL** individually; reused standard building blocks. |
| **Engineering Integration Contribution** | Unifying asynchronous 200.2/100 Hz dual-IMU smoothing, 3D lever-arm transport, slow relative bias tracking, vibration-aware pre-filtering, and rail saturation into one banded $O(N)$ sparse linear-system framework tested on real automotive Boreas-RT driver dropouts. | **SYSTEMS / INTEGRATION CONTRIBUTION** (useful for SIViP applied signal processing, but insufficient alone without mechanistic insight). |
| **Bounded Analytical Result** | **Proposition 1:** Explicit closed-form local weight-dominance threshold $u_{\mathrm{iso}}(\alpha)$ comparing Huber $O(\alpha^{-1})$, Student-$t$ $O(\alpha^{-1/2})$, and Welsch/MCC $O(\sqrt{\ln \alpha^{-1}})$ under unequal sensor precision $\alpha=(\sigma_1/\sigma_2)^2 \ll 1$. | **MODEST, BOUNDED ANALYTICAL INSIGHT** — elementary algebra once framed, yet genuinely explanatory and NOT explicitly derived for heterogeneous dual-IMU IRLS precision breakdown in the inspected MCC smoother literature. Must be framed strictly as a **local weight-dominance / fixed-point-basin condition**, never as a global convergence theorem. |
| **Bounded Algorithmic Mechanisms** | (a) $M=2$ temporal kinematic parity symmetry breaker (6 Hz edge-transition asymmetry + interior variance collapse) coupled with self-healing dual-scale IRLS warm-start; (b) outlier-tolerant one-sided Welsch/MCC rail saturation potential $\phi_{\mathrm{sat}}$ (releasing penalty beyond $\pm\tau_1$ while remaining redescending against clipped spikes). | **DOMAIN-SPECIFIC ALGORITHMIC CONTRIBUTION** — addresses two concrete gaps in prior art: $M\ge 3$ voting assumptions in multi-IMU FDI (`mounier2025multiimu`, `aerospace2023`) and ZUPT/sparsity requirements in IMU declipping (`dang2014`, `zaviska2021`). |
| **Evidence-Based Limitations** | Fails on common-mode dual faults ($M=2$ unidentifiable), low-SNR frozen accelerometers ($a_y$ F8, F1=0.040), rail-clipped isolated spikes on low-saturation drives (KITTI F7), and forfeits clean-gap L2 efficiency vs. Gaussian RTS on horizontal dropouts. | **EXPLICITLY BOUNDED SCOPE**. |

---

## 4. Verdict on Research Gap (Phase 1)

- **Does prior art subsume K-MRDS?** **NO** — all three prompt starting references (`S016516842100253X` = Lu et al. 2021, `IEEE 10875661` = Mounier et al. 2025, `S0263224126012686` = Shan et al. 2026) and broader MCC/multi-IMU literature have been resolved and assessed; none combines heterogeneous $M=2$ (tactical + roof-MEMS) asynchronous dual-IMU waveform restoration, a closed-form asymmetric-precision weight-breakdown characterization, $M=2$ temporal step/freeze symmetry breaking with self-healing IRLS, and a one-sided redescending rail potential.
- **Does v1 overstate novelty or omit critical prior art?** **YES (PARTIAL)** — v1 omits `Wang et al. (2021, IEEE TAC)` (MC-RTS), `Lu et al. (2021, Signal Processing)` (MMCC nonlinear filter/smoother), `Mounier et al. (2025, IEEE Sensors J.)`, and `Shan et al. (2026, Measurement)`, AND contains **9 severe bibliographic errors** (including 2 broken 404 DOIs and 7 author-name errors) in `references.bib`.
- **Phase 1 Gate Status:** **`PARTIAL` (v1) -> RESOLVED in Manuscript v1.1** (All 3 starting URLs resolved; zero subsuming overlap; all 9 bibliography errors and missing prior-art citations fixed in `manuscript_v1_1/`).
