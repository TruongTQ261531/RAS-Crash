# RAS-Crash

## Current research · KMR-Select

**READY_FOR_HUMAN_SIGN_OFF** · Author approval and data rights checks remain open. No submission has been made.

- [Main paper](sivip_autonomous_recovery/kmr_submission_ready/manuscript/main.pdf) · [Supplement](sivip_autonomous_recovery/kmr_submission_ready/supplement/supplement.pdf) · [LaTeX](sivip_autonomous_recovery/kmr_submission_ready/KMR_Submission_LaTeX.zip)
- [Technical report in Vietnamese](sivip_autonomous_recovery/kmr_technical/BAO_CAO.md) · [Stored outcomes](sivip_autonomous_recovery/kmr_technical/results) · [Final checks](sivip_autonomous_recovery/kmr_submission_ready/audit/FINAL_GATE_RECEIPT.json)
- [Author checklist](sivip_autonomous_recovery/kmr_submission_ready/submission_packet/AUTHOR_SIGN_OFF.md) · [Reference audit](sivip_autonomous_recovery/kmr_submission_ready/audit/REF_30_AUDIT.csv)

Run **bash sivip_autonomous_recovery/kmr_submission_ready/build.sh** with TeX Live and Poppler to build both PDFs. The public checkout includes source, tables, simulation decisions and reports. The full historical manifests refer to the original workspace. Private review archives, local caches, raw measurements and restricted inputs are excluded. Root pytest runs public tests including the stored stress checks. Historical research suites have separate environments.

## Earlier research

See [ST-CKMS recovery](sivip_stckms_recovery/BAO_CAO.md), [Boreas feasibility](docs/sivip_vibr_s0c), [QMF-adapted](reports/qaf_sv_qmf_5fold_dev/EXPLORATORY_SUMMARY.md) and [temporal pilot](reports/qaf_sv_temporal_pilot/dev_mode_b_02/PILOT_VERDICT.md). The following sections describe earlier road-crash studies.

## Run on a cloud workspace

Use Python 3.11 or newer. The GitHub Actions workflow uses Python 3.12.

```sh
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch
python -m pip install '.[qaf,test]'
python -m pytest -v -rs
python scripts/verify_paa_bundle.py --aggregates-only
python scripts/run_synthetic_smoke.py
```

A clean checkout runs the public checks, including the JPEG fixtures and locked report verification. The three checks that require private SynSHRP2 inputs run in a prepared research workspace.

The smoke run emits a reproducibility manifest for original synthetic test signals. Its outputs are software verification evidence only.

- [Project status](MASTER_EXECUTION_STATUS.md) and [next actions](NEXT_ACTIONS.md)
- [Open-data policy](docs/research/OPEN_DATA_POLICY.md) and [dataset license register](docs/research/DATASET_LICENSE_REGISTER.md)
- [Cloud capability](docs/research/P00_5_CLOUD_CAPABILITY.md) and [engineering handoff](docs/research/DATASET_INDEPENDENT_ENGINEERING.md)

## SIViP measurement study

The [recovery archive](sivip_autonomous_recovery/README.md) includes the [Vietnamese report](sivip_autonomous_recovery/paper/report_vn.pdf), [English draft](sivip_autonomous_recovery/paper/article.pdf), [supplement](sivip_autonomous_recovery/paper/supplement.pdf) and [review](sivip_autonomous_recovery/REVIEW.md). Two composite checks failed. A separate six-excerpt experiment supported a face-specific response loss on MAGF-ID. The rate estimator did not outperform the strongest offline control.

The archive preserves the original handoff wording and checksums. Its data comprise derived signals and selected inertial excerpts from MAGF-ID (Yampolsky et al., [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Use its pinned environment and run `cd sivip_autonomous_recovery && bash verify_offline.sh`. The repository-level pytest run excludes the standalone archive. The integration file conftest.py sits outside the original checksum list.
