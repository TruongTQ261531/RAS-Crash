# Remaining Blockers & Negative Feasibility Findings (`S0c Timing-Uncertainty Pilot`)

## 1. Gate N2 Feasibility Failure (`GATE_N2 = FAIL_FEASIBILITY`)

Under the locked protocol (`DEV_PILOT_PROTOCOL.json`, frozen before scoring) and frozen empirical timing envelope `D = [-34.0, -4.5] ms`:
- **Primary width-reduction criterion vs B3 (`>= 10.0%` median width reduction):** **FAILED (`0.00%` median reduction; `0.13651` vs `0.13651 rad/s`; mean reduction only `1.57%`, `0.12587` vs `0.12788 rad/s`).**
- **Point-accuracy comparison vs B0 (linear interpolation):** Simple linear interpolation (`B0_linear`) achieved **MAE = `0.00286 rad/s`** (`RMSE = 0.00341 rad/s`), outperforming VIBR (`MAE = 0.00390 rad/s`, `RMSE = 0.00483 rad/s`) on smooth 20–400 ms road-driving dropouts.
- **Root physical cause:** Real 200 Hz DMU41 jitter/dynamics require `l_max = 2.0 rad/s²` to maintain containment (`100%` observed); at `100 ms` camera intervals (`l_max * dt_j = 0.20 rad/s`) combined with a `29.5 ms` timing-uncertainty union (`[-34.0, -4.5] ms`), neighboring camera strips largely decouple for interval projection width.

## 2. Historical & Timing Limitations (Preserved)

- **Original `<= 5 ms` timing gate:** Remains **FAILED** (`W_REG_255 = -25.0 ms`, `W_REG_265 = -29.0 ms`, `W_SUB_40 = -9.5 ms`; cross-route dispersion `19.5 ms`).
- **Verification-window visual degradation:** `W_SUB_25` (3/5 pairs `>= 100` inliers) and `W_IND_105` (0/5 pairs `>= 100` inliers, Industrial snow/low-texture scene) failed the strict all-pair timing identifiability gate, though VIBR cleanly handled missing/invalid visual pairs via its inlier gate and fallback/abstention.
- **Paywalled literature:** 3 entries in `NOVELTY_MATRIX_UPDATED.csv` remain marked `PARTIAL` (inaccessible full texts).
- **Route-level statistical support:** Nine routes (2 calibration routes) do not support a 95% distribution-free route-level conformal guarantee.
