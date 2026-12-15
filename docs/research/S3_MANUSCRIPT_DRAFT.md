# Lightweight Multisensor Vehicle Crash Classification under Virtual Sensor Degradation: An Empirical Study on VZCrash

Working manuscript, 2026-12-15. Author names, affiliations, declarations and target formatting are intentionally not invented. Not submitted.

## Abstract
Reliable classification of triggered vehicle events requires distinguishing crashes from near misses and other high-acceleration events. This study evaluates compact statistical feature classifiers using acceleration, angular velocity and GPS-derived speed on the VZCrash benchmark. We compare a physical peak-acceleration rule, logistic regression and histogram gradient boosting, with modality ablations and training-time virtual sensor degradation. All 189,303 released events are used through the official training, validation and test partitions. Model configurations and thresholds are fixed using validation before a single final test evaluation. On 24,174 test events, clean-trained multisensor boosting attains 97.423% average precision (AP), compared with 96.422% for acceleration-only boosting and 89.622% for the physical rule. The preselected degradation-augmented multisensor model attains 97.279% clean AP and 96.928% mean AP across four virtual stress conditions, compared with 96.588% for its clean-trained counterpart. Under component-wise ±2g clipping, its recall is 85.193% versus 80.550%, with false-positive rates of 1.057% and 0.857%, respectively. The augmented model has an estimated serialized size of 292,554 bytes. These results characterize the tradeoffs of inexpensive feature-based classifiers rather than demonstrating universal robustness or a new state-of-the-art algorithm. The study concerns classification of recorded, triggered events, not continuous crash monitoring, physical smartphone performance or alarm latency.

Keywords: vehicle crash classification; inertial sensing; sensor fusion; sensor degradation; histogram gradient boosting; VZCrash.

## 1. Introduction
Vehicle telemetry can support recognition of potentially serious traffic events. Large acceleration peaks are useful but do not by themselves distinguish a crash from a road disturbance, evasive maneuver or other high-amplitude event. Combining kinematic measurements can add context, but the availability and dynamic range of these measurements may vary. Compact models are of interest where computational cost constrains the detector.

VZCrash [1] provides a large benchmark of reviewed vehicle events. Its first public paper version evaluates acceleration-based detectors and provides gyroscope and GPS-derived speed as additional streams. Earlier work by Kubin et al. [2] already combines these three streams with deep self-supervised learning and augmentation. Thus neither multisensor crash detection nor augmentation is new. The present study addresses a narrower empirical question: what incremental benefit do extra streams and simple degradation augmentation provide for compact supervised classifiers on the released VZCrash partitions, and what limitations remain when an observation is removed or clipped?

RQ1: How do compact classifiers and modality ablations compare on clean records?
RQ2: How does degradation augmentation change ranking and operating-point behavior under fixed virtual sensor conditions?
RQ3: What computational and model-size tradeoffs are observable in the hosted CPU experiment?

Contributions are a controlled within-benchmark comparison across modalities, a paired-condition stress evaluation with fixed validation-selected thresholds, and a measured compact-model tradeoff including unfavorable outcomes. No algorithmic novelty, smartphone deployment, or first-ever fusion claim is made.

## 2. Related work
Bianconcini et al. [1] establish the benchmark and evaluate a horizontal acceleration peak baseline alongside neural architectures. Their v1 reports AP of 89.62% for the physical rule and 97.56% for CNN-RNN. The v1 text explicitly limits its principal benchmark to acceleration, creating a useful comparison point for an empirical study of additional channels. The later arXiv revision is listed but its full text could not be retrieved during this drafting pass; verify its benchmark scope before submission. Kubin et al. [2] already integrate inertial and speed information using a neural pipeline and augmentation; this work instead studies small feature-based classifiers, paired virtual sensor perturbations and an explicit operating-point analysis on the released benchmark. Prior simulation work by Rodegast et al. [3] focuses on rapid motorcycle collision detection in a different application and identifies realistic sensing and hardware limitations as future work. None of these distinctions establishes exclusive novelty. Published neural results are contextual references, not our reimplementation or matched compute comparisons.

## 3. Data and methods
### 3.1 Data and partitioning
The official VZCrash release [4], revision 42e1482d005c0e545379d6cfa4939486c9fe4249, is used under CC BY-NC 4.0 for noncommercial research. It comprises triggered recordings from vehicle-installed devices; the source paper reports expert review and a vehicle-disjoint partition. Our pipeline checks event IDs for duplicates and cross-partition overlap (none reported), not independent vehicle identifiers. Crash labels (0) are positive; near misses (1) and other driving events (2) are negative. The usual record duration is 16 seconds; actual sample counts vary, and the entire available record is summarized without asserting a fixed contact time. Sensors are acceleration in g and angular rate in degrees/s at nominal 100 Hz and GPS-derived speed in km/h at nominal 1 Hz. No location coordinates, video or IDs are used as model features.

| Partition | Total | Crash | Near miss | Other driving |
|---|---:|---:|---:|---:|
| Training | 137954 | 22603 | 20802 | 94549 |
| Validation | 27175 | 4255 | 4246 | 18674 |
| Test | 24174 | 4221 | 3633 | 16320 |
| Total | 189303 | 31079 | 28681 | 129543 |

Note: observed crash-label total is 31,079, not the 31,090 reported in the source paper. The 11-event discrepancy is not explained by available aggregate evidence; use observed counts throughout, do not silently reconcile. Test prevalence is 17.46%; this curated event distribution is not road crash incidence.

### 3.2 Features and classifiers
For a scalar series, compute maximum absolute value, RMS, 95th percentile of absolute value, signed mean, standard deviation and an all-missing indicator from finite samples. For acceleration, apply this summary to horizontal norm, three-axis norm, magnitude of adjacent-sample first differences scaled by nominal 100 Hz, and each axis (36 features). Angular velocity contributes 24 features (norm and three axes). Speed contributes 13 features (speed and first differences summarized plus last-minus-first speed if valid). Total dimensionality is 73; ablations use 36, 60 or 49 features. Negative speed values are treated as missing. Timing assumptions are nominal, not individually verified timestamp spacing. The physical score is the maximum horizontal acceleration norm; missing acceleration receives a fallback score of -1. Logistic regression uses training-median imputation, standard scaling and C=1, with max_iter=500. Histogram gradient boosting uses at most 100 iterations, 15 leaves, L2 penalty 1 and disabled early stopping; random seed 2026. Remaining library defaults apply. All models use the official training partition only.

### 3.3 Virtual stress and augmentation
Five conditions are clean, component-wise acceleration clipping at ±2g or ±4g, removal of the complete gyro view, and removal of the complete speed view. Clipping is applied to already recorded acceleration, not a hardware transfer model. Missing views are encoded as missing summaries and corresponding missing indicators. Augmented acceleration-only training concatenates clean and two clipped variants; augmented full fusion concatenates all five. Variants reuse labels and are not independent events. Clean comparators use only clean training features. The initial pilot ±8g produced no clipping exposure; this was replaced by ±2g before final test. On the test set, 3870/4221 crash records exceed ±2g in at least one component and 1274/4221 exceed ±4g. Among negatives the respective counts are 1391/19953 and 100/19953. No claim of real low-cost hardware validation follows.

### 3.4 Evaluation
The initial pilot used one shard each and was class-imbalanced; the final analysis uses all 11 training, three validation and two test shards. Ten learned configurations and the physical rule were evaluated on validation. The augmented fusion HistGB was selected by mean AP over the four stress conditions; the clean fusion HistGB by clean AP. All comparators and their thresholds were recorded in the frozen protocol before test. For each model, the threshold was chosen on clean validation to target at most 1% false positives, accounting conservatively for score ties. It is held fixed across test conditions, so test FPR can exceed 1%. AP is average precision, not accuracy or trapezoidal PR-AUC. Report recall, FPR, negative subgroups, counts and model size; mean stress AP is an unweighted average across four synthetic conditions, not an expected operational AP. Scores from different stress conditions refer to repeated measurements of the same events. No statistical significance or paired confidence interval is claimed from aggregate-only records.

## 4. Results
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
Clean HistGB fusion improves AP by 1.001 percentage points over acceleration-only HistGB and 7.801 points over the physical rule. At the validation-selected thresholds it detects 3720 of 4221 crashes versus 3429 for acceleration-only and 2222 for the physical rule, with 232, 214 and 187 false positives, respectively. Because realized FPR differs, these counts are not comparisons at exactly equal test FPR. Gyro-only addition and speed-only addition yield AP 97.088% and 96.985%; each improves on acceleration alone. This demonstrates incremental value on this dataset, not causal contribution or universality.

### 4.2 Robustness tradeoff
| Condition | Plain AP (%) | Augmented AP (%) | Plain recall (%) | Augmented recall (%) | Plain FPR (%) | Augmented FPR (%) |
|---|---:|---:|---:|---:|---:|---:|
| clean | 97.423 | 97.279 | 88.131 | 87.467 | 1.163 | 1.183 |
| clip2 | 96.502 | 96.996 | 80.550 | 85.193 | 0.857 | 1.057 |
| clip4 | 97.409 | 97.250 | 87.941 | 87.373 | 1.163 | 1.178 |
| no_gyro | 96.376 | 96.685 | 81.545 | 84.009 | 1.093 | 1.158 |
| no_speed | 96.065 | 96.780 | 86.946 | 84.317 | 1.639 | 1.208 |

The preselected augmented model increases mean stress AP by 0.340 percentage points relative to clean fusion but decreases clean AP by 0.144 points. At ±2g, recall increases by 4.643 points (196 additional positive classifications net), while FPR rises by 0.200 points. Missing gyro recall increases; missing speed recall decreases even though AP rises and FPR falls. At ±4g, augmentation does not improve AP. The effect is therefore not uniform. The physical rule's zero recall under ±2g is explainable directly: the fixed threshold 3.6636g exceeds the maximum clipped horizontal norm sqrt(8)g; ranking AP nevertheless remains 88.448%. This illustrates the difference between ranking and fixed-threshold robustness, not a novel mathematical result. For the primary clean test model, 3692 TP, 529 FN, 236 FP and 19717 TN are observed; 79 of 3633 near misses and 157 of 16320 other events are false alarms.

### 4.3 Computational observations
S2 validation run uses Python 3.12.16, NumPy 2.5.5, PyArrow 24.0.0 and scikit-learn 1.10.0. Full train/validation program time is 1447.08 s with peak RSS 2669868 KiB; final run time 2186.85 s with peak RSS 2534900 KiB, including data loading and feature extraction. Clean fusion logistic size estimate 3706 bytes, clean fusion HistGB 292858 bytes, augmented fusion HistGB 292554 bytes, measured by internal pickle serialization (not deployment package). Validation batch classifier time per event is approximately 0.000289 ms for logistic fusion and 0.001408/0.001440 ms for clean/augmented HistGB fusion. These are amortized batch-prediction times on the hosted CPU excluding feature extraction, acquisition, and per-event invocation overhead; they cannot establish smartphone or end-to-end latency. No matched neural model timing is available. Logistic fusion is a compact alternative with AP 95.575%, trading ranking performance for smaller serialized size. No claim of measured speedup versus CNN-RNN.

## 5. Discussion and limitations
The incremental fusion benefit and degradation-specific tradeoff motivate a compact baseline for future work on real-world sensor-based crash classification. The published v1 neural AP is numerically higher than our clean HistGB; source revision comparability and matched compute have not been independently established. The main contribution is a reproducible comparison and measured tradeoff, not a new learning algorithm. The source defines and filters triggered events; consequently recall/FPR apply only to that set. False alarms per hour and misses of crashes that never trigger collection are unmeasured. Feature summaries consume the available full event and may include future context relative to impact. The study does not address causal alert time, post-impact smartphone handling, varying phone orientation or SOS safety. Virtual clipping and complete removal are simplified perturbations, not measurements of hardware degradation, partial missingness or simultaneous failures. Dependence across vehicles and events cannot be quantified with retained aggregates; no independent vehicle-ID audit or event-level paired significance assessment is available. Results are within a single dataset, not evidence of transfer to other fleets. Source paper count differs slightly from observed label counts. Repeated test tuning was not performed.

## 6. Conclusion
Compact supervised multisensor classifiers on VZCrash attain high AP, with incremental value from both angular velocity and speed. Virtual degradation augmentation offers a modest improvement in mean stress AP but trades off clean performance and individual operating points. These empirical results support a bounded benchmark contribution for automotive safety research, not deployment certification. Future work could examine independently measured devices or additional populations, but those are outside the present study.

## Data, code and declarations
Data: VZCrash [4], access subject to its terms, CC BY-NC 4.0; raw data are not redistributed. Code, frozen configuration and aggregate results: repository TruongTQ261531/RAS-Crash, final execution commit 5e102d4d5fddd27b4f17c28a0235f0697c4dccd0 and evidence commit def330e7d2eeed70e16e5ec59ecaa188f23e2433. This study reuses existing source labels and collects no new participant data. Applicable institutional ethics status, conflicts, funding, authorship and AI-use disclosure must be verified by authors, not assumed. AI assisted code, research synthesis and manuscript drafting; authors remain accountable for verification. No invented declaration of ethics exemption.

## References (working)
[1] Bianconcini T, Piñeiro Monteagudo H, Pjetri A, Trinci T, Taccari L. VZCrash: A Large-Scale IMU Dataset of Ego-Vehicle Crashes. arXiv:2606.06074, 2026. https://arxiv.org/html/2606.06074v1 (benchmarks from v1; check latest revision before submission).
[2] Kubin L et al. Deep Crash Detection From Vehicular Sensor Data With Multimodal Self-Supervision. IEEE Transactions on Intelligent Transportation Systems. doi:10.1109/TITS.2021.3114816.
[3] Rodegast et al. On using machine learning algorithms for motorcycle collision detection. Discover Applied Sciences, 2024. doi:10.1007/s42452-024-06014-w.
[4] VZC Research Chapter. VZCrash dataset. https://huggingface.co/datasets/vzc-research-chapter/VZCrash ; revision specified above.
