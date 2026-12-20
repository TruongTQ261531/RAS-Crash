# QAF-SV v3.1 · Locked test evaluation

This internal exploratory analysis uses the same 6,528 SynSHRP2 events as earlier designs. The tune diagnostic motivated jitter selection. Independent validation remains outstanding. **M1 remains the default. PDF v1 remains on HOLD.** The original v3 confounding block stands.

## Decisions

| Gate | Prespecified comparison or check | Verdict |
|---|---|---|
| A | Jitter replay 5/5, 27 tests, 600 real calibration checks, zero FP budget or IMU decision violations, 240 outage checks | PASS |
| B primary | Marginal value of jitter vs M6_no_qI | FAIL |
| B co-primary 1 | Degraded IMU vs both M1 and M4 | PASS |
| B co-primary 2 | Camera dropout equality and occlusion vs B1 | PASS |
| B non-inferiority | Both clean and blur vs M1 | FAIL |

Gate A had maximum clean class gap 0.014147 and minimum separation 0.852424. All 60 matched routing comparisons were identical for M6 and M6_no_qI.

All decision tables use Mode B at nominal 2%. Realized FPR is shown. Points show recall / FPR / average precision (AP) in percent. Differences are percentage points with paired 95% intervals. Decisions use unrounded values. M6 means M6_QREF_jitter.

## Degraded IMU · cal_shifted

Each superiority claim requires a positive recall lower bound, FPR increase at most 0.25 points and M6 FPR at most 2.50%. B1 provides context. The two additional ablations have no pass criterion.

| Scenario | Comparator | M6 (%) | Comparator (%) | Δ recall | Δ FPR | Δ AP | Verdict |
|---|---|---|---|---|---|---|---|
| imu_degraded | M6_no_qI | 71.119 / 1.581 / 91.200 | 71.269 / 1.735 / 91.225 | -0.149 [-1.132, +0.910] | -0.154 [-0.345, +0.019] | -0.025 [-0.384, +0.331] | FAIL |
| imu_degraded | M1_IMU_HistGB | 71.119 / 1.581 / 91.200 | 53.955 / 1.657 / 78.862 | +17.164 [+14.693, +19.614] | -0.077 [-0.515, +0.326] | +12.338 [+10.997, +13.692] | PASS |
| imu_degraded | M4_NaiveAvg | 71.119 / 1.581 / 91.200 | 52.761 / 1.716 / 79.898 | +18.358 [+15.882, +20.659] | -0.135 [-0.598, +0.267] | +11.301 [+9.925, +12.748] | PASS |
| imu_degraded | B1_EarlyConcat | 71.119 / 1.581 / 91.200 | 59.179 / 1.658 / 82.553 | +11.940 [+9.826, +14.354] | -0.077 [-0.442, +0.291] | +8.647 [+7.446, +9.815] | Context |
| imu_degraded | M6_no_ood_fallback | 71.119 / 1.581 / 91.200 | 73.134 / 1.465 / 91.557 | -2.015 [-3.078, -1.016] | +0.116 [-0.021, +0.271] | -0.357 [-0.617, -0.098] | Ablation |
| imu_degraded | M6_no_aug | 71.119 / 1.581 / 91.200 | 55.448 / 1.696 / 80.543 | +15.672 [+13.619, +18.022] | -0.116 [-0.458, +0.308] | +10.656 [+9.135, +11.909] | Ablation |

## Camera loss and visual corruption · cal_clean

| Dropout model | Decisions different from M1 | Events | Verdict |
|---|---:|---:|---|
| M6_QREF_jitter | 0 | 6528 | PASS |
| M6_no_qI | 0 | 6528 | PASS |

Dropout requires exact event-level agreement for both models. Occlusion requires strictly lower FPR, recall loss at most 2 points and AP at least equal to B1. For clean and blur the recall and AP lower bounds must each reach −0.5 points and the FPR increase must be at most 0.25 points.

| Scenario | Comparator | M6 (%) | Comparator (%) | Δ recall | Δ FPR | Δ AP | Verdict |
|---|---|---|---|---|---|---|---|
| occlusion | B1_EarlyConcat | 77.090 / 1.966 / 92.107 | 78.657 / 2.410 / 91.132 | -1.567 [-3.064, -0.155] | -0.444 [-0.768, -0.094] | +0.975 [+0.399, +1.471] | PASS |
| clean | M1_IMU_HistGB | 76.418 / 1.773 / 92.693 | 77.985 / 1.831 / 92.648 | -1.567 [-2.880, -0.316] | -0.058 [-0.362, +0.228] | +0.044 [-0.382, +0.476] | FAIL |
| blur | M1_IMU_HistGB | 76.567 / 1.889 / 92.670 | 77.985 / 1.831 / 92.648 | -1.418 [-2.624, -0.062] | +0.058 [-0.214, +0.343] | +0.021 [-0.388, +0.415] | FAIL |

## Video shuffle · descriptive only

Matched minus shuffled, averaging seeds 42, 43 and 44 within each bootstrap replicate. Clean uses cal_clean and degraded IMU uses cal_shifted. Global shuffling breaks label alignment too. Within-class shuffling preserves labels. Neither control determines a gate.

| Scenario | Shuffle | Model | Matched (%) | Shuffled (%) | Δ recall | Δ FPR | Δ AP |
|---|---|---|---|---|---|---|---|
| clean | global | B1_EarlyConcat | 76.045 / 1.542 / 92.826 | 72.189 / 1.580 / 91.136 | +3.856 [+2.647, +5.137] | -0.039 [-0.230, +0.182] | +1.690 [+1.206, +2.129] |
| clean | within_class | B1_EarlyConcat | 76.045 / 1.542 / 92.826 | 75.597 / 1.465 / 92.847 | +0.448 [-0.691, +1.619] | +0.077 [-0.114, +0.309] | -0.021 [-0.384, +0.323] |
| clean | global | M6_QREF_jitter | 76.418 / 1.773 / 92.693 | 72.164 / 1.594 / 91.476 | +4.254 [+3.117, +5.393] | +0.180 [-0.011, +0.410] | +1.216 [+0.836, +1.589] |
| clean | within_class | M6_QREF_jitter | 76.418 / 1.773 / 92.693 | 75.473 / 1.465 / 92.860 | +0.945 [-0.068, +1.983] | +0.308 [+0.094, +0.560] | -0.167 [-0.513, +0.195] |
| clean | global | M6_no_qI | 76.269 / 1.947 / 92.643 | 72.637 / 1.729 / 91.320 | +3.632 [+2.534, +4.819] | +0.218 [-0.012, +0.430] | +1.323 [+0.921, +1.715] |
| clean | within_class | M6_no_qI | 76.269 / 1.947 / 92.643 | 75.522 / 1.664 / 92.700 | +0.746 [-0.430, +1.948] | +0.283 [+0.067, +0.499] | -0.057 [-0.430, +0.300] |
| imu_degraded | global | B1_EarlyConcat | 59.179 / 1.658 / 82.553 | 53.980 / 1.760 / 79.735 | +5.199 [+3.757, +6.728] | -0.103 [-0.335, +0.140] | +2.818 [+2.182, +3.414] |
| imu_degraded | within_class | B1_EarlyConcat | 59.179 / 1.658 / 82.553 | 56.667 / 1.600 / 82.116 | +2.512 [+1.096, +3.972] | +0.058 [-0.143, +0.315] | +0.437 [-0.110, +0.917] |
| imu_degraded | global | M6_QREF_jitter | 71.119 / 1.581 / 91.200 | 68.259 / 1.459 / 89.515 | +2.861 [+1.299, +4.333] | +0.122 [-0.089, +0.373] | +1.684 [+1.150, +2.210] |
| imu_degraded | within_class | M6_QREF_jitter | 71.119 / 1.581 / 91.200 | 71.169 / 1.401 / 91.394 | -0.050 [-1.636, +1.370] | +0.180 [-0.044, +0.401] | -0.194 [-0.667, +0.292] |
| imu_degraded | global | M6_no_qI | 71.269 / 1.735 / 91.225 | 68.333 / 1.606 / 89.450 | +2.935 [+1.449, +4.478] | +0.129 [-0.101, +0.367] | +1.774 [+1.211, +2.309] |
| imu_degraded | within_class | M6_no_qI | 71.269 / 1.735 / 91.225 | 70.771 / 1.446 / 91.274 | +0.498 [-1.079, +1.966] | +0.289 [+0.068, +0.535] | -0.049 [-0.556, +0.392] |

## Scope and reproducibility

One authorized pass used the ten locked model configurations, original routing, temperatures and calibration thresholds. No fitting or recalibration occurred. All six scenarios, both protocols and nominal 1%, 2% and 5% are separate in [means.csv](means.csv) and [paired_ci.csv](paired_ci.csv). AP uses continuous event scores. Recall and FPR use strict branch-specific alarms. [routing_test.csv](routing_test.csv) gives fold counts. [video_shuffle.csv](video_shuffle.csv) includes each seed and its three-seed summary.

Each fold has equal weight. The 1,000 paired bootstrap draws resample scene clusters with replacement within folds using seed 4000 + fold. Each draw is shared across models, modes and controls. Intervals use the 2.5th and 97.5th percentiles of the five-fold mean difference with thresholds fixed.

Mode B uses Prior, Start, Impact and End. Mode A keeps Prior and Start. Both use the full IMU window. The retrospective jitter proxy covers −2,000 to −500 ms. Simulated noise provides no evidence about stuck sensors or live early warning. Similarity clusters cannot guarantee driver independence.

The [Phase 1 record](PHASE1_SUMMARY.md) describes the earlier hold. [Phase 2 audit](phase2_audit.json) records GO_TEST and integrity checks. Verify locally with `python -B scripts/check_qaf_v3_1.py`. Private predictions remain in the ignored cache. Public tables contain aggregates only.

Data from Shi et al., [SynSHRP2 v3](https://doi.org/10.15787/VTT1/FOZRSM), VTTI, CC BY 4.0.
