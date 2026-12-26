# Claim provenance

All paths use the discovery directory in snapshot 2834010a634927215c91c7e79248ecea2032dade. G is stage_g, J is stage_j_hardening and K is stage_k_scientific_strengthening. Unprefixed audit results are in Stage L. The heading numbers below follow manuscript/main.tex. Prior verdicts remain historical.

|Manuscript or decision|Evidence and transformation|Scope|
|---|---|---|
|Abstract, §§1,6,7|Tables 1–3 and HYPOTHESIS_RECONCILIATION. Compare means of per-window or per-gap errors within a single channel. No pooled percentage.|Bounded synthesis|
|§1.1 references|K/PRIOR_ART_COMPARISON.csv, K/manuscript_v1_2/references.bib, SOURCE_CHECKS, NOVELTY_AND_PRACTICAL_VALUE_AUDIT|Partial access. Bibliography is a subset of historical records.|
|§2 geometry and sparse system|kmrds/solver.py lines 41–103, 144–258, kmrds/data_io.py 28–65 and K/candidate_kmrds/solver_cand.py 37–246|Frozen definitions. Only the joint AB change is assessed.|
|§2 duration, §3 scalar analysis|mechanisms.py, THEORY_NUMERICAL_CHECK, FINAL_THEORY_CORRECTIONS. Timestamp probe uses 20 observations at offsets i × .005, i=0…99.|Stage L synthetic diagnostics|
|§4 chronology and risk|K/FROZEN_CONFIRMATION_PROTOCOL.json, SHA256SUMS and SHA256SUMS_V2_RFU_FIX, K/EXTERNAL_VALIDITY_REPORT, K/phase5_navinst_stream_audit and phase5_navinst_verified_alignment, navinst_bag_reader, K v2 evaluator lines 85–181. NAVINST_REFERENCE_AUDIT reconciles discrepancies.|Recorded Stage K prospective evidence with calibration amendment|
|§4.2, Table 1|G/study1_real_dropouts + J/phase4_matched_controls_study1, J/phase5_natural_dropouts, K/phase5_boreas_rt_natural_dropouts → NATURAL_RMSE and REFERENCE_AND_COHORT_CLAIM_MAP. boreas_rt_sensor_inventory joins route by sequence.|G/J v1, later Gaussian control on G, K AB without rails|
|§4.4 scenarios, controls|G/run_confirmatory_eval.py 111–216, kmrds/baselines.py, J/run_phase4_fairness_and_stats.py 58–180, K/run_phase5_prospective_confirmation.py 72–110, v2 evaluator 53–79 and 183–259|Controlled edits on real streams|
|§4.5, §5.1 sensitivity|K/phase1c_reference_alignment_sensitivity → row flags and cohort means in REFERENCE_ALIGNMENT_REASSESSMENT and REFERENCE_AGGREGATES|Diagnostic v1 only, 80 gaps|
|§5.2, Table 2|G/study2_dual_imu_faults and J/phase4_matched_controls_study2 → traversal means versus K/STATISTICAL_REASSESSMENT → STUDY2_RECHECK. Deltas and Walsh averages use opposite direction conventions as documented in the statistical audit.|Historical with post-hoc controls|
|§5.2 ablation|G/study3_ablations full values cross-checked with G Study 2 → HISTORICAL_ABLATION. K/phase7_diagnostic_regression_accessed → ACCESSED_DIAGNOSTIC.|AB reanalysis on accessed cohorts distinct from historical ablation|
|Table 3, §5.3 and decision|K/PROSPECTIVE_EVALUATION (rmse_all grouped by track, channel, scenario, method) → FINAL_MATCHED_BASELINE_SUMMARY, HYPOTHESIS_RECONCILIATION. Compare with K/phase5_prospective_fixed_stats → PROSPECTIVE_RECHECK. Fault-only examples use rmse_fault → FAULT_MASK_DIAGNOSTIC. Detection examples use candidate fi_f1, not scenario F1.|Stage K scores, independently recalculated effects and tests. No raw replay|
|Fig. 1|Same K per-window errors divided AB / scenario-tau v1 in identical windows. Sorted within each track and cell. 32 paired points per panel. No threshold fitted.|Stage L visualization|
|§6 compute and withdrawn claims|K/phase6_runtime_latency, N_grid 1000 median, K/run_phase6_practical_impact.py lines 223–250. CAUSALITY_TEST_RECEIPT, LATENCY_INFORMATION_AUDIT.|Legacy offline timing and synthetic falsification only|
|Availability, gates 9–10|DATA_INPUTS, DEPENDENCIES, REPRODUCIBILITY_AUDIT, VENUE_AND_AUTHOR_CHECKLIST|Receipt-level provenance, no new rights asserted|

exhibits.py independently reads source CSVs and compares with recalculated summaries before writing the TeX fragments. verify.py regenerates and checks all four fragments. Full-precision supporting tables take precedence over displayed rounding.
