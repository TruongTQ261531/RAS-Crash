# Continuation checkpoint

## SynSHRP2 / QAF-SV / PAA

The [v3.1 evaluation](reports/qaf_sv_v3_1/README.md) is locked on `test`. [T1](reports/qaf_sv_t1_aug_diag/T1_DIAGNOSTIC_SUMMARY.md) is complete on `tune` (Branch A). Both paired recall intervals against augmentation-matched controls include zero. Reuse of M6 selection data limits T1 to exploratory diagnosis.

[T4b](reports/paa_manuscript_t4b/T4B_RECONCILIATION_AUDIT.md) unblocked Table 6 after re-verifying the current unit suite (8/8). The original T1 run lacks a historical test log. M1_IMU_HistGB remains the default. Q5 = AWAITING_REAL_JPEGS. T5 = HOLD.

Resume with [public consistency checks](README.md) on an isolated checkout. T3b is preparation only. Preserve the 73 locked files and the original T4b audit. Do not resume training, open held-out inputs or publish a release.

## VZCrash / IJVD

S1 through S3 are complete. The [S2-F results](docs/research/S2_FINAL_RESULTS.md) are frozen. Continue only with [S4 author review](docs/research/S4_AUTHOR_DECLARATIONS.md) for the IJVD candidate. This track has its own data permissions and manuscript.

## Historical V5 recovery record · 18 December 2026

**BLOCKED on new independent paired evidence. Scientific FAIL.** This record concerned research/sensor-vision. Starting implementation c1fe71a6db27256f184b38ea3bbb273321fc471e and CHAT-06 review 5c313c0eb5414b66a9ffce17441f3127d375127c. Restarted from 4ec9fad after the cloud scratch reset. M4 and family transfer at 33f65f0, M5 and second environment at ba29501, learned controls at 54c1278, M6 at ceecb5a. Do not reuse pre-reset M5 outputs. All accepted evidence files are tracked on that historical branch. No running job, test exposure or external payload required.

From branch root, verify without training or downloads:

```bash
git rev-parse HEAD
python -m unittest discover -s tests -p test_recovery_v5.py -v
(cd docs/research/recovery_v5 && sha256sum -c evidence.sha256)
```

If a new authorized release appears, first compare its official training manifest against [recorded failures](docs/research/recovery_v5/DATA_FEASIBILITY.md) and [requirements](RAS_CRASH_2_NEXT_ACTIONS.md). Preserve source URL, version, file digests and terms, check independent labels and shared clocks, and compute the eligible contact and negative group inventory before access to evaluation outcomes. No change to permissions alone resolves inadequacy of observations. Barring new evidence, do not retrain. Optional exact development rebuild is in [REPRODUCIBILITY.md](docs/research/recovery_v5/REPRODUCIBILITY.md). See [gates](docs/research/recovery_v5/FINAL_ACCEPTANCE.json) and [registry](docs/research/recovery_v5/CANDIDATE_REGISTRY.csv).
