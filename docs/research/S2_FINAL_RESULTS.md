# Final VZCrash results — 2026-12-15
Single frozen official test [run 49341113041](https://github.com/TruongTQ261531/RAS-Crash/actions/runs/49341113041), job 151836322302, code 5e102d4d5fddd27b4f17c28a0235f0697c4dccd0, revision 42e1482d005c0e545379d6cfa4939486c9fe4249. Synthetic feature equivalence and CPU CI passed. Aggregate extracted from runner log. Train 137954, validation 27175, test 24174 (4221 crash, 3633 near miss, 16320 normal); reported event ID overlap zero. Program 2186.85 seconds, peak RSS 2534900 KiB. No further test or tuning authorized.

| Model | Clean AP % | Recall % | Actual FPR % | Mean stress AP % |
|---|---:|---:|---:|---:|
| physical_peak_xy   | 89.622 | 52.642 | 0.937 | 89.331 |
| logistic acc  | 94.288 | 71.926 | 1.133 | 94.034 |
| logistic acc aug | 94.108 | 71.950 | 1.153 | 93.975 |
| logistic fusion  | 95.575 | 78.844 | 1.183 | 94.798 |
| logistic fusion aug | 95.497 | 78.370 | 1.233 | 94.950 |
| hist_tree acc  | 96.422 | 81.237 | 1.073 | 96.020 |
| hist_tree acc aug | 96.457 | 81.592 | 1.073 | 96.382 |
| hist_tree fusion  | 97.423 | 88.131 | 1.163 | 96.588 |
| hist_tree fusion aug | 97.279 | 87.467 | 1.183 | 96.928 |
| hist_tree acc_gyro  | 97.088 | 84.577 | 1.078 | 96.393 |
| hist_tree acc_speed  | 96.985 | 85.880 | 1.153 | 96.402 |

Frozen primary augmented fusion improves stress AP over clean fusion under clip2, missing gyro and missing speed, but loses on clean and clip4. At clip2 recall 85.19 vs 80.55%, FPR 1.057 vs 0.857%; missing speed recall 84.32 vs 86.95%, FPR 1.208 vs 1.639%. Not uniform dominance. Clean fusion AP 97.423 vs accel-only 96.422 and physical 89.622. Primary clean AP 97.279, recall 87.467%, FPR 1.183%; 3692 TP, 529 FN, 236 FP. Validation-selected target 1% is not guaranteed on test. Physical baseline AP matches published v1 rounded value, CNN-RNN reported 97.56% remains higher than both fusion models; no SOTA claim. Source revision comparability to published benchmark not independently established. Size estimates 292554 and 292858 bytes, not deployed footprint. Final log has no inference timing; use S2 measured batch timing with qualification. Source vehicle-disjoint split as documented, not independently verified by vehicle IDs; no paired confidence intervals from aggregate-only evidence. Triggered-event classification, variable record lengths, virtual component clipping and full modality removal, not real smartphone or continuous detection. Test prevalence 17.46%, not population incidence. No causal or early-warning claim. Novelty is bounded empirical cost/robustness tradeoff, not new algorithm or first fusion. Q3 manuscript GO, acceptance not guaranteed; targeted prior-art and current venue fee/indexing check during manuscript, no additional experiments. Preserve negative results.
