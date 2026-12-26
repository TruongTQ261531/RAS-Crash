# Stage A — Venue Fit Matrix: Signal, Image and Video Processing (SIViP)

**Target Journal**: *Signal, Image and Video Processing* (SIViP), Springer Nature (Springer London)  
**ISSN**: 1863-1703 (print), 1863-1711 (electronic)  
**Official URLs Reviewed (via secondary indexers / Springer PDF due to VM anti-bot stub on `link.springer.com`)**:
- Homepage: `https://link.springer.com/journal/11760`
- Aims & Scope: `https://link.springer.com/journal/11760/aims-and-scope`
- Submission Guidelines: `https://link.springer.com/journal/11760/submission-guidelines`
- Editorial Manager: `https://www.editorialmanager.com/sivp/`

> **Provenance & Access Note**: Direct HTTP retrieval of `link.springer.com/journal/11760/*` from this remote VM returned a 3,036-byte JavaScript/anti-bot stub page, and the built-in browser blocks `link.springer.com`. Per research policy, no anti-bot bypass was attempted. Journal metrics, aims & scope, and formatting guidelines below were cross-verified from official Springer author instruction PDFs (`media.springer.com`), Scilit, ORCID/institutional repositories, JournalMetrics/OpenAlex, and recent 2024–2026 SIViP articles (`10.1007/s11760-*`). Before any external submission, the author must directly reverify the live `submission-guidelines` webpage on Springer Link.

---

## 1. Authoritative Indexing & Quartile Verification (JCR vs. SJR Distinguished)

| Metric / System | Value | Quartile / Standing | Notes & Distinction |
|---|---|---|---|
| **Web of Science / JCR (2025)** | Impact Factor **2.7** (5-year IF **2.5**) | **Q3** (Engineering, Electrical & Electronic — JCR) | Clarivate JCR quartile; must NOT be conflated with SCImago/Scopus SJR quartile. |
| **Scopus / SCImago (SJR 2024/2025)** | CiteScore **3.9**, SJR **0.561**, SNIP **0.882** | **Q2** (SCImago — Electrical & Electronic Engineering / Signal Processing) | Explains why SIViP is often cited as "SJR Q2 / JCR Q3". Both rankings are reported explicitly without inflation. |
| **Publishing Model** | Hybrid (Subscription free to publish; optional OA APC ~$2,990 USD) | Peer-reviewed international journal | Standard Springer Nature declarations required (Data Availability, Funding, Competing Interests, Author Contributions, Ethics, AI-use disclosure if applicable). |

---

## 2. Formatting & Submission Rules (Reverify Live Before Submission)

| Requirement | Verified Rule | Verification Status |
|---|---|---|
| **LaTeX Template** | Official Springer Nature `sn-jnl` (`sn-jnl.cls`, two-column layout) | `VERIFIED` (mandate + Springer Nature template standard) |
| **Page Limit** | **Maximum 10 pages** in final two-column format including figures and references; **page 10 may contain only references** (confirmed on recent 2025 SIViP publications such as `10.1007/s11760-025-04783-4`, 10 pp.; historical 2018 Springer PDF listed 8 pp. before limit expansion) | `PARTIAL` (must reverify live `submission-guidelines` before submission) |
| **Figures & Tables** | Consecutively numbered; lowercase subfigure labels `(a)`, `(b)`; vector graphics preferred (PDF/EPS) | `VERIFIED` (`media.springer.com` Instructions to Authors) |
| **Mandatory Declarations** | Data Availability, Code Availability, Competing Interests, Funding, Author Contributions, Ethical Approval / Consent (N/A for public datasets), AI-assisted editing disclosure where applicable | `VERIFIED` (Springer Nature publishing policies) |

---

## 3. SIViP Aims & Scope Alignment Matrix (Under Mandatory RAS-Crash × SIViP Scope Lock)

SIViP explicitly publishes original research in **1D and multidimensional signal processing**, including: *adaptive processing, non-linear signal processing, statistical signal processing, modeling, filtering, multi-resolution signal analysis & wavelets, restoration, enhancement, interpolation, inverse problems, robust state estimation, and multimodal sensor signal fusion*.

| SIViP Core Scope Pillar | Recent SIViP Precedent (2024–2026) | Fit with RAS-Crash Vehicle-Motion Signal Processing | Strength of Venue Fit |
|---|---|---|---|
| **Robust Filtering & Non-Gaussian / Censored Signal Processing** | Song et al. (2025), *CR-MVC adaptive filtering against non-Gaussian noises and censored observations*, SIViP 19(13); Liu et al. (2025), *Adaptive weighted median filtering for time-varying signals*, SIViP 19:88 (`10.1007/s11760-024-03610-6`) | Directly matches automotive IMU restoration under **saturation/clipping (censoring)**, **impulsive road shocks (heavy-tailed outliers)**, and **packet dropouts** (Candidate C1). | **VERY HIGH** |
| **Multi-Rate Robust State Estimation & Sensor Fault Resilience** | Qiao et al. (2026), *DRL-assisted cubature Kalman filtering for robust multi-rate dynamic state estimation under false data injection*, SIViP 20:493 (`10.1007/s11760-026-05540-x`); Hu & Fu (2025), *Consensus GM-PHD filter for multi-sensor tracking*, SIViP (`10.1007/s11760-025-03898-y`) | Directly matches **heterogeneous multi-rate dual-IMU rigid-body fusion & fault/dropout restoration** (200.2 Hz DMU41 + 100 Hz Aeva MEMS on Boreas-RT; Candidate C3). | **VERY HIGH** |
| **Signal Denoising, Spectral/Wavelet & Variational Inverse Problems** | Ramirez Villamarin et al. (2024), *Regularization by deep learning in signal processing*, SIViP (`10.1007/s11760-024-03083-7`); Xiong & Zhang (2026), *Directional variance in signal denoising based on ADWA*, SIViP 20(10); Tanrıöver et al. (2025), *Full fractional TV for impulsive noise*, SIViP (`10.1007/s11760-025-04047-1`) | Directly matches **real low-cost MEMS automotive IMU denoising & vibration/bias separation** benchmarked against co-mounted tactical IMU & RTK-INS (Candidate C2) and variational declipping/restoration (Candidate C1). | **HIGH** |
| **IMU & Multimodal Sensor Signal Processing** | Amjad et al. (2024/2025), *IMU signal-based ML methods*, SIViP 19:105 (`10.1007/s11760-024-03719-8`); Multimodal signal fusion, SIViP 19 (`10.1007/s11760-025-04734-z`); Guo et al. (2025), *Dynamics-enhanced ViT for bearing fault diagnosis*, SIViP (`10.1007/s11760-025-04847-5`) | Demonstrates SIViP actively publishes 1D inertial/mechanical sensor papers, while highlighting a key opportunity: **pure signal-restoration methodology** (rather than generic downstream classification) is both more rigorous and better aligned with SIViP's core signal-processing mandate. | **HIGH** |

---

## 4. Key Editorial Takeaways for Positioning

1. **Signal processing first, automotive domain grounded**: SIViP reviewers reject papers that merely apply off-the-shelf classifiers to vehicle data. The core contribution must be a **principled signal-processing formulation** (clear observation/corruption model, mathematical derivation, complexity, provable/verifiable properties, and rigorous signal-level + downstream-kinematic evaluation).
2. **Concise, self-contained 10-page presentation**: SIViP favors crisp mathematical clarity, strong classical + modern baselines under matched information budgets, meaningful ablations, and compact vector figures rather than sprawling system reports.
3. **Real automotive data + independent reference**: Evaluating on real multi-route automotive recordings (`Boreas-RT`, CC BY 4.0) with independent RTK-INS / co-mounted tactical references—plus external cross-dataset validation (`Boreas-2020/2021` or `KITTI Raw OXTS`) where applicable—directly addresses common reviewer critiques regarding purely synthetic AWGN benchmarks.
