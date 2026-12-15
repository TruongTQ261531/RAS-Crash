# CODEX-01 · SynSHRP2 paired development pilot

**2026-12-16 · NO-GO for investment in the proposed RAS-CV router on this evidence.** SynSHRP2 V3 supported a genuine paired development experiment. The tested synthetic end frame gave no material improvement over the sensor baseline. At 38 of 41 crashes detected, the sensor model raised 42 false alarms among 213 near-crashes, equal-weight fusion raised 59 and confidence routing raised 54. This result applies to retrospective confirmation of selected ego events using the published event labels and endpoint. Other encoders, windows and real cameras remain open questions.

Branch `research/sensor-vision` from `38658699a8ba2cbfd81e6577e82e65aa4c05d174`. [CHAT-01](../CHAT_01_SENSOR_VISION_FEASIBILITY_20261215.md) · [Acquisition receipt](receipt.json) · [Audit and model outputs](results.json)

## Release and data use

Shi, Liang, Boyu Jiang, Zhenyuan Yuan, Feng Guo and Miguel Perez (2025), *SynSHRP2: A Synthetic Multimodal Benchmark for Driving Safety Critical Events Derived from Real-World Driving Data*, VTTI, V3. The DOI uses the digit **1** in VTT1. The VTTI version API identified dataset 5758, version record 686, released 2026-05-15 14:08:45 UTC. All ten files were listed as unrestricted. The dataset's custom terms explicitly specify CC BY 4.0. This analysis selects events, computes features, resizes images and publishes aggregated derivative results with attribution. The repository contains code, checksums and aggregate outputs only. [VTTI dataset](https://doi.org/10.15787/VTT1/FOZRSM) · [Version API](https://dataverse.vtti.vt.edu/api/datasets/:persistentId/versions/3.0?persistentId=doi:10.15787/VTT1/FOZRSM) · [DataCite](https://api.datacite.org/dois/10.15787/vtt1/fozrsm) · [License](https://creativecommons.org/licenses/by/4.0/)

| VTTI files | Content and verification |
| --- | --- |
| 5784 | Original event CSV, 758,374 bytes. Its MD5 matches the release. The exported TAB representation has a different byte stream. The original CSV supplies the analysis labels. |
| 5807 | Revised dictionary, 76,154 bytes. MD5 matches. |
| 5792 | Kinematics ZIP, 34,386,060 bytes. Its directory lists 6,530 JSON event IDs. |
| 5785–5791 | Seven contiguous parts of a ZIP64 archive totaling 6,415,909,512 bytes. Its directory identifies 6,531 End JPEG IDs, of which 6,530 match a sensor ID. It lists 6,530 Impact, 6,530 Prior, 6,530 Start and 5,693 Reaction images. |

The V3 description reports 1,340 crashes and 5,191 near-crashes, matching the ICCVW paper. The landing page reports 6,531 observations and 10 columns. The arXiv counts of 1,874 and 6,924 refer to an earlier description. Class counts outside development were not recomputed. The index intersection bounds available paired IDs before checking complete signals, valid labels and decoded frames. The public CSV and ZIP directories are shared release-level resources. No predefined split file was identified. Development selection used archive positions before evaluating labels. No final test was designated, opened for evaluation or used to tune a model. The remaining events require a prospective split before confirmatory use. [ICCVW paper §§3–5](https://openaccess.thecvf.com/content/ICCV2025W/WDFM-AD/papers/Shi_SynSHRP2_A_Synthetic_Multimodal_Benchmark_for_Driving_Safety-critical_Events_Derived_ICCVW_2025_paper.pdf) · [Preprint](https://arxiv.org/abs/2505.06276) · [V3 dictionary](https://dataverse.vtti.vt.edu/api/access/datafile/5807)

## Pairing, provenance and leakage

- Eight contiguous blocks of 32 End entries start at zero-based positions floor(b × 6531 / 8), b = 0…7. This systematic convenience sample limits transfer and may reflect archive ordering. The 42 payload ranges total 247,374,558 bytes excluding indexes, CSV, dictionary and model. Ranges include intervening compressed members. Only selected End images and corresponding sensor JSONs were read from the ZIPs, with CRC checks on all 256 pairs. SHA-256 receipts cover each range and the two directories. Full ZIP checksums are publisher values, unverified by whole-archive transfer.
- All 256 IDs matched a unique selected CSV label, JSON and End image. The original SHRP2-derived Event_type supplies 41 crashes and 215 near-crashes. Ego involvement and contact follow source coding. No independent video adjudication was performed. The paper documents interpolation-based perturbation of the original kinematics and synthetic reconstruction of front-view images. These are transformed observations.
- The dictionary assigns End.jpg to Event_end. All 256 selected signals had an exact timestamp at that endpoint, and Event_start was zero throughout. This establishes an event-relative join. Independent verification of exposure time, drift, physical impact, and original trip clocks is unavailable. The directory uses JPEG despite the catalog's PNG description. The dictionary describes impact markers as crash-specific, yet all 215 sampled near-crashes also had numeric Impact and an Impact.jpg entry. Its meaning for near-crashes remains unresolved.
- The generator uses the synthesized impact frame to condition other frames through IP-Adapter. Even earlier images can contain later scene information. Use one End frame with the 50 samples in (Event_end − 5 s, Event_end], and acknowledge the annotated endpoint oracle. Only the four signal channels and RGB pixels enter models. IDs, text, frame presence, timestamps, duration, annotation attributes and driver controls are excluded from predictors. A post-hoc screen using JPEG byte length as the score gave AUROC 0.460. This weak single cue cannot rule out synthesis artifacts or outcome-conditioned scene content. No anticipation or real-camera conclusion follows.
- Of 256 full traces, 255 had regular 100 ms increments (10 Hz). One near-crash had 763 repeated timestamps and failed the window grid. Among 12,750 regular-window rows, each acceleration axis (g) and speed (km/h) lacked 50 values, all in one further near-crash. That window was excluded. All four methods use the same 254 complete cases, with zero partial speed imputations. Each decoded image was 1920 × 1080.
- Exact sensor-window and JPEG digest comparisons found zero duplicate pairs. No pair met the 64-bit horizontal difference hash distance cutoff of four. Similar scenes and repeat drivers can escape these checks. No reliable trip, driver or vehicle grouping key was established. The eight archive blocks are proxies with unknown independence. The four evaluation folds had 10, 3, 12 and 16 crashes. Generalization across independent vehicles or trips remains unverified.

## Development comparison

Each outer fold reserves blocks b mod 4 equal to the fold index. Within its training partition, three inner held-block predictions set thresholds and the confidence band. Choose the highest score cutoff reaching at least 90% crash recall among inner out-of-fold scores, using ≥ for alarms. Refit on outer training and evaluate on the reserved development blocks. Scores are pooled across outer folds. The small positive counts make thresholds unstable.

- Sensor uses a fixed-seed 300-tree random forest on 40 statistics of longitudinal, lateral and vertical acceleration and speed. Vision uses frozen MobileNetV3-Small ImageNet logits and a standardized logistic head. Only the logistic head and forest are fitted. The backbone is fixed and no neural training or seed selection was performed.
- Late fusion averages the two scores. The selective rule invokes the same average when the sensor score is within the inner median absolute distance from the sensor alarm boundary. Else it uses the sensor score. The selective decision threshold is learned separately. All images were encoded once for comparison. Invocations measure the simulated routing policy.
- Post-hoc scale check fits separate sigmoid calibrators on inner out-of-fold scores of each modality and repeats averaging. It uses the same development cases. The diagnostic can reveal sensitivity to calibration but has no independent confirmation.

| Method | AP | AUROC | Brier ↓ | Crash recall | Near-crash FPR ↓ | Vision calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sensor | 0.8141 | 0.9529 | 0.0633 | 38/41 | 42/213 (19.72%) | 0 |
| Vision | 0.2545 | 0.6146 | 0.1327 | 37/41 | 169/213 (79.34%) | 254 |
| Late | 0.8152 | 0.9348 | 0.0855 | 38/41 | 59/213 (27.70%) | 254 |
| Selective | 0.8079 | 0.9456 | 0.0645 | 38/41 | 54/213 (25.35%) | 104 |
| Calibrated sensor | 0.7418 | 0.9405 | 0.0649 | 38/41 | 42/213 (19.72%) | 0 |
| Calibrated late | 0.7313 | 0.9127 | 0.0800 | 38/41 | 60/213 (28.17%) | 254 |

**Conditional visual utility.** On the 104 routed cases, including six crashes, late fusion corrected two sensor errors and introduced 14. It left the number of detected crashes unchanged. Routed AP increased by 0.0120 while Brier worsened by 0.00283. The observed changes include separately fitted thresholds. Across all cases, late fusion added 17 false alarms and selective fusion added 12. Late fusion increased false positives in every outer fold. The 59.1% reduction in modeled calls versus always-on fusion does not establish an advantage over the sensor baseline. Calibration also left 18 extra false alarms at equal recall.

Pooled late-minus-sensor AP was +0.0011. The 2.5th and 97.5th percentiles from 2,000 paired archive-block resamples of fixed predictions were −0.0220 and +0.0596. The corresponding selective interval was −0.0186 to −0.0016. These describe sensitivity to block composition. They omit refitting uncertainty and the blocks lack verified independence. Timing in results.json covers individual JPEG decode, hash/resizing, preprocessing and backbone inference on one hosted CPU thread. It excludes acquisition, storage I/O, classifier and full pipeline costs.

## Decision and handoff

The candidate failed the proposed ≥10% relative false-positive reduction and ≥0.02 AP gain against sensor-only. The paired pilot was executable, so the fallback condition for DeepAccident and CarlAnomaly did not arise. Stop architecture investment for this configuration. Preserve the crash-confirmation direction. Any future confirmation needs a defensible group split and evidence that visual gains survive the synthetic-generation and endpoint confounds. This sample supports no claim of state-of-the-art performance, independent replication, continuous false alarms per hour, phone latency or emergency response. The 1.x study and its test results remain separate.

## Reproduction

Run on a free Linux CPU host with Python 3.12, curl, libseccomp.so.2 and sparse file support. From this directory use a fresh private work area outside Git. The fetch step obtains the public data ranges and frozen model. The offline launcher denies socket creation and outbound connections before loading the analysis. OpenCV DNN runs the model with input shape fixed to 1 × 3 × 224 × 224. Two runs reproduced all non-timing outputs exactly in the same environment. Other library builds can differ numerically.

```bash
source_dir="$PWD"
work_dir=$(mktemp -d)
cp fetch.py pilot.py offline.py verify.py requirements.txt "$work_dir/"
cd "$work_dir"
python -m pip install -r requirements.txt
python fetch.py
cmp receipt.json "$source_dir/receipt.json"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python offline.py
python verify.py "$source_dir/results.json"
```

The ONNX conversion identifies the Apache-2.0 timm base model and has no separate license field in the checked model metadata. Model weights are fetched from the pinned public revision and excluded from Git. [Base model](https://huggingface.co/timm/mobilenetv3_small_100.lamb_in1k) · [Conversion](https://huggingface.co/onnx-community/mobilenetv3_small_100.lamb_in1k/tree/b1a19675d33130739e56503b5bfd6534a0f9e01d) · [OpenCV license](https://opencv.org/license/)
