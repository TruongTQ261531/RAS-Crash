# QAF-SV v3.1 · M6_QREF_jitter · Phase 1

**Gate A PASS. HOLD — Awaiting GO_TEST.** Test inference, test features and test scoring were not run.
The file `data_features/v3_1/test.opened` does not exist. Only split coverage, class counts
and group disjointness used test indices. Gate B has no results. Manual GO_TEST approval
is required before any later test stage. M1 remains default and PDF v1 remains on HOLD.

## Integrity and diagnostic replay

The exact 115,437,356-byte archive used the fingerprint-specific oversize exception. All four
manifest members passed. The read-only v2.2 split was copied and verified. Every partition
contains both classes with zero cluster overlap. All 37 protected files match the
initial recursive snapshots, including the original v3 BLOCKED_QI_CONFOUNDING record.

| Fold | Tune seed | Gap | Separation |
|---:|---:|---:|---:|
| 0 | 1000 | 0.01414711 | 0.85242404 |
| 1 | 1001 | 0.01191561 | 0.88977015 |
| 2 | 1002 | 0.01271552 | 0.88946060 |
| 3 | 1003 | 0.00889002 | 0.88134213 |
| 4 | 1004 | 0.01246374 | 0.88587997 |

All ten values reproduced the jitter-only diagnostic within absolute tolerance 1e-12.
This new exploratory design reuses the same 6,528 SynSHRP2 events. The tune diagnostic
motivates the design and supplies no independent confirmation. The retrospective 0:16
jitter-only proxy uses −2,000 to −500 ms. Bidirectional interpolation and full-window
noise scaling limit interpretation. Only the simulated IMU degradation protocol was
checked. Stuck-at and flatline hardware faults remain unvalidated. Both frame modes
retain the full IMU window. Neither supports an online early-warning claim.

## Lock and checks

- All 27 tests passed before fitting. Two earlier attempts stopped at a
  newly written tied-score fixture. The corrections and raw test log are preserved.
- Fresh fits span five folds, two modes, six baselines and four M6 configurations.
  Mixed tune combines clean, blur, occlusion and degraded IMU. M6 uses the mean
  of the frame PCA-64 vectors. Each distinct M6 head selects from four fixed tree
  configurations by AP on shared branch 2 and fits its own temperature there.
  The shared 2% cutoff uses the lower order statistic. The maximum fallback
  fraction among triggered clean tune events was 1.9718%. The full denominator
  and triggered denominator are recorded separately in [audit.json](audit.json).
- Each model uses its own locked thresholds. The M6 candidate and no-qI head share
  augmentation, routing and remaining FP budgets. The no-augmentation head uses the
  same router. The no-OOD control reuses the candidate head and retains exposure/contrast fallback.
- After checkpoint reload, 600 real calibration checks across both protocols and
  three nominal levels yielded 0 over-budget cases and
  0 IMU decision mismatches. Each of 240
  routed outage checks included at least 271 fallback events.
  Outage replay checks equality only. Calibration budgets do not assert test FPR.
- [Calibration](calibration.csv) and [tune-only diagnostics](tune_diagnostics.csv)
  contain no test estimates. The exact Phase 2 criteria are registered under
  `gate_b_preregistered`. The marginal-value endpoint compares M6 with M6_no_qI.
  B1 remains a contextual benchmark for degraded IMU and the occlusion comparator.

Private model bundles, configs, split, thresholds and `phase1_manifest.sha256` are
in the ignored `data_features/v3_1/` directory. Verify locally from the repository
root with `python -B scripts/check_qaf_v3_1.py`. This check hashes checkpoints without
unpickling them. Public evidence checksums exclude their own manifest.

Data from Shi et al., [SynSHRP2 v3](https://doi.org/10.15787/VTT1/FOZRSM), VTTI,
CC BY 4.0. Derived aggregate diagnostics only.
