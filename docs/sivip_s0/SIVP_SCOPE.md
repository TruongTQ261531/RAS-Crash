# SIViP S0 | BLOCKED_INPUT

**Question.** Does observed degradation predict which paired decisions improve when visual evidence is used, beyond the IMU score and confidence alone, subject to a common false-alarm budget? The scientific object is the conditional change in decision loss. This is testable in principle. The available evidence cannot currently support an independent answer.

A signal-processing contribution would require evidence that a measured degradation descriptor changes useful decisions under controlled perturbations and generalizes to fresh acquisition groups. A gain from training exposure, visual label cues, score scaling or threshold shifts alone fails this interpretation. Mode B is retrospective event verification. There is no claim of early warning, real camera deployment or causal identification.

## Exposure ledger

The boundaries below come from existing aggregate records and protocol descriptions. No row-level mapping was reconstructed. Hashes and fold counts are in S0_DECISION.json. Historical permissions are exhausted.

|Line and evidence under repository root|Prior use and eligibility|
|---|---|
|docs/research/CODEX_01_SENSOR_VISION_20261216 and recovery_v3|Initial 256 exposed, 254 usable in development. Recovery used nested 32/64/96 prefixes in eight archive blocks, four development folds, inner selection and duplicate purging, with 764 usable at largest scale. First 572 positions per block designated development, next 122 confirmation, remainder reserved (4576/976/979 allocated before filtering). These local reservations cannot survive later whole-cohort exposure.|
|reports/qaf_sv_lite|Seeds 42–44, stratified Event_ID, train 4569, tuning 489, calibration 490 and evaluated 980 per split. Overlapping histories.|
|reports/qaf_sv_v2 and v22 cache|Five outer scene folds, seed 42. Inner eight blocks seeded 142+fold, first tune, second calibration, six training. Fit, model/router selection, threshold setting and evaluation already occurred.|
|reports/qaf_sv_v3|Blocked quality design. Clean train normalization and tune screening, then component diagnosis on train/tune. No fresh cal or evaluation authority. Jitter choice informed by tune.|
|reports/qaf_sv_v3_1 and PAA archives|Copied v2.2 split. Both visual modes used train fits, tune selection and temperature/router fitting, cal threshold checks, then locked outer evaluation. Phase 1 HOLD was superseded by the recorded final run. PAA reuses evidence. Every group served as an outer evaluation group once and development in the other four folds. No historical test is unseen.|
|reports/qaf_sv_t1_aug_diag|Matched augmentation controls fit on train, temperatures on tune, thresholds on cal and diagnostic comparisons on tune. Branch A lacks a demonstrated M6 advantage over both controls.|
|reports/qaf_sv_temporal_pilot|Preserve original block, interrupted attempt and authorized fold-0 reconstruction. Mode B clean train projection, augmented training, mixed tune temperature, cal locking, tune comparisons and reversal/shuffle. dev_mode_b_02 STOP_KEEP_PR1.|
|reports/qaf_sv_qmf_preflight and qaf_sv_qmf_5fold_dev|Synthetic checks preceded one Mode B configuration. Train 3N, cal calibration, tune comparison and shuffle. STOP_DO_NOT_INVEST. No new independent evaluation in either pilot.|
|MASTER_EXECUTION_STATUS.md and docs/research/S1_VZCRASH_PILOT.md|Separate IJVD line, VZCrash revision 42e1482d005c0e545379d6cfa4939486c9fe4249. Official vehicle split, pilot then full train/validation and frozen evaluation once. Inertial and GPS labels include normal driving. No established paired camera cohort or reuse approval.|
|docs/research/recovery_v4 and recovery_v5|Simulation only. V4 family 0–4 base seeds 0–59 with variants, shortcut pilot discarded and revised seeds, 60–79 and family 5 reserved. V5 encounter IDs 100000–100239 train, 101000–101079 calibration, 102000–102119 and 202000–202119 development. Four variants per encounter. Confirmation/final seed blocks uninstantiated. Neither supplies road validation.|

The 5,837 Prior-embedding connected components (cosine ≥0.90) proxy scenes. Driver and trip linkage remain unresolved. The same 574-event component accounts for 87.9% of each 653-event tune set in folds 1–4, absent from fold 0. Repeated folds cannot supply five independent validations. Per-ID lineage across unrelated manifests remains unknown and is a blocker. The historical calibration partitions have also informed design.

## Prior-art boundary

[Matrix](PRIOR_ART_MATRIX.csv) is a screening register. Author-source checks are distinguished from leads needing primary-text verification, including their actual splits. No exhaustive priority or venue-fit claim. The closest threat is cascade deferral. For fixed binary actions I and F and equal misclassification losses, conditional gain equals P(F correct | X) − P(I correct | X). Subtracting cost and thresholding is ordinary cost-sensitive deferral. A false-positive multiplier can often be absorbed into class weights. Adding familiar quality features and post-hoc calibration alone does not establish novelty.

Moon et al. already isolate quality dependence with frozen evidence. QMF and TMC already adapt to modality reliability. Existing project recovery also tested quality residuals and pairing. The open issue is whether a *specific* signal measurement changes the risk frontier beyond an equally informed cost-sensitive cascade. A pure relabeling must be reframed. Before S1 compare full texts, supplements and implementations on conditioning variables, supervision, loss, action space, calibration and guarantees. If reducible to an existing rule, set REFRAME_NOVELTY and pursue only a distinct measurement or falsification question. Current evidence leaves exact equivalence unresolved.

See [data register](DATASET_FEASIBILITY.md) and [draft protocol](PROTOCOL_DRAFT.md). No independent group inventory, sufficient support or permissions are established. Stop at S0.
