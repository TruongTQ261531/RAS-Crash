# Gate T2 — Geometry Option B Decision (`TIMING_UNCERTAINTY_MODE`)

## 1. Historical Gate Preservation & Audit Corrections

- **Original `<= 5 ms` timing calibration gate (`Option A: PASS_CALIBRATED`):** **FAILED (PRESERVED).** The previous `s0c_final_unblock_20261223` audit recorded Regional `-24.5 ms`, Suburbs `-11.0 ms`, cross-route difference `13.5 ms`, and earlier heuristic estimate `13.73 ms`.
- **Mandatory scientific corrections applied:**
  1. `13.73 ms` was an ad-hoc two-window estimate, **not** a verified universal timing bound.
  2. The `1.25×` minimum-error objective width is an identifiability/flatness heuristic, **not** a statistical confidence interval.
  3. A `5 ms` (`200 Hz`) reference sampling period does **not** automatically imply a rigorous `±2.5 ms` interpolation error bound (curvature bound `|d²w/dt²| dt²/8` is reported per window in `TIMING_WINDOW_RESULTS.csv`).
  4. The old identifiability heuristic misclassified near-static `W_NEG_REG_0` (`0–1` inliers) as identifiable; fixed in Gate T2 by requiring `min_inliers >= 100`, `wz_range >= 0.03 rad/s`, `wrong_sign_ratio >= 3.0`, and `contrast_ratio >= 0.25`.

## 2. Gate T2 Multi-Window Dev Audit Results (`TIMING_WINDOW_RESULTS.csv`)

Evaluated across 5 non-overlapping 6-frame (`0.50 s`, 25 image pairs) development windows spanning all 3 dev routes (`Regional`, `Suburbs`, `Industrial`), within the authorized budget (`+68,926,233 B`, cumulative `125,060,728 B <= 136,134,495 B`):

| Window | Route | Role | Min Inliers | `wz_range` (rad/s) | Best `delta` (ms) | Best RMSE (mrad) | RMSE @ 0 ms (mrad) | Wrong-Sign Ratio | Identifiable |
|---|---|---|---:|---:|---:|---:|---:|---:|:---:|
| `W_REG_255` | Regional | `timing_calibration` | 1055 | 0.2449 | **-25.0** | 0.042 | 1.225 | 527.2× | **True** |
| `W_REG_265` | Regional | `timing_calibration` | 950 | 0.1361 | **-29.0** | 0.082 | 0.810 | 1076.2× | **True** |
| `W_SUB_40` | Suburbs | `timing_calibration` | 653 | 0.0834 | **-9.5** | 0.358 | 0.400 | 21.1× | **True** |
| `W_SUB_25` | Suburbs | `timing_verification` | 2 (3/5 pairs ≥100) | 0.0995 | -28.0 | 0.247 | 0.609 | 59.6× | **False** (inlier gate) |
| `W_IND_105` | Industrial | `timing_verification_separate_route` | 2 (0/5 pairs ≥100) | 0.0390 | +24.5 | 339.244 | 339.275 | 1.0× | **False** (scene failure) |

## 3. Frozen Empirical Admissible Timing Envelope (`TIMING_ENVELOPE_RECEIPT.json`)

- Calibrated strictly on the 3 identifiable `timing_calibration` windows (`-25.0, -29.0, -9.5 ms`) with predeclared `±5.0 ms` allowance margin for reference/model/discretization error:
  $$\mathcal{D}_{\text{dev}} = [-34.0,\; -4.5]\text{ ms} \qquad (t_{\text{physical}} = t_{\text{camera}} + \delta).$$
- Notably, `W_SUB_25` (although flagged non-identifiable by the strict all-pair inlier gate due to 2 low-inlier pairs) yields `-28.0 ms`, falling squarely inside `[-34.0, -4.5] ms`. `W_IND_105` exhibits genuine visual failure on Industrial snow/low-texture frames and is rejected automatically by the visual inlier gate.
- **Explicit limitation:** $\mathcal{D}_{\text{dev}} = [-34.0, -4.5]\text{ ms}$ is an empirically calibrated conditional timing envelope on development windows — **not** a guaranteed universal bound for every Boreas-RT sequence. Sensitivity to the broader stress range `[-100, +100] ms` is reported alongside the main pilot.
