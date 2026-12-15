# Lightweight multisensor vehicle crash classification under virtual sensor degradation

**Author-review manuscript — 15 December 2026. Not submitted.** IJVD-oriented text; author and submission details remain outside the scientific draft. AI-assisted writing and research must be disclosed.

## Abstract
This study evaluates compact classifiers of triggered vehicle events under virtual sensor degradation using all 189,303 records in the official VZCrash partitions. Statistical acceleration, angular-rate and speed features support logistic regression and histogram gradient boosting. On 24,174 held-out events, clean-trained multisensor boosting achieves 97.423% average precision (AP), versus 96.422% using acceleration alone and 89.622% for a physical peak rule. The validation-selected augmented multisensor model attains 97.279% clean AP and 96.928% mean AP over four stress conditions, versus 96.588% for clean-trained fusion. At ±2g clipping, recall increases from 80.550% to 85.193%, while false-positive rate increases from 0.857% to 1.057%. The augmented classifier's estimated serialised size is 292,554 bytes. These results quantify incremental sensor value and modest, condition-dependent augmentation benefits; they do not demonstrate continuous monitoring, smartphone deployment or a new state-of-the-art algorithm.

Keywords: vehicle safety; crash classification; vehicle telematics; multisensor fusion; inertial sensing; angular velocity; GPS speed; sensor saturation; missing modalities; data augmentation; gradient boosting; average precision.

## 1. Introduction
Vehicle telemetry can support recognition of potentially serious traffic events. Large acceleration peaks are useful but do not by themselves distinguish a crash from a road disturbance, evasive manoeuvre or other high-amplitude event. Combining kinematic measurements can add context, but the availability and dynamic range of these measurements may vary. Compact models are of interest where computational cost constrains the detector.

VZCrash (Bianconcini et al., 2026) provides a large benchmark of reviewed vehicle events. Its first public paper version evaluates acceleration-based detectors and provides gyroscope and GPS-derived speed as additional streams. Earlier work by Kubin et al. (2022) already combines these three streams with deep self-supervised learning and augmentation. Thus neither multisensor crash detection nor augmentation is new. The present study addresses a narrower empirical question: what incremental benefit do extra streams and simple degradation augmentation provide for compact supervised classifiers on the released VZCrash partitions, and what limitations remain when an observation is removed or clipped?

RQ1: How do compact classifiers and modality ablations compare on clean records?
RQ2: How does degradation augmentation change ranking and operating-point behaviour under fixed virtual sensor conditions?
RQ3: What computational and model-size tradeoffs are observable in the hosted CPU experiment?

Contributions are a controlled within-benchmark comparison across modalities, a paired-condition stress evaluation with fixed validation-selected thresholds, and a measured compact-model tradeoff including unfavorable outcomes. No algorithmic novelty, smartphone deployment, or first-ever fusion claim is made.

## 2. Related work
### 2.1 Vehicle-event classification
The VZCrash paper (Bianconcini et al., 2026, v1, Sections II–III) documents event selection from onboard acceleration triggers and subsequent review, and evaluates a horizontal acceleration peak score alongside deep neural classifiers. The v1 comparison uses acceleration, although additional kinematic streams are provided. Reported AP values of 89.62% for the physical baseline and 97.56% for CNN-RNN motivate an empirical study of compact classifiers using the additional streams. These external numbers are contextual, not measured by the present experiment; comparability of the released revision to the authors' evaluation has not been independently established.

Kubin et al. (2022; online 2021) already combine acceleration, angular rate and GPS-derived speed, with multimodal contrastive self-supervision and augmentation. Consequently, the present work cannot claim that this sensor combination or augmentation is original. Its distinction is a compact supervised feature representation, a public benchmark with a fixed official partition, and explicit stress and operating-point comparisons. No claim is made that these design choices outperform Kubin's system. Work on unsafe manoeuvre recognition using dashcam and kinematic streams (Simoncini et al., 2022) further illustrates that diverse sensor evidence is established in transport safety, though unsafe manoeuvres are not identical to labelled crash events.

### 2.2 Observation constraints and event selection
Rodegast et al. (2024) consider collision detection for motorcycle protection systems under a much shorter time requirement than the present record-level study. Their simulation setting and observation assumptions differ from VZCrash. Incomplete multimodal learning is also an established research area, as reviewed by Zhan et al. (2025). Here complete modality removal is a deliberately restricted experimental condition; it is neither a new general missing-modality algorithm nor a claim about field failure rates.

A recent preprint by Lee, Badescu and Lin (2026) addresses trip-level collision identification without requiring a recorded trigger. Their task uses routine vehicle telemetry and subsequent activity and is distinct from the classification of already triggered records. It highlights why a high score for a downstream event classifier does not establish whole-trip or fleet-wide crash sensitivity. Our study retains the narrower task, using no post-trip insurance or vehicle activity features.

The research gap is therefore framed as a dataset-specific evaluation question, not a claim that the literature lacks multisensor crash classifiers. The work measures the incremental contribution of gyro and speed, the cost of virtual degradation, and the performance tradeoff of simple augmented training under one fixed split. A newer VZCrash v2 is indexed, but full version-specific text could not be retrieved; benchmark statements here are explicitly limited to v1.


## 3. Data and methods
### 3.1 Data and partitioning
The official VZCrash release (VZC Research Chapter, 2026), revision 42e1482d005c0e545379d6cfa4939486c9fe4249, is used under CC BY-NC 4.0 for noncommercial research. It comprises triggered recordings from vehicle-installed devices; the source paper reports expert review and a vehicle-disjoint partition. Our pipeline checks event IDs for duplicates and cross-partition overlap (none reported), not independent vehicle identifiers. Crash labels (0) are positive; near misses (1) and other driving events (2) are negative. In the source taxonomy, crashes can include unintended roadway departures as well as impacts; the present binary label follows that taxonomy without relabelling. The usual record duration is 16 seconds; actual sample counts vary, and the entire available record is summarised without asserting a fixed contact time. Sensors are acceleration in g and angular rate in degrees/s at nominal 100 Hz and GPS-derived speed in km/h at nominal 1 Hz. No location coordinates, video or IDs are used as model features.

| Partition | Total | Crash | Near miss | Other driving |
|---|---:|---:|---:|---:|
| Training | 137954 | 22603 | 20802 | 94549 |
| Validation | 27175 | 4255 | 4246 | 18674 |
| Test | 24174 | 4221 | 3633 | 16320 |
| Total | 189303 | 31079 | 28681 | 129543 |

Note: observed crash-label total is 31,079, not the 31,090 reported in the source paper. The 11-event discrepancy is not explained by available aggregate evidence; use observed counts throughout, do not silently reconcile. The class-positive proportions are 16.38%, 15.66% and 17.46% in training, validation and test respectively. Test prevalence is 17.46%; this curated event distribution is not road crash incidence.

Table 1. Observed partition counts are reported above. Table totals are calculated from the pinned released labels rather than copied from the paper.

### 3.2 Features and classifiers
For a scalar series, compute maximum absolute value, RMS, 95th percentile of absolute value, signed mean, standard deviation and an all-missing indicator from finite samples. For acceleration, apply this summary to horizontal norm, three-axis norm, magnitude of adjacent-sample first differences scaled by nominal 100 Hz, and each axis (36 features). Angular velocity contributes 24 features (norm and three axes). Speed contributes 13 features (speed and first differences summarised plus last-minus-first speed if valid). Total dimensionality is 73; ablations use 36, 60 or 49 features. Negative speed values are treated as missing. Timing assumptions are nominal, not individually verified timestamp spacing. The physical score is the maximum horizontal acceleration norm; missing acceleration receives a fallback score of -1. Logistic regression uses training-median imputation, standard scaling and C=1, with max_iter=500. Histogram gradient boosting uses at most 100 iterations, 15 leaves, L2 penalty 1 and disabled early stopping; random seed 2026. Remaining library defaults apply. Implementations use scikit-learn (Pedregosa et al., 2011). All models use the official training partition only. The three accelerometer and gyro axes are used as provided; no new orientation correction or inferred impact alignment is performed. For a vector series a(t), horizontal magnitude is sqrt(a_x(t)^2 + a_y(t)^2), and the physical score is the maximum of that magnitude over valid samples. The jerk proxy is 100 times the norm of the adjacent recorded acceleration differences (g/s); it is not computed from a per-sample timestamp. The feature vector also retains signed means and axis-specific variability; thus it is not invariant to arbitrary device rotations. No event metadata, vehicle size or gyro firmware flag is supplied as a predictor. Features are computed in floating point and stored as float32 for S2. Missing values are handled by the fitted imputer for logistic regression and by the tree implementation for HistGB; the same feature definitions are applied to clean and stressed inputs.

### 3.3 Virtual stress and augmentation
Five conditions are clean, component-wise acceleration clipping at ±2g or ±4g, removal of the complete gyro view, and removal of the complete speed view. Clipping is applied to already recorded acceleration, not a hardware transfer model. Missing views are encoded as missing summaries and corresponding missing indicators. Augmented acceleration-only training concatenates clean and two clipped variants; augmented full fusion concatenates all five. Variants reuse labels and are not independent events. Clean comparators use only clean training features. The initial pilot ±8g produced no clipping exposure; this was replaced by ±2g before final test. On the test set, 3870/4221 crash records exceed ±2g in at least one component and 1274/4221 exceed ±4g. Among negatives the respective counts are 1391/19953 and 100/19953. No claim of real low-cost hardware validation follows.

### 3.4 Evaluation
The initial pilot used one shard each and was class-imbalanced; the final analysis uses all 11 training, three validation and two test shards. Ten learned configurations and the physical rule were evaluated on validation. The augmented fusion HistGB was selected by mean AP over the four stress conditions; the clean fusion HistGB by clean AP. All comparators and their thresholds were recorded in the frozen protocol before test. For each model, the threshold was chosen on clean validation to target at most 1% false positives, accounting conservatively for score ties. It is held fixed across test conditions, so test FPR can exceed 1%. Precision is TP/(TP+FP) when defined, recall is TP/(TP+FN), and FPR is FP/(FP+TN). Average precision is the sum over score levels of precision weighted by the corresponding increment in recall, as implemented by scikit-learn. Precision–recall evaluation is particularly informative under class imbalance (Saito and Rehmsmeier, 2015). AP is average precision, not accuracy or trapezoidal PR-AUC. Report recall, FPR, negative subgroups, counts and model size; mean stress AP is an unweighted average across four synthetic conditions, not an expected operational AP. Scores from different stress conditions refer to repeated measurements of the same events. No statistical significance or paired confidence interval is claimed from aggregate-only records.

## 4. Results
Table 2 summarises all frozen comparators. Validation AP is included to show the basis for selection, not as a second test result.

| Model | Validation AP (%) | Test AP (%) | Test recall (%) | Test FPR (%) | Mean stress AP (%) |
|---|---:|---:|---:|---:|---:|
| Peak XY | 88.484 | 89.622 | 52.642 | 0.937 | 89.331 |
| Logistic acc | 93.700 | 94.288 | 71.926 | 1.133 | 94.034 |
| Logistic acc + aug | 93.487 | 94.108 | 71.950 | 1.153 | 93.975 |
| Logistic fusion | 95.137 | 95.575 | 78.844 | 1.183 | 94.798 |
| Logistic fusion + aug | 95.185 | 95.497 | 78.370 | 1.233 | 94.950 |
| HistGB acc | 95.910 | 96.422 | 81.237 | 1.073 | 96.020 |
| HistGB acc + aug | 95.922 | 96.457 | 81.592 | 1.073 | 96.382 |
| HistGB fusion | 97.318 | 97.423 | 88.131 | 1.163 | 96.588 |
| HistGB fusion + aug | 97.220 | 97.279 | 87.467 | 1.183 | 96.928 |
| HistGB acc_gyro | 96.834 | 97.088 | 84.577 | 1.078 | 96.393 |
| HistGB acc_speed | 96.701 | 96.985 | 85.880 | 1.153 | 96.402 |

### 4.1 Multisensor comparison
Clean HistGB fusion improves AP by 1.001 percentage points over acceleration-only HistGB and 7.801 points over the physical rule. At the validation-selected thresholds it detects 3720 of 4221 crashes versus 3429 for acceleration-only and 2222 for the physical rule, with 232, 214 and 187 false positives, respectively. Because realized FPR differs, these counts are not comparisons at exactly equal test FPR. Gyro-only addition and speed-only addition yield AP 97.088% and 96.985%; each improves on acceleration alone. This demonstrates incremental value on this dataset, not causal contribution or universality. Relative to the physical baseline, the clean fusion model has a net increase of 1,498 true positives and 45 false positives at its own fixed threshold. Relative to acceleration-only HistGB, its net increase is 291 true positives and 18 false positives. These are count differences, not identities of uniquely rescued events. The clean-trained accelerometer-plus-gyro and accelerometer-plus-speed models have AP increases of 0.666 and 0.563 percentage points respectively over the clean acceleration-only HistGB. The complete fusion model yields the largest clean AP. The results are consistent with complementary predictive information but do not demonstrate a causal interaction between the streams. Near-miss and other-driving subgroup FPRs are retained in the supplementary results.

### 4.2 Robustness tradeoff
Table 3 compares the two full-fusion configurations on the same records and frozen thresholds.

| Condition | Plain AP (%) | Augmented AP (%) | Plain recall (%) | Augmented recall (%) | Plain FPR (%) | Augmented FPR (%) |
|---|---:|---:|---:|---:|---:|---:|
| clean | 97.423 | 97.279 | 88.131 | 87.467 | 1.163 | 1.183 |
| clip2 | 96.502 | 96.996 | 80.550 | 85.193 | 0.857 | 1.057 |
| clip4 | 97.409 | 97.250 | 87.941 | 87.373 | 1.163 | 1.178 |
| no_gyro | 96.376 | 96.685 | 81.545 | 84.009 | 1.093 | 1.158 |
| no_speed | 96.065 | 96.780 | 86.946 | 84.317 | 1.639 | 1.208 |

The preselected augmented model increases mean stress AP by 0.340 percentage points relative to clean fusion but decreases clean AP by 0.144 points. At ±2g, recall increases by 4.643 points (196 additional positive classifications net), while FPR rises by 0.200 points. Missing gyro recall increases; missing speed recall decreases even though AP rises and FPR falls. At ±4g, augmentation does not improve AP. The effect is therefore not uniform. The physical rule's zero recall under ±2g is explainable directly: the fixed threshold 3.6636g exceeds the maximum clipped horizontal norm sqrt(8)g; ranking AP nevertheless remains 88.448%. This illustrates the difference between ranking and fixed-threshold robustness, not a novel mathematical result. For the primary augmented model on clean test records, 3692 TP, 529 FN, 236 FP and 19717 TN are observed; 79 of 3633 near misses and 157 of 16320 other events are false alarms.

Table 4 extends the stress comparison to the physical baseline and acceleration-only HistGB.

| Condition | Peak AP (%) | Acc HistGB AP (%) | Acc+aug HistGB AP (%) | Full HistGB AP (%) | Full+aug HistGB AP (%) |
|---|---:|---:|---:|---:|---:|
| clean | 89.622 | 96.422 | 96.457 | 97.423 | 97.279 |
| clip2 | 88.448 | 94.843 | 96.187 | 96.502 | 96.996 |
| clip4 | 89.632 | 96.394 | 96.426 | 97.409 | 97.250 |
| no_gyro | 89.622 | 96.422 | 96.457 | 96.376 | 96.685 |
| no_speed | 89.622 | 96.422 | 96.457 | 96.065 | 96.780 |

The ±2g perturbation changes at least one acceleration component in 91.68% of test crashes and 6.97% of negative records; the corresponding ±4g proportions are 30.18% and 0.50%. These exposure counts help explain why averaging over all records can conceal condition-specific effects. They are not evidence that the source instruments operated at these limits. A nonzero AP under ±2g for the physical score alongside zero thresholded recall illustrates that the chosen decision threshold, rather than the impossibility of all ranking, determines operational failure. The acceleration-only augmented HistGB also gains recall under ±2g (79.41% versus 64.77%), with different FPRs (1.042% versus 0.722%). This is a useful control: improvements from augmentation are not exclusive to multimodal fusion. Under complete speed loss, the augmented fusion model reduces false alarms by 86 net relative to plain fusion but also yields 111 fewer true positives. The four stress cases are separate, not simultaneous. Neither conditional dominance nor general recovery of sensor information follows from these results.

### 4.3 Computational observations
S2 validation run uses Python 3.12.16, NumPy 2.5.5, PyArrow 24.0.0 and scikit-learn 1.10.0. Full train/validation program time is 1447.08 s with peak RSS 2669868 KiB; final run time 2186.85 s with peak RSS 2534900 KiB, including data loading and feature extraction. Clean fusion logistic size estimate 3706 bytes, clean fusion HistGB 292858 bytes, augmented fusion HistGB 292554 bytes, measured by internal pickle serialization (not deployment package). Validation batch classifier time per event is approximately 0.000289 ms for logistic fusion and 0.001408/0.001440 ms for clean/augmented HistGB fusion. These are amortized batch-prediction times on the hosted CPU excluding feature extraction, acquisition, and per-event invocation overhead; they cannot establish smartphone or end-to-end latency. No matched neural model timing is available. Logistic fusion is a compact alternative with AP 95.575%, trading ranking performance for smaller serialised size. No claim of measured speedup versus CNN-RNN. Table 5 separates fit time and amortised classifier-only time from whole-pipeline wall time.

| Model | Clean test AP (%) | Serialized bytes (internal) | Fit time (s), S2 | Batch prediction (ms/event), S2 |
|---|---:|---:|---:|---:|
| Logistic acc | 94.288 | 2522 | 0.795 | 0.000207 |
| Logistic acc + aug | 94.108 | 2522 | 2.890 | 0.000200 |
| Logistic fusion | 95.575 | 3706 | 1.640 | 0.000289 |
| Logistic fusion + aug | 95.497 | 3706 | 12.467 | 0.000294 |
| HistGB acc | 96.422 | 238499 | 0.995 | 0.001329 |
| HistGB acc + aug | 96.457 | 238171 | 2.502 | 0.001244 |
| HistGB fusion | 97.423 | 292858 | 1.789 | 0.001408 |
| HistGB fusion + aug | 97.279 | 292554 | 8.417 | 0.001440 |
| HistGB acc_gyro | 97.088 | 274372 | 1.516 | 0.001393 |
| HistGB acc_speed | 96.985 | 256985 | 1.242 | 0.001392 |

The final augmented HistGB fits on 689,770 rows including deterministic variants of 137,954 training events. Its clean-trained counterpart uses 137,954 feature rows. Additional variants increase training work but not the number of independent observations. Logistic fusion has about 79-fold smaller internal serialised size than the augmented full tree (292,554/3,706), at a cost of 1.703 percentage points in clean AP. The measured size does not include feature extraction, interpreter, libraries or the sensor subsystem. The final run did not record per-event timing, so the validation timing is not relabelled as a test measurement.

## 5. Discussion and limitations
### 5.1 Research questions and practical relevance
RQ1 is supported within the released split: both additional sensor views provide incremental ranking value, while the clean full-fusion model attains the highest clean AP among the frozen configurations. RQ2 receives a qualified answer: the selected augmented model improves average stress AP, but some individual conditions or fixed-threshold outcomes deteriorate. RQ3 is addressed by measured hosted CPU execution and serialised sizes, not by a deployment benchmark. A compact model is attractive for resource-constrained systems, but these observations justify further engineering assessment rather than a field-safety claim.

### 5.2 Threats to validity
The incremental fusion benefit and degradation-specific tradeoff motivate a compact baseline for future work on real-world sensor-based crash classification. The published v1 neural AP is numerically higher than our clean HistGB; source revision comparability and matched compute have not been independently established. The main contribution is a reproducible comparison and measured tradeoff, not a new learning algorithm. The source defines and filters triggered events; consequently recall/FPR apply only to that set. False alarms per hour and misses of crashes that never trigger collection are unmeasured. Feature summaries consume the available full event and may include future context relative to impact. The study does not address causal alert time, post-impact smartphone handling, varying phone orientation or SOS safety. Virtual clipping and complete removal are simplified perturbations, not measurements of hardware degradation, partial missingness or simultaneous failures. Dependence across vehicles and events cannot be quantified with retained aggregates; no independent vehicle-ID audit or event-level paired significance assessment is available. Results are within a single dataset, not evidence of transfer to other fleets. Source paper count differs slightly from observed label counts. Repeated test tuning was not performed. The source's population and event review pipeline can introduce selection effects; the positive rate of the released split cannot be transported directly into an operational positive predictive value. Aggregates permit descriptive comparisons and confusion-rate verification, but not group-level confidence intervals or paired hypothesis tests. Unobserved dependence, class imbalance and variation in available context constrain generalisation. Accordingly, the manuscript avoids claims of statistical significance, safety certification, lower hardware cost, or performance at exactly equal test FPR. The source's v1 neural baseline remains numerically higher in AP; reproducing it with identical inputs and computing resources is outside this study. Full latest-revision comparison is a literature verification limitation, not grounds to alter final model selection.

## 6. Conclusion
Compact supervised multisensor classifiers on VZCrash attain high AP, with incremental value from both angular velocity and speed. Virtual degradation augmentation offers a modest improvement in mean stress AP but trades off clean performance and individual operating points. These empirical results support a bounded benchmark contribution for automotive safety research, not deployment certification. Future work could examine independently measured devices or additional populations, but those are outside the present study.

## Data, code and declarations
Data: VZCrash (VZC Research Chapter, 2026), version 42e1482d005c0e545379d6cfa4939486c9fe4249; gated access and CC BY-NC 4.0 apply. No raw data or trained models are redistributed. The frozen code, configurations and aggregate evidence are retained in the research repository. Author-identifying repository links should be supplied in the appropriate submission field or anonymised according to the journal's double-blind procedure. Existing records and labels were reused; no new participants were recruited. The authors must verify institutional ethics requirements, any applicable consent/waiver for secondary data use, conflicts of interest, funding, authorship and the exact AI-use disclosure before submission. No exemption, approval or author declaration is asserted here.

## References
Bianconcini, T., Piñeiro Monteagudo, H., Pjetri, A., Trinci, T. and Taccari, L. (2026) ‘VZCrash: A Large-Scale IMU Dataset of Ego-Vehicle Crashes’, arXiv:2606.06074v1, accepted at IEEE ITSC 2026, https://arxiv.org/html/2606.06074v1 (accessed 15 December 2026; v1 benchmark).

Kubin, L., Bianconcini, T., de Andrade, D.C., Simoncini, M., Taccari, L. and Sambo, F. (2022) ‘Deep Crash Detection From Vehicular Sensor Data With Multimodal Self-Supervision’, IEEE Transactions on Intelligent Transportation Systems, Vol. 23, No. 8, pp. 12480–12489, doi:10.1109/TITS.2021.3114816.

Lee, J., Badescu, A.L. and Lin, X.S. (2026) ‘Trigger-Blind Collision Identification from Routine Vehicle Telematics Using Kinematic and Post-Trip Evidence’, arXiv:2612.10073, preprint available at https://arxiv.org/abs/2612.10073 (accessed 15 December 2026).

Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M. and Duchesnay, É. (2011) ‘Scikit-learn: Machine Learning in Python’, Journal of Machine Learning Research, Vol. 12, pp. 2825–2830, https://www.jmlr.org/papers/v12/pedregosa11a.html.

Rodegast, P., Maier, S., Kneifl, J. and Fehr, J. (2024) ‘On using machine learning algorithms for motorcycle collision detection’, Discover Applied Sciences, Vol. 6, article 326, doi:10.1007/s42452-024-06014-w.

Saito, T. and Rehmsmeier, M. (2015) ‘The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets’, PLoS ONE, Vol. 10, No. 3, e0118432, doi:10.1371/journal.pone.0118432.

Simoncini, M., de Andrade, D.C., Taccari, L., Salti, S., Kubin, L., Schoen, F. and Sambo, F. (2022) ‘Unsafe Maneuver Classification From Dashcam Video and GPS/IMU Sensors Using Spatio-Temporal Attention Selector’, IEEE Transactions on Intelligent Transportation Systems, Vol. 23, No. 9, pp. 15605–15615, doi:10.1109/TITS.2022.3142672.

VZC Research Chapter (2026) VZCrash dataset, https://huggingface.co/datasets/vzc-research-chapter/VZCrash (accessed 15 December 2026; revision specified above).

Zhan, Y., Yang, R., You, J., Huang, M., Liu, W. and Liu, X. (2025) ‘A systematic literature review on incomplete multimodal learning: techniques and challenges’, Systems Science & Control Engineering, Vol. 13, No. 1, article 2467083, doi:10.1080/21642583.2025.2467083.
