# CODEX-01.1–01.4 recovery decision • 2026-12-16

**NO-GO for advancing Sensor + Computer Vision crash confirmation on this evidence.** Correct event pairing did not consistently outperform shuffled images or a strong sensor-only model. Keep the research question open. No final architecture, test result, pre-impact anticipation, mobile deployment or emergency-response claim.

[Master V3](https://github.com/TruongTQ261531/RAS-Crash/blob/53a071d56236cf2080828758d991aab42dd25fe0/docs/research/RAS_CRASH_2_CONTINUOUS_RECOVERY_V3_20261216.md) · [Design](protocol.md) · [CPU replay](ENGINEERING.md) · [Commands and provenance](RUN.md) · [Prior review](https://github.com/TruongTQ261531/RAS-Crash/blob/53a071d56236cf2080828758d991aab42dd25fe0/docs/research/CHAT_02_05_SCIENTIFIC_RECOVERY_20261216.md)

## Eligibility, exposure and leakage

* The [split](split.json) was fixed before [77 additional development ranges](extended_ranges.json), 522,088,320 bytes. SHA-256 of the two files, respectively, is f0a51cbef184fa1172ba1be3752bb9a0f49b20ca64ad25de799783eab37e575c and 2a162c9ef4f020087a1d070247853acfdaaf4fda4776ef4b117bea954604f8fb. The original receipt, existing sparse bytes and extended bytes verified. Of 6,531 End IDs, the pilot index matched 6,530 with signals. The ID allocation of 4,576 development, 976 confirmation and 979 test therefore gives reservations, not usable counts. All prior 256 exposed events are development. No reserved event payload, evaluation or label analysis. Public ZIP indexes and the original CSV are shared release files. CSV rows are filtered by selected ID before using labels.
* [Audit](audit.json) found 768 unique matched development events. One had an invalid clock window and three more lacked required channels. All four exclusions were near-crashes. Coverage 764/768, 100 crashes and 664 near-crashes retained. Every retained input has 50 samples at 100 ms ending at the published Event_end and four keyframes. Labels denote published ego events. This is a case comparison with near-crashes, with no basis for false alarms per driving hour.
* 3,790 available JPEGs across five roles were CRC-read, hashed and compared. No cross-event byte-identical frame or exact/rounded full trace hit, no aligned near-window hit under the stated tolerances. The 64-bit image difference hash screen at distance ≤4 gave 24 cross-event frame hits, 750 event components and 16 cross-block event pairs. Purged 11, 12, 13 and 9 training rows across outer folds respectively, plus inner purges. These are similarity flags. They can both miss true duplicates and over-group unrelated scenes. The script-generated partition labels and block positions carry no identity evidence.
* Reaction was present for 56/100 crashes and 662/668 near-crashes before filtering. The availability-only diagnostic AP was .4383, above every eligible image-only head. It is excluded from prediction. End brightness/contrast/focus/JPEG-size diagnostic AP .0958. Only intensity, contrast and focus enter quality interactions. No file names, byte count, timestamps or missing-frame flags enter a candidate. The synthetic scene generation uses outcome information, including Impact in End generation per the [pilot audit](../CODEX_01_SENSOR_VISION_20261216/README.md). Its removal cannot be certified by shuffling. The RF prefix diagnostic ends at the maximum horizontal acceleration among complete windows through Event_end. It still needs that oracle bound and can differ in observation time. It is neither a causal trigger nor a matched end-window comparator.

## Training ledger

Each outer fold holds two blocks. All methods use identical IDs and labels on each scale. Inner folds select regularization and primary models by pooled AP. Fit fusion to cross-fitted base predictions, choose operating thresholds on training-side predictions only and score the outer fold once per recipe. Fusion thresholds use fitted meta-head scores on those cross-fitted inputs, so there is potential calibration optimism. No retuning to force observed recall equality. All follow-ups remain exploratory. The JSONs include precision, F1, AUROC, AP, Brier, ten-bin ECE, recall, FPR, loss, operating thresholds and class-specific changes.

| Development scale | Inner-selected sensor, AP / TP / FP | Additive | Asymmetric quality residual |
|---|---|---|---|
| [254 usable, 41 crash](results32.json) | .8452 / 38 / 31 | .7661 / 38 / 34 | .8161 / 38 / 32 |
| [508 usable, 72 crash](results64.json) | .7796 / 66 / 69 | .7816 / 67 / 66 | .7643 / 67 / 59 |
| [764 usable, 100 crash](results96.json) | .8220 / 89 / 121 | .8183 / 91 / 117 | .8104 / 88 / 101 |

The intermediate point gain did not survive expansion. In the primary comparison 23 near-crash alarms were corrected and 3 introduced, while one missed crash was recovered and two new misses introduced. The 16.5% relative FPR reduction cost recall, leaving only 88%. Offset without interaction gave 90/119 and adding the interaction alone 91/121. The original pilot's distinct preprocessing and splits remain historical.

1. **Representation.** The MobileNetV3 End factorial AP was .1958 crop logits, .1921 crop hidden, .1631 letterbox logits and .1575 letterbox hidden. All four used identical reduced JPEG decode, normalization, weights and head grid. No evidence that the original crop or logits alone caused failure. Start, Prior, Impact, End, four-frame mean, adjacent differences and mean plus ordered contrasts were tested without Reaction. MobileNet mean reached .2169. DINOv2-Small concatenated final CLS and mean patch features, reaching .1940 for mean and .1755 for End. This motivated learning temporal weights.
2. **Sensor strength.** Horizontal peak AP .4573, RF .8386, XGB .7626, engineered dynamics XGB .8347, compact temporal CNN .8612. RF won three inner selections and dynamics one. A selected sensor alone missed the recall target, so the stronger observed CNN also had to be challenged. The CNN is a bounded temporal representative on 50 steps. No 1D Swin equivalence or full comparator claim.
3. **Temporal recovery.** [Three seeds](challenge.json) 1567–1569 yielded CNN AP .8612, .8900, .8642. Learned temporal heads apply a shared projection, frame attention and End minus Start contrast to frozen features. MobileNet and DINO temporal ensembles reached .2095 and .2203. Backbones stayed frozen. There are only 47 training crashes before any purging in the most crash-heavy held fold and no consistent pairing benefit. These results do not justify backbone tuning or distillation. The CNN probability mean is a post-diagnostic challenge, separate from the primary inner selector.
4. **Local evidence.** [Spatial test](spatial.json) examined central MobileNet activation regions and cosine changes between sparse keyframes to test loss of localized cues in global pooling. Image AP .2266. No optical-flow interpretation. At identical recall the additive and quality models worsened FP counts.
5. **Recalibration.** [Control](calibration.json) held CNN logit spline calibration fixed as a model family. Adding both learned temporal scores, then allowing confidence interactions, raised FP from 73 to 91 and 89 at the same TP. All consume vision on every valid event. No routing advantage established.

| Strong challenge on 764 events | AP | TP / 100 | FP / 664 |
|---|---:|---:|---:|
| Three-seed CNN | .8873 | 94 | 73 |
| CNN + temporal DINO additive | .8850 | 94 | 72 |
| CNN + temporal DINO quality | .8871 | 95 | 78 |
| CNN + temporal MobileNet additive | .8846 | 94 | 74 |
| CNN + localized additive | .8777 | 94 | 79 |
| CNN + localized quality | .8803 | 94 | 81 |

The same-recall target was **at most 65 FP**. The DINO additive correction removed four and introduced three, with no crash changes. Relative reduction 1.37%, AP change −.00230. [Paired block sensitivity](diagnostics.json) over 1,000 resamples gave a 2.5–97.5 percentile range of −9.52% to +14.58% relative reduction, ΔAP −.0070 to +.0064 and recall .884–.983 for both. These are descriptive, with correlated folds and unverified independence. They do not support a significant effect. The quality correction recovered one crash at five extra net FP.

**Counterexamples retained.** Three secondary point gates in challenge.json were true against their own comparators. Equal CNN/RF/dynamics pooling with MobileNet mean additive cut FP 82→68 at 92 TP but lost .0090 AP and two TP versus the three-seed CNN. At training recall target .95 the pooled mean quality correction cut 123→102 at 96 TP, and CNN plus MobileNet quality cut 338→266 at 98 TP. Both lost AP. The latter reduction range crosses zero. No independent material FPR evidence, strongest-baseline victory and demonstrated pairing advantage coincide. Suffix 95 changes the training target only. No test results were consulted.

## Paired falsification and generalization

[Controls](challenge.json) encode label-only as 0 and label plus sensor stratum as 1. The four real-minus-deranged entries are AP, log loss, FPR and recall. The primary JSON uses named entries. Within each outer fold all counterfactuals move the complete visual observation, including its quality when used. Train only on authentic pairs. With the CNN and additive temporal DINO on all 764 events, correct pairing produced **lower AP and higher loss on all three label-only permutations**. Within label and score bins, 761 remained after singleton exclusion. AP differences ranged from −.00043 to +.00095. FPR improved slightly but recall did not improve. Representative permutation sensitivity is stored for the primary and selected diagnostic models. This is a falsification test, without causal attribution.

In the .2–.5 CNN bin (34 events, 15 crashes) additive DINO reduced log loss .6704→.6182 but changed neither TP nor FP counts. Low and high bins had worse loss. This small conditional calibration signal lacks corresponding alarm utility. Among the eight blocks, one had 0 crashes and 32/96 false alarms for both models. Another had only one crash, missed by both. Block order and duplicate components cannot identify trips, drivers or vehicles. No natural shift or external transfer validated. Do not extrapolate to real cameras. Do not fit a router on this evidence.

## Adversarial acceptance review

| Priority and claim | Evidence and disposition |
|---|---|
| P0 incremental confirmation | Primary recall fails. Strong comparator, extra temporal learning, spatial tests and recalibration fail to show material reproducible visual value. FAIL. |
| P0 provenance and leakage | Outcome-conditioned synthetic frames, oracle endpoint and unknown group independence remain. Test and confirmation sealed. Generalization HOLD. |
| P1 originality | The [review matrix](https://github.com/TruongTQ261531/RAS-Crash/blob/53a071d56236cf2080828758d991aab42dd25fe0/docs/research/CHAT_02_05_SCIENTIFIC_RECOVERY_20261216.md) identifies DuST and modality competition, MRO and residual corrections, EMAP/PID and interaction evidence, CMoB, RAML, COVA-MTL, confidence cascades and US20260087858A1. The proposed asymmetric correction lacks reliable incremental evidence. Fusion, gating and replay alone cannot establish novelty. |
| P1 downstream comparisons | No positive utility prerequisite. DuST adaptation, COVA-style routing, robustness perturbations and final confirmation remain blocked. No SOTA or noninferiority conclusion. |
| P1 engineering | Real fitted replay with verified parity and measured latency. [Evidence](ENGINEERING.md) is for a development baseline only. Final integration HOLD. |
| P2 residual limitations | Repeated development use, small positive strata, multiple exploratory variants, possible missed duplicate clusters and shared-host variability. Independent CHAT-06 pending. |

No defensible numeric acceptance score for novelty ≥6.5, generalization ≥7 or engineering ≥8. No blind hyperparameter expansion. Additional events from the same generator cannot by themselves verify group independence, non-outcome-conditioned imagery or camera timing. Reopen on documented natural group linkage and a defensible paired image source or generation protocol, with a new training-only plan. Keep the original ego crash task and all reserved evaluations intact.
