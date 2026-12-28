# RAS-Crash

Research engineering for road-crash sensor time series. The project targets an international Q3 journal, with Q2 as a stretch goal. The current implementation supports dataset-independent testing on hosted CPUs.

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
