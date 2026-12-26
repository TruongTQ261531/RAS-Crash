# Phase 5 — Bounded Survey of Untouched Real Dual-IMU Automotive Datasets

**Date:** 2026-12-25  
**Cumulative Download Budget Audit:**
- Prior `raw_cache/` verified disk usage: **`1,313,389,104` bytes (`1,313.39 MB`)** across 17 Boreas-RT sequences + Boreas-2021 (2 seqs) + KITTI Raw OXTS (2 drives).
- Authorized cumulative budget cap: **`2,000.00 MB`**.
- **Verified remaining budget:** **`686.61 MB`**.

---

## 1. Motivation: Why Survey Additional Real Data?

Phases 0–4 confirmed that K-MRDS v1 is leak-free and statistically strong on the 10 locked Boreas-RT `Tunnel` sequences, **but identified two concrete external-validity / baseline-parity gaps**:
1. **Single-Route Locked Real Test:** Excluding `Freeway` (officially lacking Aeva per Boreas-RT Table 3) left all locked real dual-IMU evaluation on **1 single GNSS-denied Tunnel route on 1 recording date (2024-12-04)**.
2. **Prospective Matched-Preprocessing Controls Missing in v1:** Our Phase 4A audit showed that `B4_Matched_VibLP_QGap`, `B7_Matched_VibLP`, and closest-prior-art `MMCC_DualRTS_NoParity` (Lu et al. 2021 style) were only run *post-hoc* on previously accessed `Tunnel` data.

We therefore surveyed both (A) untouched Boreas-RT dual-IMU sequences across other outdoor driving environments and (B) independent public automotive datasets for a genuinely different vehicle platform with two rigid-body physical 6-axis IMUs and a valid independent high-rate reference.

---

## 2. Survey Part B — Independent Public Vehicle Datasets (Strict Verification)

Every candidate dataset was verified from its official paper, schema, and sensor specifications (never assumed from dataset names):

| Candidate Dataset | Vehicle Platform & Location | Physical IMU Count & Models | Rigidly Co-Mounted? | Independent High-Rate 6-Axis Reference? | License & Access | Eligibility Verdict |
|---|---|---|---|---|---|---|
| **MAN TruckScenes** (NeurIPS 2024, `arXiv:2407.07462`) | Autonomous long-haul truck, Germany | 2 IMUs (chassis IMU + cabin IMU) | **NO** — cabin is suspended relative to chassis (explicitly mounted to measure relative cabin-vs-chassis motion, violating rigid-body lever-arm kinematics Eq. 1) | **NO** — RTK-GNSS pose/ego_pose only; no 3rd high-rate 6-axis INS reference | CC BY-NC-SA 4.0 (large nuScenes tarballs) | **INELIGIBLE** (non-rigid mounting + no 3rd IMU ref) |
| **HeLiPR** (KAIST 2024, `arXiv:2309.14590v3`) | Passenger SUV, South Korea | **1** raw IMU CSV (`xsens_imu.csv`, 100 Hz) + NovAtel SPAN-CPT7 `inspva.csv` (50 Hz) | N/A | `inspva.csv` provides only lat/lon/alt/vel/roll/pitch/azimuth — **NO raw angular velocity or acceleration columns**; Aeva internal IMU is not exported as separate CSV | Public academic | **INELIGIBLE** (only 1 raw 6-axis IMU exported) |
| **UrbanNav** (Hong Kong PolyU, *Navigation* 2023) | Passenger vehicle, Hong Kong | 2 IMUs on 1 sequence (`Harsh-Urban-1`: Xsens MTi-10 400 Hz + Xiaomi 8 phone 239 Hz) | Uncalibrated phone mount (no verified 3D lever-arm extrinsics) | **NO** — NovAtel SPAN-CPT ground truth is **1 Hz** pose only (`/novatel_data/inspvax`), not 100–200 Hz angular rate/accel | MIT (multi-GB ROS bags on Baidu/Drive) | **INELIGIBLE** (1 Hz pose GT only; uncalibrated mount; exceeds budget) |
| **NCLT** (Univ. of Michigan, IJRR 2016) | Segway RMP ground robot, USA | 1 6-axis IMU (MicroStrain 3DM-GX3-45, 100 Hz) + **1 single-axis** KVH DSP-3000 yaw FOG | Yes | **NO** — ground truth is LiDAR-SLAM pose interpolated with odometry (not independent 6-axis raw INS) | ODbL | **INELIGIBLE** (no 2nd 6-axis IMU; no independent raw IMU GT; non-automotive Segway) |
| **KITTI Raw OXTS** (IJRR 2013) | VW Station Wagon, Germany | **1** OXTS RT 3003 (100 Hz) | N/A | Single INS only | CC BY-NC-SA 3.0 | **INELIGIBLE** as real 2-IMU (already used transparently as Study 5 semi-synthetic) |
| **Boreas-2021** (IJRR 2023) | UTIAS car, Toronto | **1** Applanix POS LV (`imu_raw.csv`, 200 Hz) | N/A | Single INS only | CC BY 4.0 | **INELIGIBLE** as real 2-IMU (already used transparently as Study 5 semi-synthetic) |
| **Oxford Radar RobotCar / nuScenes / Waymo / Argoverse** | Various passenger cars | **1** IMU / INS stream exposed publicly | N/A | Single IMU/INS only | Various | **INELIGIBLE** (single physical IMU exposed) |
| **MILUV** (`PMC13552925`) | Indoor quadcopter UAVs | 2 onboard IMUs + Vicon | Yes | Vicon pose (no automotive domain) | Open (173 GB) | **INELIGIBLE** (violates RAS-Crash automotive domain lock) |

### Documented External-Platform Limitation
**No second publicly accessible automotive dataset** was found that simultaneously provides: (1) two rigidly co-mounted physical 6-axis IMUs at asynchronous rates with verified 3D extrinsics/lever-arm calibration, (2) a **third** independent high-rate (100–200 Hz) 6-axis INS ground-truth reference, and (3) lawful download within the remaining 686.61 MB budget. This is recorded honestly as a **structural benchmark limitation** of current public automotive datasets — never disguised with a synthetic substitute.

---

## 3. Survey Part A — Untouched Boreas-RT Real Dual-IMU Sequences

From `boreas_rt_sensor_inventory.json` (verified against Boreas-RT Table 3, `arXiv:2602.16870v3`), 31 of 60 Boreas-RT sequences carry **both** physical 6-axis IMUs (200.2 Hz Silicon Sensing DMU41 + 100 Hz Aeva IAM-20680HP) **plus** the independent 200 Hz Applanix POS LV RTK-INS reference (`gps_post_process.csv`). Sixteen have been accessed in v1 (3 Dev + 3 Cal Skyway + 10 Locked Tunnel), leaving **15 untouched real dual-IMU sequences across 4 outdoor GNSS-available environments**:

| Route | Total Dual-IMU | Accessed in v1 | Untouched Dual-IMU | Smallest Untouched Sequence | Recording Date (Untouched?) | Exact Size (MB) |
|---|---:|---:|---:|---|---|---:|
| **Skyway** (elevated bridge) | 5 | 3 (Cal) | 2 | `boreas-2024-12-04-12-34` | 2024-12-04 (same day, fresh seq) | **70.92** |
| **Industrial** (commercial turns) | 5 | 1 (Dev) | 4 | `boreas-2024-12-05-14-12` | 2024-12-05 (same day as Suburbs Dev, fresh Industrial seq) | **81.00** |
| **Regional** (high-speed highway) | 6 | 1 (Dev) | 5 | `boreas-2024-12-10-12-24` | **2024-12-10 (untouched date, +1 wk)** | **90.36** |
| **Suburbs** (residential winter) | 5 | 1 (Dev) | 4 | `boreas-2025-01-08-12-28` | **2025-01-08 (untouched month/year, +1 mo)** | **113.37** |
| **TOTAL (4 selected, 1 per route)** | **21** | **6** | **15** | **4 untouched sequences** | **4 outdoor GNSS-locked regimes** | **355.65 MB** |

### Budget & Scientific Value Assessment
- **Planned download:** `355.65 MB` $\implies$ new cumulative total = `1,669.04 MB` / `2,000.00 MB` (**`330.96 MB` remaining reserve**).
- **What this bounded confirmation DOES establish:**
  1. **Prospective (non-post-hoc) evaluation** of frozen K-MRDS v1 against **matched preprocessing controls** (`B4_Matched_VibLP_QGap`, `B7_Matched_VibLP`, and closest-prior-art `MMCC_DualRTS_NoParity` [Lu et al. 2021]) on **100% untouched real dual-IMU sequences**!
  2. **Multi-environment & GNSS-locked RTK-INS confirmation** across 4 outdoor routes (`Skyway`, `Industrial`, `Regional`, `Suburbs`) and a 1-month winter temporal shift (`2025-01-08`), addressing the concern that Tunnel locked results relied solely on GNSS-denied INS reference and straight low-excitation tunnel geometry.
  3. **Solver-agnostic natural-anomaly inventory** across untouched outdoor drives (natural DMU41 driver dropouts, natural Aeva gaps, natural timing offsets, and unexplained raw inter-sensor spikes).
- **What this bounded confirmation DOES NOT establish (explicit boundary):**
  - All 4 sequences are recorded by the **same UTIAS Boreas-RT vehicle platform** on routes where 1–3 earlier sequences were accessed during Dev/Cal. Therefore, this constitutes **untouched multi-route, multi-date, GNSS-locked real dual-IMU confirmation on the same vehicle platform**, NOT multi-vehicle real-hardware validation.

---

## 4. Decision
Proceed with a **prospectively locked bounded confirmation** (`EXTERNAL_PROTOCOL.json`, SHA-256 frozen prior to download) on the 4 deterministically selected untouched Boreas-RT outdoor dual-IMU sequences (`355.65 MB`).
