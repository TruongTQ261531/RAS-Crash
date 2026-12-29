# V5 continuation · 18 December 2026

> Current work is [KMR-Select](sivip_autonomous_recovery/kmr_submission_ready/manuscript/main.pdf), ready for [human sign-off](sivip_autonomous_recovery/kmr_submission_ready/submission_packet/AUTHOR_SIGN_OFF.md). Earlier workstream decisions below remain historical.


**BLOCKED on new independent paired evidence. Scientific FAIL.** Work on research/sensor-vision only. Starting implementation c1fe71a6db27256f184b38ea3bbb273321fc471e and CHAT-06 review 5c313c0eb5414b66a9ffce17441f3127d375127c. Restarted from 4ec9fad after the cloud scratch reset. M4 and family transfer at 33f65f0, M5 and second environment at ba29501, learned controls at 54c1278, M6 at ceecb5a. Do not reuse pre-reset M5 outputs. All accepted evidence files are tracked on this branch. No running job, test exposure or external payload required.

From branch root, verify without training or downloads:

```bash
git rev-parse HEAD
python -m unittest discover -s tests -p test_recovery_v5.py -v
(cd docs/research/recovery_v5 && sha256sum -c evidence.sha256)
```

If a new authorized release appears, first compare its official training manifest against [recorded failures](docs/research/recovery_v5/DATA_FEASIBILITY.md) and [requirements](RAS_CRASH_2_NEXT_ACTIONS.md). Preserve source URL, version, file digests and terms, check independent labels and shared clocks, and compute the eligible contact and negative group inventory before access to evaluation outcomes. No change to permissions alone resolves inadequacy of observations. Barring new evidence, do not retrain. Optional exact development rebuild is in [REPRODUCIBILITY.md](docs/research/recovery_v5/REPRODUCIBILITY.md). See [gates](docs/research/recovery_v5/FINAL_ACCEPTANCE.json) and [registry](docs/research/recovery_v5/CANDIDATE_REGISTRY.csv).
