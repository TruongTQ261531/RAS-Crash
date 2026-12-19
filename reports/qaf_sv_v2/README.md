# QAF-SV v2.2 · single-pass CPU pilot

**Primary outcome — improvement not established. Keep M1 as default.** PDF v1 remains on hold.

The only primary endpoint is M5 minus M4 recall on degraded IMU in post-event verification at nominal 2% using shifted calibration. Results are equal-fold means. The five scene-group folds share development data and do not constitute independent cohorts. The earlier analysis used this same dataset.

## Gate A: Protocol & Engineering Integrity

| Check | Evidence | Result |
|---|---|---|
| Input | SHA-256 and four manifest members verified. 115,437,356 bytes exceeds the v1 100 MB target. | PASS with explicit size exception |
| Preflight | 5,837 scene groups, largest 574. Both classes in every partition, zero group overlap. | PASS |
| Unit suite | All 19 checks including 7 required protocol tests. See [execution order](run_order.txt). | PASS |
| Real calibration | 720 recalculated model × fold × mode × protocol × alpha checks before test. All 519-negative budgets respected (4, 9, 25). | PASS |
| Exact IMU-Branch Decision Equivalence on Fallback Events | Element-wise comparison on real cal, extra outage replay with nonempty fallback for all hard fallback routers, then test. | PASS |
| Server CPU | 200 measured runs per branch and K, 1,200 runs total. | PASS |

## Gate B: Empirical Outcome

All contrasts are percentage points with cluster-paired 95% intervals. Non-inferiority requires the lower endpoint to be at least −0.5 points for each metric and condition.

| Endpoint | Difference [95% CI] | Result |
|---|---:|---|
| Primary M5 − M4, shifted recall | -1.866 [-4.026, +0.263] | Improvement not established |
| M5 − M1, clean, recall (clean calibration) | +0.896 [-0.078, +2.074] | Non-inferior |
| M5 − M1, clean, AP (clean calibration) | -0.117 [-0.475, +0.200] | Non-inferior |
| M5 − M1, blur, recall (clean calibration) | +1.418 [+0.599, +2.464] | Non-inferior |
| M5 − M1, blur, AP (clean calibration) | -0.140 [-0.458, +0.162] | Non-inferior |

## Observed operating points

Mode B, degraded IMU, shifted calibration at nominal 2%. FPR is measured, not imposed on test.

| Model | Recall | FPR | AP | ROC AUC |
|---|---:|---:|---:|---:|
| B1_EarlyConcat | 59.179% | 1.658% | 0.8255 | 0.9199 |
| B2_StackedLogit | 53.284% | 1.330% | 0.8267 | 0.9211 |
| B3_GMU | 23.060% | 1.407% | 0.6159 | 0.8234 |
| B4_EntropyWeighted | 51.940% | 1.503% | 0.8200 | 0.9220 |
| M1_IMU_HistGB | 53.955% | 1.657% | 0.7886 | 0.8955 |
| M2_IMU_CNN | 29.478% | 1.812% | 0.6394 | 0.8408 |
| M3_Vision_v2 | 19.254% | 1.773% | 0.5863 | 0.8352 |
| M4_NaiveAvg | 52.761% | 1.716% | 0.7990 | 0.9124 |
| M5_QAF_SV_v2 | 50.896% | 1.735% | 0.8000 | 0.9110 |
| M5_no_fallback | 50.896% | 1.735% | 0.8000 | 0.9110 |
| M5_no_qI | 53.881% | 1.754% | 0.8042 | 0.9107 |
| M5_no_qV | 52.090% | 1.426% | 0.8081 | 0.9109 |

## Gate estimates and secondary analyses

- post_event_verification had bV = 0 in 0/5 folds and bI = 0 in 0/5 folds.
- prior_start_ablation had bV = 0 in 0/5 folds and bI = 0 in 0/5 folds.

[Parameters](parameters.csv) include all bound hits. [Routing](routing.csv) gives branch rates, fallback detections and per-class qI. [Calibration](calibration.csv) contains both threshold families and all realized calibration FP counts. [Outage replay](cal_dropout_check.csv) tests decisions only. Its stress FP counts do not define calibration budgets. The no-fallback control has no branch 1 by construction.

See [fold results](metrics.csv), [means](means.csv), [paired comparisons](paired.csv) and [shuffle controls](shuffle.csv). Recall contrasts and shuffle operating points use nominal 2%. AP does not depend on the decision thresholds and appears once per comparison under the clean protocol in the paired table.

### Interpretation

- Both full-model slopes were positive in all folds. Removing qI gave 53.881% recall at 1.754% FPR versus 50.896% at 1.735% for the full gate on the primary setting. The clean qI averages were 0.739 for Crash and 0.902 for Near-Crash. Under IMU degradation they were 0.483 and 0.507. Consequently qI may reflect crash dynamics as well as signal quality. The no-fallback control tied the full model on this setting.
- The secondary Prior/Start-only ablation raised recall relative to its own M4 by 7.164 points [4.818, 9.261]. Its M5 recall was 50.149% at 1.928% FPR versus 42.985% at 1.850% for M4. M1 still reached 53.955% at 1.657%. The larger difference mainly reflects weaker M4 performance. This ablation cannot replace the primary comparison.
- In Mode B, mean matched minus globally shuffled recall was +3.532 points on clean with clean calibration and +11.542 points on degraded IMU with shifted calibration. Within-class differences averaged +0.423 and 0.000 points. None of the 15 within-class intervals per setting had a positive lower bound. The control provides limited evidence for event-specific matching.
- On actual calibration inputs no triggered fallback occurred. The additional forced outage exercised 271 to 653 fallback events per fold and calibration condition in hard-fallback models. On the test set the Mode B hard detector fired for approximately 86.2% of dark examples, 100% under dropout and 0% on clean, blur and occlusion. Actual branch-1 rates were 50.43% on dark and 58.21% on dropout because some events never triggered. Zero detections on observed blur examples do not exclude future detections.
- The 0.90 grouping threshold joins 11.78% of events into multi-event components. The largest group changes from 4,361 at 0.85 to 574 at 0.90 to 12 at 0.92. This sensitivity limits the interpretation of scene independence.

## Timing scope

This is a **server-CPU microbenchmark with synthetic JPEG buffers (excluding raw-file I/O and event-completion wait time for End.jpg)**. The timing harness uses fold 0 calibration IMU examples, 640 × 480 in-memory JPEGs, OpenCV decode and quality, and for fused events 224 × 224 resize plus MobileNetV3-Small with weights=None. Five warm-ups precede 200 full-path timings for each branch and K. [Overall estimates](benchmark.csv) mix whole [per-run times](benchmark_runs.csv) in proportion to empirical test routing, cycling within branch. They are neither sums of marginal percentiles nor end-to-end measurements on test imagery.

See the [protocol](protocol.md), [audit](audit.json), [manuscript corrections](manuscript_patch_notes.md) and [hashes](evidence.sha256). Run `python scripts/check_qaf_v22.py` from the repository root to verify aggregate evidence offline.
