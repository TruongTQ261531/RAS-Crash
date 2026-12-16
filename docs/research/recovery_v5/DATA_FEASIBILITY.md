# External paired data gate · 16 December 2026

**No external cohort cleared the gate.** [Source record](external.json) contains public source URLs, revision IDs where available, declared terms and unknown counts. [V4 evidence](../recovery_v4/DATA.md) remains in force. This review used project metadata and publications. No dataset archive, range request, restricted sample, permission request, fresh SynSHRP2 exposure, confirmation or test event was used. Unknown contact counts remain unknown.

## D1–D3 · Changes that could reopen a cohort

**SynSHRP2.** Preserve the [V3 development finding](../recovery_v3/README.md) across 100 crash and 664 near-crash examples. Sparse synthesized keyframes depend on the event outcome. Event-end alignment requires information unavailable to a streaming detector. Natural group independence remains unverified. A new classifier cannot recover the missing capture history. Reopen only with credible capture timing and independent source lineage. No repeat fusion run.

**DeepAccident.** The [official mini link](https://deepaccident.github.io/download.html) advertises 20 scenarios and 9 GB. The download page revision and code remain unchanged from the prior review. [Issue 37](https://github.com/tianqi-wang1996/DeepAccident/issues/37) remains open with zero replies. No dataset-specific grant was established. Neither link availability nor a paper license establishes authorized file access. Archive availability and membership remain untested.

The [converter](https://github.com/tianqi-wang1996/DeepAccident/blob/728e36600467cef2b9e13fee9bafef3921e57821/tools/data_converter/carla_converter.py) references speed components, ego pose and camera filename times. The [paper](https://arxiv.org/html/2304.01168v5) describes nominal 10 Hz sampling. The full split is reported as 483/104/104 train/validation/test scenarios. This does not establish mini split membership, gap-free 100 ms front frames, ego contact time, units, pose conventions, matched noncontacts or independent scenario/town groups. Differentiated speed would be a kinematic proxy. Collision-triggered termination could expose the target through length or padding, and other actors can collide. Any future authorized inspection must verify ego identity and a shared observable horizon before fitting.

**CarlAnomaly.** The [format](https://www.carlanomaly.de/format/) specifies CC BY 4.0 for data, synchronized 10 Hz front RGB and IMU, acceleration in m/s² and angular velocity in rad/s under the unusual `longitude_x/y/z` fields. Collision rows carry frame, both actor IDs and normal impulse components/norm. Multiple rows can share a tick. They would require ego filtering and aggregation of repeated contact into episodes. A 100 ms frame index cannot establish finer within-frame timing.

The [dataset](https://www.carlanomaly.de/dataset/) spans six towns and reuses roads. The 101 nominally normal training scenarios lack a verified ego-contact and hard-negative inventory. The 107 normal and 520 anomalous test scenarios stay sealed. Anomaly status cannot define a contact. No new compact inventory was found in the [download options](https://www.carlanomaly.de/download/) or [devkit](https://github.com/carlanomaly/devkit). The listed 137 GB base training archive exceeds the prior 20 GB workspace budget. No repeat of the rejected range approach. Reopen with a publisher-supplied training event inventory and an authorized feasible subset. Keep route relatives together and verify independent town support first.

## D4 · Physical evidence and boundaries

| Published observation | Consequence for the [development protocol](protocol.md) |
|---|---|
| [Naturalistic braking study](https://pubmed.ncbi.nlm.nih.gov/21243109/) used longitudinal acceleration ≤ −0.45 g among 42 novice teenage drivers. A [related study](https://pmc.ncbi.nlm.nih.gov/articles/PMC5610634/) used lateral maneuver triggers around 0.5 g. | The braking magnitude is 4.413 m/s² rounded using 9.80665 m/s² per g. A hard negative also requires independent absence of contact. These trigger levels cannot diagnose collision or establish fleet prevalence. |
| [FHWA traffic calming ePrimer §3.10](https://highways.dot.gov/safety/speed-management/traffic-calming-eprimer/module-3-part-2) describes typical 3 inch high, 12 foot long speed humps. | A 0.0762 m by 3.6576 m road feature takes 0.366 s to traverse at 10 m/s. A body response depends on suspension, speed and mounting. Geometry alone cannot validate a simulated shock waveform. |
| [VZCrash abstract](https://arxiv.org/abs/2606.06074) reports 100 Hz inertial signals and 1 Hz GPS. A [road anomaly experiment](https://pmc.ncbi.nlm.nih.gov/articles/PMC11679031/) reports 50 Hz vertical-axis acquisition with a ±2 g accelerometer. | Keep full-rate results and separately test restricted bandwidth and dynamic range. At 100 and 50 Hz, samples are 10 and 20 ms apart. A short impulse can be attenuated or missed depending on phase and filtering. Clipping loses peak magnitude. A 10 Hz camera also has only one exposure per 100 ms. |

No sensor traces were imported or paired with unrelated footage. These operating points motivate diagnostics. They provide no device validation, transfer result or evidence of population rates. Confirm independently that weak contacts and visually informative noncontacts occur in any generated domain.

## D5 · New targeted CARLA release checks

Screened public cards for front camera evidence, ego motion, documented contact target, comparable hard negatives, groups, terms and feasible access. An early decisive failure ends that release's screen. Card claims remain unverified at observation level.

| Release | Evidence | Blocking condition |
|---|---|---|
| [CARLA Collision Video, Pose Pairs and Scene Captions](https://huggingface.co/datasets/xlu11/carla_collision) | CC BY 4.0 declaration, 16 Hz video and poses. Training lists 2,073 first-collision and 1,550 preceding windows. | Requires personal information sharing. All sources are collision-conditioned. Preceding windows do not prove independent noncontact encounters. Constructed poses must be excluded from physical measurement. |
| [CARLA autopilot multimodal](https://huggingface.co/datasets/immanuelpeter/carla-autopilot-multimodal-dataset) | MIT declaration, synchronized front camera, timestamp, run, map and velocity fields, 30 reported runs. | Text mentions a collision sensor, yet the 34 declared features lack a verified collision label. The file listing yielded no clear event log. Inferring labels from the same velocity used for prediction would be circular. |
| [CaScenes](https://huggingface.co/datasets/Zixia3/CaScenes) | CC BY 4.0 declaration, synchronized cameras, IMU, pose and GNSS. 66 training segments across three weather conditions in Town01. | Perception annotations and calibration do not establish contact events or matched negatives. No cross-town support. |
| [SAFER](https://huggingface.co/datasets/ys-qu/safer_dataset) | CC BY-NC 4.0 declaration, 10 Hz state vectors, four towns and episode records. | The published safety flag combines physical contact and projected overlap. No independently verified front RGB pairing or distinct contact target. Long episodes can span files. |

None supplies a verified usable event cohort under present constraints. New documentation of an eligible paired event inventory would change that decision. Continue D6 independently. Any solver-domain result is simulation evidence only.
