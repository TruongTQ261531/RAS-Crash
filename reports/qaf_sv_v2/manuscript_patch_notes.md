# QAF-SV v2.2 manuscript corrections

**HOLD submission. PDF v1 remains unedited.** The repository at f2b0f6e contains no QAF-SV manuscript source or TeX file. The S3 manuscript concerns the VZCrash vehicle telemetry study and has been left intact. These passages are proposed replacements for the QAF-SV authors.

## Abstract

We evaluated retrospective event verification on SynSHRP2 using scene-grouped cross-validation. The Prior/Start-only ablation omits the later keyframes, but SynSHRP2 generation conditions synthetic frames on Impact. The IMU input in both modes extends from −2 seconds to just before +6 seconds and uses bidirectional interpolation or edge padding. These experiments measure offline classification under synthetic stress conditions. The reported v1 mean of 1.56 ms/event covered only single-thread server-CPU inference on cached features. It excluded JPEG decoding, MobileNetV3-Small extraction and waiting for End.jpg.

## Section 1

Mode B is post-event retrospective verification using Prior, Start, Impact and End. Mode A is a Prior/Start-only ablation on the same full IMU window. Neither establishes that the inputs are available before a crash. The scene-group split uses connected components of Prior-frame embedding similarity. Driver identity and unobserved shared provenance remain unresolved. Synthetic corruption experiments do not establish performance on real cameras.

Version 1 preserved the IMU probability at camera fallback but applied the fusion threshold, so the two alarm decisions could differ. Version 2.2 uses **Exact IMU-Branch Decision Equivalence on Fallback Events**. Both IMU branches reuse M1's post-processed score, threshold and strict exceedance comparison. This deterministic identity gives no guarantee of correct classification, matched test false-positive rates or field safety.

## Conclusion

Report the predeclared primary comparison against M4 in Mode B on degraded IMU at a nominal 2% false-positive budget calibrated on shifted data. Include the cluster-paired interval and the actual observed false-positive rates for both methods. Keep the clean-calibrated results separate. Describe the timing experiment as a server-CPU microbenchmark with synthetic JPEG buffers (excluding raw-file I/O and event-completion wait time for End.jpg). The benchmark uses randomly initialized MobileNetV3-Small weights to measure computational cost only. Neither timing exercise establishes deployed device performance. Disclose AI-assisted coding and writing and retain author review before any submission.

### Results to insert after author review

In Mode B under degraded IMU with shifted calibration at nominal 2%, QAF-SV attained 50.896% recall and 1.735% observed FPR. Equal averaging attained 52.761% and 1.716%, respectively. The paired recall difference was −1.866 percentage points (95% cluster bootstrap interval −4.026 to +0.263). Improvement was not established. Retain the IMU HistGB as default. Although both clean and blur met the prespecified secondary non-inferiority margins for recall and AP, this does not demonstrate superiority.
