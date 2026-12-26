# Remaining Blockers & Held Deliverables (`S0c Final Unblock`)

## 1. Geometry / Timing Blocker (`TIMING_UNCERTAINTY_MODE_CANDIDATE`)

- **Status:** Original `≤ 5 ms` residual timing gate (`Option A: PASS_CALIBRATED`) is **NOT met**.
- **Evidence (`TIMING_VERIFICATION.json`):**
  - Estimation window (`W_EST_REG_275`, Regional): `delta_hat = -24.5 ms` (`1.25×` band `[-25.0, -24.0] ms`).
  - Independent verification window (`W_VER_SUB_60`, Suburbs): `delta_hat = -11.0 ms` (`1.25×` band `[-25.0, +4.5] ms`).
  - Cross-route discrepancy = `13.5 ms`; conservative total uncertainty = `13.73 ms` (`> 5.0 ms`).
- **Minimum concrete action to resolve:**
  - **Path 1 (Protocol Amendment — no extra download):** Review and approve an amended protocol lock adopting **Timing-Uncertainty Mode** (propagating a conservative admissible offset interval, e.g. `delta ∈ [-30, +5] ms`, into visual displacement bounds `ε_j` without intersecting mutually exclusive offset hypotheses), then authorize Gate N2 dev pilot.
  - **Path 2 (Higher-budget multi-window calibration):** Authorize an expanded dev download budget (e.g., `+60–80 MB` for 4–6 additional strongly motion-excited 5-frame windows across `Regional`, `Suburbs`, and `Industrial`) to test whether `W_VER_SUB_60` was excitation-limited (`wz_range = 0.075 rad/s` vs `0.208 rad/s` on Regional) and whether a constant offset within `≤ 5 ms` holds across routes.

## 2. Held Deliverables (Not Fabricated)

- **`DEV_PILOT_PROTOCOL.json` and `DEV_PILOT_RESULTS.csv` (Gate N2):** **HELD** per Section 4 (N2): *"Run only if geometry Option A passes. For Option B, restrict execution to synthetic verification until the amended timing protocol is approved."*
- **Paywalled primary full texts (`NOVELTY_MATRIX_UPDATED.csv`):** Jing et al. (*Measurement*, Nov 2025, `doi:10.1016/j.measurement.2025.119589`), Teng et al. (*DiffusionIMU*, IJCAI 2025), and Voges & Wagner (2018/2020) are marked `PARTIAL` where full PDFs were paywalled or only snippet-verified.
