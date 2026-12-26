# Stage B — Ranked Research Portfolio (RAS-Crash × SIViP Scope Lock)

All candidates strictly remain inside **vehicle motion and automotive sensor signal processing** (restoration, reconstruction, denoising, and robust estimation), build cleanly on verified Boreas-RT / automotive data provenance, and exclude any rebranding of the retired camera–IMU VIBR approach.

---

## 1. Scoring Rubric & Hard Rejection Criteria

| Criterion | Weight | Basis |
|---|---|---|
| SIViP scope & problem significance | 20% | Direct 1D/multidimensional signal-processing relevance to SIViP Aims & Scope and automotive sensing practice |
| Novelty relative to closest literature | 25% | Genuine methodological advance verified against `stage_a/RELATED_WORK_MATRIX.csv` |
| Dataset & reference validity | 20% | Lawful public licensing, independent non-circular physical ground truth, route/dataset diversity |
| Mechanistic plausibility & identifiability | 15% | Physical observability; avoids trivial linear-interpolation dominance or ill-posed claims |
| Evaluation & baseline feasibility | 15% | Availability of strong matched classical + modern baselines and clean independent splits |
| Computational practicality | 5% | Tractable on available 4-core CPU (15 GiB RAM, no GPU) within 6 h compute / 2 GB download envelope |

**Hard Rejection Criteria Applied**: (1) No credible signal-processing contribution; (2) Direct replication without methodological advance; (3) No usable licensed dataset; (4) No defensible reference target; (5) Known observability/identifiability limitation undermining the central claim; (6) Requires unrealistic corruptions to defeat baselines.

---

## 2. Ranked Candidate Summary

| Rank | ID | Candidate Research Direction | Weighted Score | Status |
|---|---|---|---|---|
| **1** | **C1** | **Joint Mixed-Corruption Automotive IMU Restoration** (Saturation/Clipping + Impulsive Shocks + Burst Dropouts + Broadband Noise via Saturation-Constrained Heavy-Tailed Kinematic Smoother / Proximal ADMM) | **9.05 / 10** | **ELIGIBLE → Stage C Pilot** |
| **2** | **C3** | **Heterogeneous Multi-Rate Dual-IMU Rigid-Body Fusion & 2-IMU Fault/Dropout Restoration** (`DMU41 200.2 Hz` + `Aeva MEMS 100 Hz` with Lever-Arm Coupling, Bias Transfer & Temporal-Kinematic Fault Isolation) | **8.76 / 10** | **ELIGIBLE → Stage C Pilot** |
| **3** | **C2** | **Real Low-Cost Automotive MEMS IMU Denoising & Vibration/Bias Separation** (`Aeva IAM-20680HP 100 Hz` vs. Co-Mounted Tactical `DMU41` & RTK-INS) | **8.04 / 10** | **ELIGIBLE → Stage C Pilot** |
| **4** | **C4** | Single-IMU + Rear-Left Wheel Encoder (`dmi.csv`) Non-Holonomic Restoration | **5.80 / 10** | **REJECTED** (Observability limit + GT circularity risk) |

---

## 3. Detailed Candidate Profiles & Stage C Screening Hypotheses

### Rank 1 — Candidate C1: Joint Mixed-Corruption Automotive IMU Restoration (SC-HTKS)
- **Signal Model**: Clean 6-axis automotive IMU $\mathbf{x} \in \mathbb{R}^{T \times d}$ undergoes simultaneous realistic corruption:
  1. Broadband measurement noise $\mathbf{e}_t \sim \mathcal{N}(0, \sigma^2 I)$,
  2. Heavy-tailed impulsive shocks/glitches $\mathbf{s}_t$ (sparse road/electrical impulses, unflagged!),
  3. Hard dynamic-range saturation $y_t = \mathrm{clip}(x_t + e_t + s_t, -\tau, +\tau)$ (e.g., $\pm 2g$/$\pm 3g$/$\pm 4g$ accelerometer or $\pm 0.35$/$\pm 0.5$ rad/s low-range gyro rail; note: rail touches are detectable at $|y_t| \ge \tau - \epsilon$, while unclipped impulses are NOT flagged!),
  4. Contiguous burst packet dropouts $t \in \Omega_{\text{miss}}$ (matching real Boreas-RT DMU41 driver dropout durations 20–400 ms).
- **Why Baselines Break**: Linear/spline interpolation and standard RTS fail on clipped peaks (flat tops) and blow up on impulses; Huber/Student-t RTS resists impulses and bridges gaps but violates the saturation inequality ($x_t \ge +\tau$ on upper-clipped samples), systematically truncating peak vehicle acceleration/yaw rate and biasing integrated $\Delta v$ / heading; classical audio declippers (Janssen AR, DCT/STFT-ADMM) assume clean unclipped samples and break when impulses and burst dropouts coexist with non-stationary vehicle transients.
- **Proposed Methodological Core**: A unified, fast, convex/proximal **Saturation-Constrained Heavy-Tailed Kinematic Smoother (SC-HTKS)** formulated as an inequality-constrained MAP inverse problem (solved via banded-Cholesky ADMM / IRLS-ADMM in $O(T)$ per iteration):
  $$\min_{\mathbf{x}, \mathbf{s}} \; \frac{1}{2\sigma^2} \|\mathbf{M}_{\text{obs}}(\mathbf{x} + \mathbf{s} - \mathbf{y})\|_2^2 + \lambda_s \|\mathbf{M}_{\text{obs}}\mathbf{s}\|_1 + \frac{\lambda_2}{2}\|D_2 \mathbf{x}\|_2^2 + \frac{\lambda_3}{2}\|D_3 \mathbf{x}\|_2^2 + \lambda_{\text{kin}} \mathcal{R}_{\text{kin}}(\mathbf{x}) \quad \text{s.t.} \quad \mathbf{x}_{\Omega_+} \ge \tau, \; \mathbf{x}_{\Omega_-} \le -\tau$$
  (or non-convex Student-t / Huber iteratively reweighted observation loss + exact half-space projection on clipped samples + adaptive second/third-order derivative / continuous-time Singer-jerk prior + optional multi-axis rigid-body/gravity consistency).
- **Stage C Empirical Test**: Verify on real high-dynamic Boreas-RT dev driving windows (braking, cornering, bumps) whether SC-HTKS beats *every* strong baseline—especially **Student-t/Huber RTS**, **Consistent QP Declipper**, **Janssen AR**, **DCT-ADMM**, and **Hampel + Savitzky-Golay**—simultaneously in full-waveform RMSE, Clipped-Peak Restoration Error (CPRE), Impulsive-Spike Suppression, and open-loop $\Delta v$/angle error!
- **Cross-Dataset Strength**: Evaluable across all **9 Boreas-RT routes (60 sequences)** + **Boreas-2020/2021** + **KITTI Raw OXTS**.

### Rank 2 — Candidate C3: Heterogeneous Multi-Rate Dual-IMU Rigid-Body Fusion & 2-IMU Fault/Dropout Restoration
- **Signal Model**: On Boreas-RT (32 sequences across 6 routes), `DMU41` (200.2 Hz tactical IMU, real driver dropouts) and `Aeva IAM-20680HP` (100 Hz automotive MEMS IMU, nonzero 3D lever arm $\mathbf{r}$ and rotation $\mathbf{R}_{DA}$ calibrated in `calib/`) observe the **same rigid vehicle body**:
  $$\boldsymbol{\omega}_A(t) = \mathbf{R}_{AD}\boldsymbol{\omega}_D(t) + \mathbf{b}_{\omega,A}(t) + \boldsymbol{\eta}_{\omega,A}(t)$$
  $$\mathbf{f}_A(t) = \mathbf{R}_{AD}\!\left(\mathbf{f}_D(t) + \dot{\boldsymbol{\omega}}_D(t)\times\mathbf{r}_{A|D} + \boldsymbol{\omega}_D(t)\times(\boldsymbol{\omega}_D(t)\times\mathbf{r}_{A|D})\right) + \mathbf{b}_{f,A}(t) + \boldsymbol{\eta}_{f,A}(t)$$
- **Why Baselines Break**: Single-IMU interpolation loses fast maneuvers during 100–500 ms dropouts; naive dual-IMU averaging degrades tactical DMU41 accuracy with noisy/biased MEMS data and ignores lever-arm dynamics ($\dot{\boldsymbol{\omega}}\times\mathbf{r}$); standard Gaussian multi-rate fusion fails when *either* IMU has an impulsive glitch, saturation, or step bias jump; classic 2-IMU parity checks cannot isolate *which* IMU is faulty!
- **Proposed Methodological Core**: **Kinematic-Coupled Heavy-Tailed Multi-Rate Dual-IMU Smoother (K-MRDS)** with:
  1. Joint state $[\boldsymbol{\omega}, \dot{\boldsymbol{\omega}}, \ddot{\boldsymbol{\omega}}, \mathbf{f}, \dot{\mathbf{f}}, \Delta\mathbf{b}_\omega, \Delta\mathbf{b}_f]$ on the union timestamp grid (exact $\Delta t_k$ discretization for asynchronous 200.2 Hz + 100 Hz arrival times);
  2. Exact rigid-body lever-arm transport operator (linearized / iterated around $\dot{\boldsymbol{\omega}}, \boldsymbol{\omega}$);
  3. Online slow random-walk relative-bias tracking ($\Delta\mathbf{b}_k$) anchored whenever both sensors agree;
  4. **Two-IMU Fault Isolation via Temporal-Kinematic Innovation**: Iteratively reweighted Student-t / Huber measurement precision per sensor and axis, where temporal jerk continuity and cross-axis gyro-accel consistency break the 2-sensor symmetry and downweight only the corrupted IMU!
- **Stage C Empirical Test**: First inspect real `aeva_imu.csv` vs `dmu_imu.csv` vs `gps_post_process.csv` on Boreas-RT dev routes to verify exact timestamps, extrinsics/lever-arm magnitude, real DMU41 dropouts, and real Aeva noise/bias properties! Then benchmark K-MRDS on (a) **real Boreas-RT DMU41 driver dropouts** (scored against independent 200 Hz Applanix RTK-INS!), (b) extended synthetic dropouts (50–1000 ms), and (c) **single-IMU impulsive/bias/clipping faults** on either DMU41 or Aeva!

### Rank 3 — Candidate C2: Real Low-Cost Automotive MEMS IMU Denoising & Vibration/Bias Separation
- **Signal Model**: Observed 100 Hz `aeva_imu.csv` mapped into the vehicle/DMU frame vs. co-mounted tactical `dmu_imu.csv` (200.2 Hz) and `gps_post_process.csv` (200 Hz).
- **Stage C Empirical Test**: Characterize the actual PSD, Allan-like bias drift, vibration peaks, and residual between `aeva_imu.csv` and `dmu_imu.csv` on dev routes. Test whether adaptive spectral/wavelet/state-space or lightweight 1D-CNN denoising yields meaningful gains over zero-phase Butterworth, Savitzky-Golay, Wavelet shrinkage, and Student-t RTS—or whether simple low-pass + static bias calibration already dominates (in which case C2 will be honestly retired!).

### Rejected Candidate — C4: Single-IMU + Rear-Left Wheel Encoder (`dmi.csv`)
- **Reason for Rejection**: Hard Rejection Criterion #5 (identifiability limit: scalar single-wheel encoder provides neither steering angle nor differential wheel speed, leaving yaw rate $\omega_z$ unobservable without uncorrupted lateral accel and known bank angle $\phi$, and longitudinal $a_x$ confounded with road grade $g\sin\theta$) compounded by POSPac GT circularity (`DATA_RT_REFERENCE.md` line 282). Retained in the archive as an audited negative screening decision.
