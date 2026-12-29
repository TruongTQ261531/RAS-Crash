# STOP_KEEP_PR1

Exploratory Mode B tune pilot on SynSHRP2 v3 with degraded IMU, shifted calibration and nominal 2% FPR. Pooled estimates give equal weight to folds. All rates below are percentages and changes are percentage points.

| Model | Recall | Realized FPR | AP | Source |
|---|---:|---:|---:|---|
| Mean64 | 70.149 | 0.848 | 93.204 | pilot |
| End64 | 70.149 | 1.349 | 93.040 | pilot |
| SeqPCA64 | 70.448 | 0.963 | 93.283 | pilot |
| M1_IMU_HistGB_aug | 71.493 | 1.002 | 91.796 | T1_point_only |
| B1_EarlyConcat_aug | 68.657 | 0.963 | 93.301 | T1_point_only |

Archived T1 references are point estimates only.

| Recall contrast | Change | Exploratory paired 95% interval |
|---|---:|---:|
| SeqPCA64 minus Mean64 | +0.299 | [-1.144, +2.305] |
| SeqPCA64 minus End64 | +0.299 | [-1.814, +1.619] |
| End64 minus Mean64 | +0.000 | [-1.045, +1.960] |
| A. SeqPCA64 correct minus reversed order | +0.896 | [-0.669, +2.160] |
| B. SeqPCA64 matched minus within-class shuffle | +0.199 | [-1.453, +2.254] |

Failed stopping checks: recall_gain, paired_lower_positive, clean_stop_check, blur_stop_check, order_sensitivity.

A holds quality, routing and thresholds fixed. B moves whole same-label image bundles and recomputes quality and routing with fixed thresholds. B measures event pairing and cannot establish frame-order sensitivity.

## Sensitivity to scene concentration

| Scope | Fold | SeqPCA64 minus Mean64 | SeqPCA64 minus End64 |
|---|---|---:|---:|
| full_tune | 0 | -2.239 | -2.985 |
| full_tune | 1 | +2.239 | +0.746 |
| full_tune | 2 | -2.239 | +0.000 |
| full_tune | 3 | +3.731 | +3.731 |
| full_tune | 4 | +0.000 | +0.000 |
| full_tune | pooled | +0.299 | +0.299 |
| exclude_574 | 0 | -2.239 | -2.985 |
| exclude_574 | 1 | +4.054 | +0.000 |
| exclude_574 | 2 | -2.703 | -1.351 |
| exclude_574 | 3 | +4.054 | +4.054 |
| exclude_574 | 4 | +0.000 | +0.000 |
| exclude_574 | pooled | +0.633 | -0.056 |

Fold 0 excludes the 574-event scene cluster. Folds 1–4 share it and are dependent. The 1,000 paired bootstrap draws use one multiplicity per global scene cluster across folds. Replicates missing a class in any included fold are replaced from the same stream.

Mean64 selection used tune. Separate calibration does not remove selection bias. All intervals are exploratory. Clean and blur are stopping checks only. No claim of non-inferiority, causal temporal dynamics or independent confirmation follows.

M1_IMU_HistGB remains default. Held-out evaluation, v3.2, Q5 and submission remain on hold.

Source: Shi et al., SynSHRP2 v3, VTTI Dataverse, doi:10.15787/VTT1/FOZRSM (CC BY 4.0).

Recovery note: the first process stopped before fitting fold 1 because of a floating-point boundary in the temperature row mask. The same two fold 0 heads were reconstructed once and all stored fold 0 checks matched. There were 12 fit calls for 10 distinct heads.
