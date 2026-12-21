# T1 | Augmentation-matched controls on SynSHRP2

**Branch A.** M6 shows no clear advantage within the prescribed FPR limits against either matched control. This is an exploratory tune diagnostic.

The primary candidate is M6_QREF_jitter. No OOD and No qI are separate sensitivities. The tables use Mode B at nominal 2%. Points are equal-weight five-fold means. Changes and 95% paired scene-cluster intervals use percentage points.

## Degraded IMU with shifted calibration

| Candidate | Reference | Recall (%) | Ref. recall (%) | Δ recall [CI] | FPR (%) | Ref. FPR (%) | Δ FPR [CI] | C1 | C2 | Both |
|---|---|---:|---:|---:|---:|---:|---:|---|---|---|
| M6 | M1 aug | 70.149 | 71.493 | -1.343 [-3.777, +0.619] | 0.848 | 1.002 | -0.154 [-0.310, +0.341] | no | yes | no |
| M6 | B1 aug | 70.149 | 68.657 | +1.493 [-1.036, +3.960] | 0.848 | 0.963 | -0.116 [-0.351, +0.235] | no | yes | no |
| No OOD | M1 aug | 70.896 | 71.493 | -0.597 [-2.567, +1.344] | 0.732 | 1.002 | -0.270 [-0.424, +0.279] | no | yes | no |
| No OOD | B1 aug | 70.896 | 68.657 | +2.239 [+0.270, +4.738] | 0.732 | 0.963 | -0.231 [-0.428, +0.127] | yes | yes | yes |
| No qI | M1 aug | 69.851 | 71.493 | -1.642 [-4.498, +0.581] | 1.002 | 1.002 | +0.000 [-0.157, +0.419] | no | yes | no |
| No qI | B1 aug | 69.851 | 68.657 | +1.194 [-1.338, +3.720] | 1.002 | 0.963 | +0.039 [-0.193, +0.346] | no | yes | no |

C1 requires a positive recall lower limit. C2 requires a realized FPR increase of at most 0.25 points and candidate FPR at most 2.50%. Only the primary pairs determine the branch.

## Clean calibration and visual blur

| Input | Candidate | Reference | Δ recall [CI] | Δ AP [CI] | Δ FPR | C3 |
|---|---|---|---:|---:|---:|---|
| clean | M6 | M1 aug | +0.149 [-1.889, +1.932] | +0.912 [-0.018, +1.167] | +0.193 | no |
| clean | M6 | M1 | -0.149 [-2.106, +2.064] | +0.605 [-0.133, +0.875] | -0.347 | no |
| clean | No OOD | M1 aug | +0.149 [-1.888, +2.017] | +0.951 [+0.015, +1.233] | +0.308 | no |
| clean | No OOD | M1 | -0.149 [-2.403, +2.020] | +0.644 [-0.100, +0.939] | -0.231 | no |
| clean | No qI | M1 aug | +0.149 [-2.016, +1.865] | +0.967 [+0.022, +1.216] | +0.347 | no |
| clean | No qI | M1 | -0.149 [-2.252, +1.712] | +0.660 [-0.105, +0.949] | -0.193 | no |
| blur | M6 | M1 aug | -0.896 [-2.545, +0.832] | +0.704 [-0.011, +0.961] | +0.270 | no |
| blur | M6 | M1 | -1.194 [-3.377, +0.949] | +0.397 [-0.159, +0.691] | -0.270 | no |
| blur | No OOD | M1 aug | -0.746 [-2.756, +0.934] | +0.675 [-0.046, +0.948] | +0.308 | no |
| blur | No OOD | M1 | -1.045 [-3.342, +1.080] | +0.367 [-0.201, +0.704] | -0.231 | no |
| blur | No qI | M1 aug | +0.299 [-1.111, +2.224] | +0.734 [-0.031, +1.002] | +0.539 | no |
| blur | No qI | M1 | +0.000 [-1.665, +2.049] | +0.427 [-0.189, +0.740] | -0.000 | no |

C3 requires recall and AP lower limits ≥ −0.50 points and Δ FPR ≤ +0.25 points.

## Video pairing

Matched minus shuffled recall, averaging seeds 42, 43 and 44 within each draw. Clean uses clean calibration and IMU noise uses shifted calibration. C4 asks whether the within-class recall lower limit under IMU noise is positive.

| Input | Model | Global Δ recall [CI] | Within-class Δ recall [CI] | C4 |
|---|---|---:|---:|---|
| clean | B1 aug | +4.577 [+3.019, +6.456] | +1.841 [+0.373, +3.322] | N/A |
| clean | M6 | +4.129 [+2.463, +5.648] | +1.343 [-0.624, +2.644] | N/A |
| clean | No OOD | +3.980 [+2.376, +5.421] | +1.194 [-0.676, +2.349] | N/A |
| clean | No qI | +3.831 [+2.413, +5.485] | +1.443 [-0.473, +2.681] | N/A |
| imu_degraded | B1 aug | +2.836 [+1.132, +4.963] | -0.299 [-2.134, +1.604] | no |
| imu_degraded | M6 | +2.786 [+0.899, +5.220] | +0.299 [-1.492, +2.448] | no |
| imu_degraded | No OOD | +4.378 [+2.929, +6.866] | +1.244 [-0.179, +3.312] | no |
| imu_degraded | No qI | +2.985 [+0.995, +5.767] | +0.000 [-2.021, +2.053] | no |

## Scope and limits

The M1 and B1 controls use the exact 3N training order of M6. Blur and occlusion leave the IMU clean. A separate 2N control balances clean and degraded IMU. M6 minus M1 50/50 gives Δ recall -2.090 [-4.350, -0.093] and Δ FPR -0.154 [-0.313, +0.205] on degraded IMU with shifted calibration.

M6 variants reused tune for four-candidate model selection, temperature and router fitting. The controls used defaults without grid search. Augmented M1 temperature used clean tune as specified for T1. The original locked M1 retained its mixed-tune temperature. The magnitude of selection bias is unknown. The 1,000 paired cluster draws condition on the fitted pipelines and fixed calibration thresholds. These results support neither causal attribution nor independent confirmation. Stronger conclusions require an unused cluster-held evaluation set and controls retrained under a common protocol.

All models were rescored on common tune rows. No held-out indices or cached predictions were used. The CSVs include both protocols separately. Use scenario_protocol=True for the designated pairing. Rates in CSVs are fractions. M1 remains default and submission is on hold.

Data from Shi et al., [SynSHRP2 v3](https://doi.org/10.15787/VTT1/FOZRSM), VTTI, CC BY 4.0.

Of 420 original thresholds, 403 reproduced exactly. Maximum absolute discrepancy was 1.11e-16. All original calibration FP counts matched using recalculated thresholds. Strict exceedance was unchanged. The audit records boundary effects from applying archived floats directly.

Bootstrap scope matters here. Single-class draws make at least one rate undefined. The same seeded stream continued until each fold had 1,000 two-class draws shared across all models. Rejections per fold were 0, 0, 9, 2, 1. Only five or six clusters contain Near-Crash in folds 1–4. FPR uncertainty is sensitive to this concentration.
