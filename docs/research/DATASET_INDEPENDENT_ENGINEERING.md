# Dataset-independent engineering and handoff

| Component | Contract |
| --- | --- |
| `ras_crash.sensors` | Each named stream retains its own integer nanosecond timestamps and explicit channel names and units. An observation mask uses True for present values and False for missing values. Missing entries have a canonical NaN value and float64 storage. |
| IMU, GPS and context | Streams named accelerometer and gyroscope use x/y/z in m/s^2 and rad/s respectively. GPS requires latitude and longitude in degrees, checks observed coordinate bounds, and allows altitude in metres and extra channels. Other named streams may carry caller-defined numeric context. |
| `sampling_summary` | Computes nominal rate from the median sample interval and reports maximum relative interval jitter. A single observation has undefined sampling rate and jitter. |
| `ras_crash.degradations` | Axis-keyed or scalar clipping, Gaussian noise and zero-origin quantization, independent per-value missingness, one contiguous row block, and full stream dropout. Degradations preserve clocks and channel shape. Missingness accumulates without unmasking existing gaps. |
| `ras_crash.evaluation` | Binary confusion counts, support, coverage, precision, recall and F1 at a caller-supplied threshold. Undefined ratios are None. The split audit checks reused sample, group or content IDs across splits and overlapping half-open windows on shared timelines. |
| `ras_crash.experiment` | Ordered TOML operations with a stable seed and per-operation PCG64 stream. The JSON manifest binds operation settings, input and output fingerprints, software versions, source revision and worktree state. |

The synthetic smoke command in the [README](../../README.md) constructs an original mathematical fixture with 128 accelerometer rows, 64 gyroscope rows and 8 GPS rows. It runs all six degradation operators and emits `synthetic_software_test_only` evidence. Its configured magnitudes, sample rates, window semantics and example metrics are engineering examples. Exact fingerprints were compared across repeated runs in the same runtime. Numerical libraries and hardware can affect bitwise reproduction across environments.

The split auditor depends on the caller providing correctly scoped timelines, group IDs and content fingerprints. Timestamp normalization, resampling, labels, group definitions and threshold selection belong to the later data/protocol work. GPS coordinate validation applies to returned recordings, so perturbations must leave observed coordinates within the validated range or explicitly mask them.

## Resume from GitHub

1. Check the current `main` revision and CI status.
2. Run the installed package tests and the smoke script twice on cloud CPU. Compare manifests generated on the same revision in the same environment.
3. Review P01.0 for exact eligible releases and P02 for validated research claims before implementing a dataset binding or freezing a protocol. Once both inputs support an empirical path, implement a streaming adapter, map clocks and source groups, and run a small split/leakage and schema validation pass.
4. If either dependency remains unresolved, continue synthetic CI and independent engineering. Keep the affected empirical work blocked.

## P01.2 diagnostics, calibration and evaluation

| API | Contract |
| --- | --- |
| `diagnose_stream` | Per-channel represented-sample missing counts and longest missing run, adjacent exact repeats and distinct observed values. Optional declared lower/upper rail hits and longest same-rail run are saturation indicators. Optional zero-origin grid agreement describes compatibility with a caller-specified step. Repeated values and grid agreement can also reflect signal dynamics. |
| `modality_availability` | Boolean mask in the caller's modality order, with True for any observed value in the supplied recording window. Absent and fully masked modalities are unavailable. Use the existing timestamp summary to inspect gaps when entire sample rows are absent. |
| `fit_quantile_calibration` | Fit a higher empirical quantile on development normals, pooled or by observed quality category. Caller supplies quantile and minimum support. Decisions use scores at or above the threshold. Missing scores and unsupported categories abstain. Ties, dependence and distribution shift can invalidate target-rate expectations. |
| `evaluate_selective` and `worst_group_fpr` | Evaluate actual alarms and acceptance masks. Unconditional recall divides by all positives. Unconditional FPR divides by all negatives. Conditional FPR uses accepted negatives. Compare against overall and class-specific coverage and accepted-row risk. The worst supported observed group comes with per-group supports and coverage. Callers verify all required groups are represented. |
| `group_bootstrap_ci` | Resample whole independent groups with replacement and call a statistic on the sampled row indices. A paired statistic takes both methods from the same indices. Reports usable and undefined draws. The utility requires at least two groups, and useful inference depends on adequate independent groups for the estimand. |

Quality strata, evaluation groups, and independent bootstrap clusters have distinct roles. Build quality strata from observed diagnostics and acquisition metadata available at decision time. Keep event variants under the original source group during splitting and resampling. Preserve evaluation groups for sensitivity checks without using their synthetic corruption settings as inference features. [P01.2 verification and scientific feasibility](P01_2_FEASIBILITY_20261208.md)
