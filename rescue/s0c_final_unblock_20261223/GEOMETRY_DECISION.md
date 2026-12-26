# Gate T — Geometry & Temporal Alignment Decision (`TIMING_UNCERTAINTY_MODE_CANDIDATE`)

## 1. Mandatory Correction to Prior Scientific Interpretation

- **pyboreas Issue #92** ([`utiasASRL/pyboreas#92`](https://github.com/utiasASRL/pyboreas/issues/92)) documents an externally reported ~30.5–40 ms camera timestamp delay on the *original Boreas* dataset; a dataset author only *suspected* Boreas-RT might exhibit a similar issue. Issue #92 is **not** direct verification on Boreas-RT.
- No fixed `-30.5 ms` or `-40 ms` correction was applied. File `LastModified` dates, DMU41's `200.2 Hz` sampling rate, and gravity-vector agreement are **not** used as proof of camera synchronization or certified extrinsic error bounds.

## 2. Verified Measurement Conventions (Gate T2)

- **Camera timestamps:** Integer UNIX UTC microseconds at exposure midpoint (`t_event + t_exposure / 2`), per `arXiv:2602.16870v3` §5.2.1 & `DATA_RT_REFERENCE.md`. Frames are already radially undistorted for `K = P_camera[:3, :3]`.
- **DMU41 timestamps & units:** Integer UTC nanoseconds (`200.2 Hz` counter-reconstructed and jerk-aligned to Applanix UTC within `0.5 ms`, §7.1); angular rates in `rad/s`.
- **Independent diagnostic reference:** `applanix/gps_post_process.csv` (`GPSTime` in seconds, exact `200 Hz` / `5.000 ms` spacing, half-step interpolation uncertainty `±2.5 ms`). Independent of DMU41 and camera; diagnostic only.
- **Coordinate transforms & signed target:** `T_X_Y` maps `Y -> X`. `R_A_C = R_A_L @ R_C_L.T`. Physical target is the body vertical (down-axis) angular rate component `d_A^T R_A_D w_D` (`-w_{z,A}`), not an unqualified Euler-yaw derivative.
- **Synthetic 3D sign validation:** `run_timing_audit.py` verified `cv2.recoverPose` (`R_cam = R_21.T`) + `R_A_C` projection on a 3D fixture with `L2 error = 5.28e-6 rad` (`PASS`).

## 3. Direct Camera-to-Applanix Offset Audit Results (Gate T3)

Convention: `t_physical = t_camera + delta`, searched over `[-100, +100] ms` at `0.5 ms` resolution (`TIMING_PROTOCOL_LOCK.json`, frozen before estimation; cumulative download `56,134,495 bytes <= 60,000,000 bytes`):

| Window | Route | Role | Intervals | Best `delta` (ms) | Best RMSE (mrad) | RMSE @ 0 ms (mrad) | 1.25× Min Band (ms) | Wrong-Sign Min (mrad) |
|---|---|---|---:|---:|---:|---:|---|---:|
| `W_EST_REG_275` | Regional | Estimation (motion-excited) | 4 | **-24.5** | 0.0463 | 1.2806 | `[-25.0, -24.0]` | 15.659 |
| `W_VER_SUB_60` | Suburbs | Verification (separate route) | 4 | **-11.0** | 0.3933 | 0.4446 | `[-25.0, +4.5]` | 8.341 |
| `W_NEG_REG_0` | Regional | Negative control (near-static) | 2 | -25.0 (degenerate) | 0.0050 | 0.0102 | `[-34.0, -23.5]` | 0.0010 (flat/degenerate) |

- **Diagnostic checks on `W_EST_REG_275`:** Applying `delta = -24.5 ms` reduced RMSE by **27.7×** (`1.2806 -> 0.0463 mrad`); wrong-sign (`15.66 mrad`) and wrong-axis (`5.65 mrad`) are >120× worse; injected shifts of `+25 ms` and `-35 ms` were recovered with **`0.0 ms` error**.
- **Independent cross-route verification (`W_VER_SUB_60`):** Freezing `delta = -24.5 ms` from Regional yielded `RMSE = 0.4836 mrad` on Suburbs vs `0.4446 mrad` at `0 ms` (slight degradation), with optimal Suburbs offset at `-11.0 ms` (`1.25×` band `[-25.0, +4.5] ms`).
- **Cross-route discrepancy:** `13.5 ms` (`|-11.0 - (-24.5)|`). Combining with the `2.5 ms` Applanix half-step grid gives a conservative total timing uncertainty of **`13.73 ms`**.

## 4. Defensible Geometry Decision (Gate T4)

- **Original `≤ 5 ms` gate (`Option A: PASS_CALIBRATED`):** **NOT SUPPORTED** (`13.5 ms` cross-route discrepancy and `13.73 ms` conservative uncertainty exceed `5.0 ms`).
- **Selected Decision:** **`Option B: GEOMETRY=TIMING_UNCERTAINTY_MODE_CANDIDATE`**.
  - Direct Boreas-RT evidence shows a plausible negative camera timestamp offset (`t_physical = t_camera + delta`, consistent in sign with a camera delay, spanning roughly `[-25, +5] ms` across the two tested dev routes), **not** a narrow `≤ 5 ms` constant verified across routes.
  - This is a **protocol amendment**, not a PASS of the original 5 ms gate. Per Gate N2 rules, real-data development pilot execution is **held** until either (1) a reviewed protocol amendment explicitly approves Timing-Uncertainty Mode with conservative offset propagation, or (2) a broader multi-window dev audit (requiring additional download budget beyond 60 MB) certifies a constant offset within `≤ 5 ms`.
