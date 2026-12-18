# What information did the image add?

Each row compares complete two-second windows. Every development window has usable simulated Vision. No label, contact phase or oracle endpoint at inference. The 112-tree sensor and appearance/motion forests provide four-fold out-of-group training scores. A logistic transform calibrates the sensor logit. Three trained 1D temporal networks per branch (seeds 1567–69, 12 epochs, AdamW) and their staged embedding classifier are comparators. The staged model is a DuST-inspired sequence control, not a reproduction of a Swin Transformer. Its classifier learns from in-sample frozen embeddings. Training budgets vary by family. Identical information horizon, selection partition and threshold policy matter more here than parameter counts. See [scores](MODEL_RESULTS.csv), [pair effects](ABLATION_RESULTS.csv) and [sources](PRIOR_ART_OVERLAP_MATRIX.csv).

The primary threshold is the highest cutoff retaining 90% of CAL positives. Calibration recall does not guarantee transfer. Among RF, TCN, peak and jerk, RF won by CAL AP with fixed tie order. The top visual CAL AP belongs to the temporal ensemble. P1 is the observed input. P2 permutes whole visual streams among distinct encounters within domain, label, family and road-hump condition. Controls 1567–69 preserve the donor multiset and replace the visual score and local cues together. No excluded rows. Labels only constrain this offline falsification. The ±3 controls rotate observed feature sequences 300 ms including wraparound. That can introduce a seam, so they measure sensitivity and cannot identify causal timing dependence.

| Rigid development at primary cutoffs | Correct contacts / 684 | False alerts / 276 |
|---|---:|---:|
| P4 sensor RF | 622 | 0 |
| P5 visual temporal | 516 | 6 |
| P3 additive | 575 | 0 |
| Unconditional residual | 561 | 0 |
| P6 generic reliability, also P7 without physical support | 559 | 0 |
| Staged temporal | 547 | 0 |
| M1 OACC / learned support | 544 / 550 | 0 / 0 |
| M2 synchrony / learned local | 529 / 604 | 0 / 0 |
| M3 matched ranking / hard mining | 582 / 589 | 0 / 0 |
| M3 unrelated contrast / hard control | 590 / 589 | 0 / 0 |

M1 multiplies the residual by visual track quality and a floor plus support flags. The flag covers 928/960 windows including all negatives. The correction learned little beyond ordinary reliability. No RF miss recovered, 78 new misses. The balanced-accuracy sensitivity cutoff gives 673 for M1, equal to generic reliability, below 678 for peak and 680 for additive. This is a diagnostic, never a replacement endpoint.

M2 uses an observed peak bin and neighborhood features rather than an annotated impact time. Its learned local classifier recovers 39 RF misses but loses 57. Aligned local scores yield 94–105 more detections than matched swaps. This is genuine sensitivity to pairing within this generator. It does not show net incremental benefit over sensor. M3 ranks differences of complete positive and negative encounter feature vectors. Its control rotates the negative event indices, without ever combining one event's sensors with another event's pixels as training inputs. Ranking the least separated sibling per mixed training group ties the unrelated control.

M4 [rigid](m4.csv) / [tray](tray_m4.csv) preserves RF alarms, adding local positives. On rigid it reaches 661, but RF + TCN + peak + jerk already gives 657. The paired difference is four contacts (10 corrected, six lost), interval −0.60 to +1.73 percentage points. Adding local on top gives 667, versus 665, 668 and 667 with swapped streams. On the tray, simple peak or jerk inclusion introduces a large FP burden. With learned RF + TCN the result is 623 to 643 (+2.92 pp) without FPs. A visually triggered rescue cannot reverse an existing FP under the OR policy.

M5 [rigid](m5.csv) / [tray](tray_m5.csv) augments TRAIN and CAL with all registered sensor stresses. The rigid ensemble adds the robust forest to M4. A local classifier alone drops from the robust forest's 669 to 599. Preserving the full ensemble gives 676 to 677. Matched swaps give 680, 678 and 679. The local-only model beats its own swaps yet the retained decisions do not. The 50 Hz rigid rescue adds 10, versus 17, 10 or 14 under swaps. Conditional utility cannot be inferred from raw modality importance or a gated score change. PID is not used because continuous dependent inputs and few independent negative groups make a high-dimensional decomposition unreliable.

Tables give model minus reference. For a swap, the reference is the perturbed version. The sensitivity_sensor comparison uses the alternative threshold on both arms. Empty relative reduction means undefined. AP and probability columns for unions use maximum component scores, while alarms use OR at component-specific cutoffs. Those scores have no posterior interpretation. A sensor alarm counted in an offline OR screen cannot be relabeled as a camera confirmation in the deployed policy.
