# RAS-Crash

The SynSHRP2 / QAF-SV study for *Pattern Analysis and Applications* (PAA) examines post-event Crash versus Near-Crash classification with inertial signals and synthetic event frames. The [VZCrash / IJVD study](docs/research/S3_MANUSCRIPT_DRAFT.md) has a separate protocol and decision record.

## PAA code and data availability

The [MIT-licensed code](LICENSE), [locked v3.1 aggregates](reports/qaf_sv_v3_1/), [publication tables and figures](reports/paa_paper_bundle/), [T1 diagnostics](reports/qaf_sv_t1_aug_diag/) and [manuscript sources](reports/paa_manuscript_t4b/) are in this repository. The public record excludes raw records, event-level features, split indices, fitted models and individual predictions. M1_IMU_HistGB remains the protocol default. T1 reused development data for M6 and provides exploratory evidence only.

### Route 1 — Check stored evidence on a clean checkout

Use an isolated checkout with no private files or mounts, including under `data_raw/` or `data_features/`. Some integration tests invoke real loaders when files are present. Use a fresh Python 3.12 virtual environment and run from the repository root.

```sh
python3 -m pip install --index-url https://download.pytorch.org/whl/cpu torch
python3 -m pip install '.[qaf,test]'
python3 -B -m pytest -v -rs
python3 scripts/verify_paa_bundle.py --aggregates-only
python3 reports/paa_manuscript_t4b/reconcile.py
python3 reports/paa_manuscript_t4b/render_table6.py --check
python3 scripts/run_synthetic_smoke.py
```

| Command | Required public inputs and scope |
|---|---|
| pytest | Source, public fixtures, notebooks and tracked reports. Inspect skip reasons. The private pack and split checks should skip when those inputs are absent. |
| verify_paa_bundle.py --aggregates-only | Locked legacy and v3.1 reports, manifests and PAA bundle. Checks digests, table values and figure files. |
| reconcile.py | T1 script bytes, manifest, CSVs, audit, protected reports and manuscript sources. Checks calibration counts, contrasts, reported intervals and branch selection against stored records. |
| render_table6.py --check | T1 aggregates, protected files, T4b snapshots, archived verification logs and saved Table 6. Compares UTF-8 bytes in memory without replacing the file. |
| run_synthetic_smoke.py | Built-in synthetic signal and [configuration](configs/synthetic_smoke.toml). Emits a software verification manifest. |

These checks establish stored-evidence consistency. They cannot independently reproduce training, bootstrap draws or held-out results.

### Route 2 — Prepare an authorized research environment

The source is Shi et al., [SynSHRP2 v3, VTTI Dataverse](https://doi.org/10.15787/VTT1/FOZRSM), CC BY 4.0. Review the version, attribution requirements and file-level terms before obtaining the tabular records, kinematics and generated keyframes. The DOI supplies source data only. The following artifacts are project derivatives that researchers must prepare or obtain separately under appropriate authorization.

1. **Features.** The [extraction notebook](notebooks/01_colab_extract_features.ipynb) describes how to turn source files into `data_features/synshrp2_features_pack.zip`. Check the internal manifest, event order and pack digest against [the input audit](reports/qaf_sv_v2/audit.json). The original size exception applies to the pinned digest alone.
2. **Groups and splits.** The [grouping procedure](src/qaf_sv/preflight.py) uses the feature pack to construct scene groups and the fold assignments in `data_features/v22/split.npz`. The [v3.1 preflight](src/qaf_sv/preflight_v3_1.py) expects the locked split and a byte-identical copy in `data_features/v3_1/split.npz`. Preserve the original event order and verify the split hash.
3. **Model state.** The [v3.1 training and calibration procedure](src/qaf_sv/phase1_v3_1.py) requires the pack, frozen partitioning, development inputs and recorded software versions. It produces private per-mode and per-fold checkpoints, configurations, thresholds and `data_features/v3_1/phase1_manifest.sha256`. T1 additionally needs those trusted locks and public manifests. Verify provenance and hashes before deserializing any checkpoint.

Use a separate research workspace for authorized reconstruction. Regeneration can change bytes and fitted results. Keep any new run separate from the locked evidence. This documentation makes no claim of independent replication and grants no authorization to reopen held-out data.

## Project records

- [Project status](MASTER_EXECUTION_STATUS.md), [next actions](NEXT_ACTIONS.md) and [continuation checkpoint](CONTINUATION_CHECKPOINT.md)
- [Open-data policy](docs/research/OPEN_DATA_POLICY.md) and [dataset license register](docs/research/DATASET_LICENSE_REGISTER.md)
- [Cloud capability](docs/research/P00_5_CLOUD_CAPABILITY.md) and [engineering handoff](docs/research/DATASET_INDEPENDENT_ENGINEERING.md)
