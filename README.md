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
