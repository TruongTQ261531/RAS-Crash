# QAF-SV v2.2 pilot protocol

Base commit `f2b0f6e54e15da950012f56f1904331639a38a13`. The pilot uses the supplied execution specification with an extra real-calibration verification barrier. The earlier v1 analysis has already seen events from this dataset. This internal experiment cannot restore a blind external cohort.

## Locked choices

- Input is the fingerprinted SynSHRP2 v3 feature archive in the ignored `data_features` directory. The preflight checks every manifest entry required by the loader. The 100 MB exception applies to this hash only. Scene groups are connected components of the inclusive cosine graph of double-precision L2-normalized clean Prior embeddings. Per-class cluster counts include mixed clusters in both counts. Only 0.90 determines splits. The other two thresholds describe sensitivity.
- Outer shuffled StratifiedGroupKFold uses seed 42. A second eight-way grouped split on development events uses 142 + zero-based fold number. Its first two blocks supply tune and cal respectively. The other six train the models. Scaler fits and unsupervised references use clean training data exclusively. Test records are used for preflight integrity, stratification and grouping only until the inference barrier opens.
- M1 uses the original HistGB and statistical transforms. M2 uses the original CNN. M3 uses 64 common principal components per frame. Its input includes ordered projected frames, their successive differences, adjacent cosines and L2 distances. Candidate C values for M3 and B2 are 0.0001, 0.001, 0.01, 0.1, 1 and 10, maximizing mixed-tune AP with first-grid tie breaking. M1 and M3 temperatures minimize mixed-tune binary log loss in [0.05, 20]. Their probabilities are clipped to [1e-12, 1−1e-12]. The trigger is selected on clean tune at the v1 99% recall target.
- The shared mixed tune concatenates clean, blur, occlusion and degraded IMU equally. IMU degradation adds white noise at 10 dB per event and channel, then clips acceleration to ±2 g. RNG seeds for tune, shifted cal and test are respectively 1000, 2000 and 3000 plus fold index. The cameras use the supplied fixed variants. M4 equally averages M1 and M3. B1 uses HistGB on concatenated standardized IMU statistics and temporal vision descriptors. B2 uses logistic regression on raw logit pairs from three scene-grouped inner out-of-fold predictions on train, refitting base transforms inside each inner split. B3 learns a 32-unit vector gate between tanh projections. M2 and B3 use AdamW with learning rate 0.001 and weight decay 0.01, 128 examples per batch, and minimum mixed-tune BCE over 20 and 12 epochs. Model seed is 42 + fold. B4 normalizes confidence weights given by one minus binary entropy in bits plus 1e-12.
- The exposure validity and gray contrast cutoffs are half the corresponding first percentiles of train event means. Both must fall strictly below their cutoffs unless the camera is missing. The score qV maps the mean frame Mahalanobis distance in PCA space using train event median and 95th percentile. qI is one minus the mean clipped excess above the training median, scaled by the 95th percentile minus median plus 1e-6. Its six terms are four second-difference energies (three accelerations and speed), acceleration saturation fraction at ±2 g, and consecutive equality fraction across the four channels. These proxies can correlate with crash severity.
- M5 uses a bounded log-loss fit on eligible mixed-tune events. Branch 0 is below trigger, branch 1 is triggered fallback and branch 2 is triggered fusion. The IMU threshold applies to 0 and 1. Each routed model receives its own remaining branch-2 budget. All alarms require strict exceedance. The no-fallback control uses the same trigger, the zero standardized descriptor at dropout and the actual dark embeddings under dark, both with qV forced to zero. Offline simultaneous comparisons compute features for all models. Only the timing harness measures conditional execution.
- All thresholds freeze on cal. Every actual calibration decision is rechecked after all fits. An additional outage replay on the same cal IMU explicitly exercises decision equivalence even if natural fallback is empty. Outage replay is a counterfactual check, not a new threshold fit or budget claim. The pilot uses a persistent single-use test marker. Test prediction files remain local.

## Inference and uncertainty

The sole primary contrast is post-event M5 minus M4 recall on degraded IMU with shifted calibration at nominal 2%. A strictly positive 95% lower bound is required. Otherwise retain M1. Clean and blurred non-inferiority against M1 requires both AP and nominal 2% recall lower bounds at least −0.005 under clean calibration. AP is calculated on the routed score before the branch-specific alarm thresholds. The equal-fold mean is the estimand. Recall here has equal positive denominators across folds.

Use 1,000 cluster bootstrap draws within each fold with replacement, seeded by 4000 + fold. Identical cluster multiplicities pair all methods, modes and conditions. Average within-draw fold contrasts and take percentile endpoints. This conditions on fitted models and locked thresholds. Shared training data and prior v1 exposure preclude interpreting five folds as independent cohorts. Secondary analyses are descriptive, without multiplicity correction. Global and within-label cyclic derangements use seeds 42–44 on both clean and degraded IMU, keeping image descriptors and quality together. Within-class permutations retain class information by design.

## Reproduction on a fresh private workspace

Install the qaf extra with the versions in the audit, plus CPU torchvision and OpenCV. From the repository root run each stage once in order. A fresh run is for independent reproduction only. Summary regeneration from an existing private cache needs only the last command.

```sh
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m qaf_sv.preflight
python -m qaf_sv.pilot
python -m qaf_sv.results
```

Shi, Jiang, Yuan, Guo and Perez (2025), [SynSHRP2 v3, VTTI](https://doi.org/10.15787/VTT1/FOZRSM), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This analysis derives aggregate statistics from the supplied event windows and frozen image embeddings. It does not redistribute the data.

## Pre-test timing interruption

The first process passed Gate A, fit all ten fold/mode pairs and rechecked calibration. It halted on an assertion before opening test because batch-selected timing inputs could take a different path in single-event inference. On fold 0 clean calibration, 5/653 events changed trigger status. Standardized IMU inputs matched, but memory layout changed the floating-point reductions in the statistical features. Small numerical differences can change histogram tree paths. The decision equivalence invariant is conditional on sharing the same post-processed IMU probability and threshold within one evaluation. It does not establish batch-size invariance.

The timing harness now selects its examples by single-event inference, then times the complete corresponding branch, retaining the path assertion. No dependency or workload was replaced. The stopped process held its models in RAM, so training and calibration had to be replayed deterministically before the single test opening. A byte comparison of parameters, calibration thresholds and real-calibration check tables against the first attempt was required before proceeding. No test outcome was used to make the change.
