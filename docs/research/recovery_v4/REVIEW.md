# R4-03 and R4-08 • Evidence review

Internal assessment only. The reduced V4 novelty target of 6.0 supersedes the review branch's 6.5. No other threshold changed. Reuse the [CHAT-02–05 matrix](https://github.com/TruongTQ261531/RAS-Crash/blob/53a071d56236cf2080828758d991aab42dd25fe0/docs/research/CHAT_02_05_SCIENTIFIC_RECOVERY_20261216.md) and [CHAT-06 review](https://github.com/TruongTQ261531/RAS-Crash/blob/5c313c0eb5414b66a9ffce17441f3127d375127c/docs/research/CHAT_06_INDEPENDENT_ACCEPTANCE_RECOVERY_20261216.md). New question tested here is whether coincidence of local motion changes with ego deceleration can correct contact decisions across held maneuver families. No standalone claim for flow, alignment, fusion, feature products, selective inference or deployment.

## Targeted overlap update

| Work | Task, evidence and modalities | Algorithm, time, reliability | Evaluation and deployment | Overlap and remaining distinction |
|---|---|---|---|---|
| [Shi et al., DuST, CVPRW 2024](https://doi.org/10.1109/CVPRW63382.2024.00456) | SHRP2 frontal video and acceleration, crash, tire strike, near-crash and normal | Optical flow, dual Swin encoders, staged slow fusion. Missing-input safety not established here. | Compared fusion strategies and class performance. No comparable prepared-event CPU latency verified. | Direct task and staged fusion overlap. R4 tests a binary solver contact outcome, explicit lag terms and matched hard braking. Our staged temporal conv adaptation is not an exact reproduction. |
| [CVIL, Transportation Research C, 2026](https://doi.org/10.1016/j.trc.2026.106099) | Localization within accident-containing dashcam sequences | Training-free motion oscillation, spatial-scale filtering and 3D distance scoring to locate the event and vehicle | Localization evidence. Exact cohort and deployment timing insufficiently verified from accessible abstract. | Partial. Motion discontinuities precede R4. Does not establish binary incremental benefit over telemetry on no-contact events. |
| [Wang et al., CMIF-VIO, RA-L 2025](https://doi.org/10.1109/LRA.2024.3511374) | Image and IMU sequences for pose | Separate low-complexity backbones and cross-modal interaction | Odometry accuracy and runtime discussed. Dataset and corruption specifics insufficiently verified here. | Complementary. Interaction is established, output and contact task differ. |
| [Yang et al., Sensors 2026](https://doi.org/10.3390/s26185849) | Self-recorded indoor and outdoor stereo/IMU sequences, industrial odometry | Hardware sync, exposure midpoint, motion and exposure aware feature tracking with VINS-Fusion | Single platform and external ground truth. Embedded profiling left open. | Partial timing and reliability overlap. R4's exact tick simulation cannot show physical exposure compensation. |
| [US20260087858A1](https://patents.google.com/patent/US20260087858A1/en) | Vehicle sensor candidates plus dashcam review | Vehicle candidate detection and predictive confirmation using footage | System disclosure. No controlled cohort, missing-stream guarantee or comparable latency established. | Direct application overlap. R4 always processes valid pairs. No new generic verification workflow or patent clearance claim. |
| [COVA-MTL](https://doi.org/10.3390/math14244606) | AIDE driving tasks | Pre-encoder benefit estimation, availability-aware student, missing modality | Model savings differ from measured full pipeline cost per previous review | Distinct routing objective. No conditional acquisition claim here. |
| [Multimodal Residual Optimization](https://pmc.ncbi.nlm.nih.gov/articles/PMC12665182/) and [interaction decomposition](https://papers.neurips.cc/paper_files/paper/2023/hash/575286a73f238b6516ce0467d67eadb2-Abstract-Conference.html) | General multimodal prediction and interaction analysis | Residual corrections and information decomposition already established | No matched contact benchmark or CPU deployment inferred from those studies | Partial conceptual overlap. Our within-label permutations and lag ablations do not identify causal synergy or constitute a new decomposition. |

The prior review's SynSHRP2, VZCrash, RAML, unimodal bias, modality competition, sample valuation and cascade exclusions remain in force. No new routing, residual optimizer or corruption-learning novelty is claimed. No comparison with unmatched paper scores.

## Rubric ledger

These conservative scores describe current project evidence. They are not probabilities or independent acceptance.

| Dimension in V4 order | Weights | Scores | Grounds |
|---|---|---|---|
| Novelty | 20/25/20/15/20 | 5/4/4/3/5 | Relevant question, incremental lag feature, substantial DuST and motion overlap above, [paired failure](fusion.json), [functional research replay](MODEL.md). Weighted 4.25. |
| Generalization | 25/20/15/15/15/10 | 5/4/4/5/6/4 | [Related variants grouped](manifest.json) but one template, [worst held recall](fusion.json) below criterion, [sensor failures and camera stress](robustness.json), [safe score retention with zero confirmations](missing.json), no external paired cohort despite deterministic reproduction. Weighted 4.70. |
| Engineering | 25/25/20/15/15 | 7/8/7/7/8 | [Offline CLI](replay.py), [timed replay](benchmark.json), finite stress and deadline tests, [research-only packaging](MODEL.md), [checks](check.py) and same-host rebuild. Weighted 7.40. No final accepted model, independent machine or production integration. |

**P0** • The required matched-recall FPR reduction is undefined against the zero-FP baseline. Three false alarms introduced. Ranking and noise behavior prevent a credible complementary-vision claim. No publication-grade independent cohort. Closed to escalation.

**P1** • Synthetic dynamics underrepresent actual traffic disturbances and crash deformation. Low sample rate and clipping hurt recall. Scenario families share physics, camera geometry and procedures. The primary family bootstrap is descriptive. Timing controls were mixed. No sensor-independent external transfer or independent acceptance. No final integration.

**P2** • Camera-stress testing uses estimator outputs before the deployment tracking guard. Solver tick timing is idealized. One-host RSS and timing cannot establish mobile, sustained-load or field performance.

**P3** • Additional platform profiling and distillation are low priority until the data and effect blockers change. Preserve all negative results.
