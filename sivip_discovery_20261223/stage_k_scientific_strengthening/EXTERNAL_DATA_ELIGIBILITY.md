# Stage K — Phase 5 External Dataset Eligibility Audit (`EXTERNAL_DATA_ELIGIBILITY.md`)

**Audit Date:** 2026-12-26  
**Cumulative Budget Verified (Phase 0):** Used `1,669.04 MB` (`1,313.39 MB` `raw_cache/` + `355.65 MB` `phase5_cache/`) out of `2,000.00 MB` cap; **remaining authorized budget = `330.96 MB` (`330,962,591` bytes)**.  
**Metadata-Only Verification:** All NavINST and Boreas-RT eligibility facts below were verified strictly via documentation, `HEAD` requests, `setup_transformations_1.txt` (`3.5 KB`), and the `142.8 KB` trailing ROSBAG V2.0 index (`Range: bytes=467081736-467224535`) — **zero raw sensor payloads downloaded prior to Phase 4 protocol freeze**.

---

## 1. Priority A — NavINST Dataset (`arXiv:2502.13863v1`, *IEEE Access* 2025, `10.1109/ACCESS.2025.3565878`)

### 1.1 Official Verification Checklist
- **Repository & License:** Federated Research Data Repository (FRDR), DOI `https://doi.org/10.20383/103.01089`, License: **`CC BY 4.0`** (`https://creativecommons.org/licenses/by/4.0/`). Public anonymous HTTPS endpoint (`https://g-772fa5.cd4fe.0ec8.data.globus.org/1/published/publication_1084/submitted_data/`) supports HTTP `206 Partial Content` (`Accept-Ranges: bytes`).
- **Physical Vehicle & City:** Queen's University NavINST test vehicle in **Kingston, Ontario, Canada** — completely distinct physical vehicle platform, city, mounting rig, and sensor hardware from UTIAS Boreas-RT (Toronto).
- **Verified Rigidly Mounted 6-Axis Physical IMUs (`Urban02/2023-11-03-11-07-11-Day/imus.bag`, 567 uncompressed chunks, `467,224,536` bytes, 23.58 min, 13 topics):**
  1. **`/novatel/imu` (KVH1750 Tactical-Grade FOG IMU):** `200.0 Hz` (`283,007` msgs), `sensor_msgs/Imu`, origin `[0, 0, 0]` m, `R = I`.
  2. **`/xsens/imu` (Xsens MTi-670G Industrial MEMS IMU):** `100.0 Hz` (`141,503` msgs), `sensor_msgs/Imu`, `t = [-0.001, 0.092, 0.029]` m, `R = I` (CAD uncertainty `< 1 cm`).
  3. **`/livox/imu` (Livox HAP LiDAR Built-In MEMS IMU):** `202.3 Hz` (`286,205` msgs), `sensor_msgs/Imu`, `t = [0.000, 0.333, 0.092]` m, `yaw = +90°` (`q = [0, 0, 0.707, 0.707]`; accelerations scaled in $g$, multiply by `9.8` per official `platform.md`).
  4. **`/zedx_right/imu` & `/zedx_left/imu` (ZED X Stereo Camera Low-Cost MEMS IMUs):** `100.0 Hz` (`141,477` & `141,460` msgs), `sensor_msgs/Imu`, `t = [±0.318, 0.305, 0.085]` m, `yaw = +90°`.
- **Non-Circularity & Reference Assessment:**
  - NavINST's `reference.bag` is a 50 Hz NovAtel Inertial Explorer pose solution (`lat/lon/alt`, ENU velocity, roll/pitch/azimuth) that fuses `/novatel/imu` (KVH1750) — therefore `reference.bag` does **NOT** provide independent high-rate angular velocity or specific-force truth AND would be circular if `/novatel/imu` entered the solver.
  - **HOWEVER**, because NavINST provides **FIVE separate physical 6-axis IMUs simultaneously**, it supports TWO strictly non-circular, scientifically distinct real-hardware evaluations on a second physical vehicle:
    1. **Track 5A-1 (True 3-Physical-IMU Non-Circular Dropout Restoration):** Fuse **`/xsens/imu` (100 Hz industrial MEMS)** + **`/zedx_right/imu` (100 Hz camera MEMS)** (or `/livox/imu`, 202.3 Hz LiDAR MEMS), and evaluate against **`/novatel/imu` (200 Hz KVH1750 tactical FOG)** — a **100% physically independent third high-grade 6-axis sensor** that NEVER enters any solver or baseline!
    2. **Track 5A-2 (Heterogeneous 200 Hz Tactical FOG + 100 Hz Industrial MEMS Cross-Platform Fault Isolation):** Fuse **`/novatel/imu` (200 Hz KVH1750 tactical FOG)** + **`/xsens/imu` (100 Hz Xsens MTi-670G MEMS)** — the **exact real-hardware multi-rate tactical+MEMS analog of Boreas-RT** on a completely different vehicle platform — evaluating all F1–F8 fault scenarios against clean uncorrupted KVH1750 with **zero hyperparameter retuning** and **100% matched rail metadata**!
- **Selective Download Plan (Well Within Budget):**
  - Download deterministic contiguous active-driving chunks `100..299` (`t = 249.9 s .. 749.7 s`, `500 s = 8.33 min` of active Kingston urban driving, cleanly skipping the initial 2-min stationary period) of `Urban02/2023-11-03-11-07-11-Day/imus.bag` via HTTP `206 Partial Content`:
    `Range: bytes=82494061-247476283` = **`164,982,223` bytes (`164.98 MB`)**.
  - Plus `CalibrationData/setup_transformations_1.txt` (`1.6 KB`).
- **Priority A Verdict:** **`ELIGIBLE — SELECTED AS PRIMARY DISTINCT-PLATFORM CONFIRMATION`**.

---

## 2. Priority B — Untouched Boreas-RT Same-Platform Confirmation (Complementary, Within Budget)

- **Inventory Check:** 11 Boreas-RT sequences with active Aeva + DMU41 + Applanix remain 100% untouched (`boreas_rt_sensor_inventory.json`).
- **Budget Compatibility:** After `164.98 MB` for NavINST Priority A, remaining budget is `330.96 - 164.98 = 165.98 MB`. Selecting **1 deterministic untouched Boreas-RT sequence** (`boreas-2024-12-10-12-56`, Regional route, `90.6 MB` exact metadata size — smallest untouched multi-sensor sequence outside Skyway Cal) uses `90.6 MB`, bringing total Stage K downloads to **`255.6 MB`** and cumulative project total to **`1,924.6 MB <= 2,000.0 MB`**.
- **Scientific Purpose:** Provides a genuinely untouched same-platform Boreas-RT check of **real natural DMU41 driver dropouts** AND matched-rail `K-MRDS-Cand` vs `K-MRDS v1` vs matched baselines (`B4_Matched_SatMask`, `B6_SatMask`, `MMCC_SatMask`), explicitly labeled **same-platform confirmation** (not multi-vehicle or unseen-route validation).
- **Priority B Verdict:** **`ELIGIBLE — INCLUDED AS BOUNDED COMPLEMENTARY SAME-PLATFORM CHECK`**.
