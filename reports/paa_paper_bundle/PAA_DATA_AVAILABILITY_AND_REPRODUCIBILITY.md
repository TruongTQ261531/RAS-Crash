# PAA | Data availability and reproducibility

## Data Availability Statement

This exploratory study used SynSHRP2 v3 (Shi et al., Virginia Tech Transportation Institute,
[doi:10.15787/VTT1/FOZRSM](https://doi.org/10.15787/VTT1/FOZRSM)). Researchers can follow
the DOI to VTTI Dataverse, select the cited version, review the file-level terms and
complete any applicable access steps with the provider. The authors distribute aggregate
statistics and verification materials separately from the event data. This package excludes
raw records, images, event-level derived features, prediction files and private checkpoints.
Anyone reusing or redistributing those materials must check the original terms, attribution
obligations, privacy constraints and applicable third-party rights. The study records cite
CC BY 4.0 for SynSHRP2. Exclusion from this package is a release decision and does not
establish a blanket legal prohibition on redistribution.

The project code repository is [TruongTQ261531/RAS-Crash](https://github.com/TruongTQ261531/RAS-Crash)
(MIT). The accompanying implementation includes the SHA-256 checks in
`scripts/verify_paa_bundle.py` and the original evidence manifests listed below.
Aggregate verification requires only the locked reports and the accompanying scripts.
Some original contract tests additionally require authorized local inputs.

## Editorial and release checks

The [Pattern Analysis and Applications author instructions](https://link.springer.com/journal/10044/submission-guidelines)
require a Data Availability Statement. Data and code sharing are strongly encouraged.
This does not compel release of restricted materials or private caches. This policy summary
follows the supplied editorial brief. The publisher page returned HTTP 403 during assembly.
Recheck the current guidance, public accessibility, attribution and release-specific URL before
submission. No public release of this workspace revision has been verified. SIViP remains a
fallback subject to its own current instructions.

Git hygiene passed. The index scan found zero tracked raw or event-level SynSHRP2 data
candidates, feature caches, private prediction files or local JPEGs using file names,
extensions and tabular/JSON field checks. This scope covers the current index, not past commits.
Only aggregate research outputs are intended for release.

## Evidence map

Run `python scripts/build_paa_bundle.py` from the project root. The builder authenticates
the original manifest fingerprints before parsing source CSV or JSON. It writes the full
precision gate matrix and verified intermediate JSON before rendering with
`scripts/paa_render.py`. Source paths below are relative to `reports/`.

| Item | Locked source | Selection |
|---|---|---|
| Table 1, Figure 1 | qaf_sv_v3_1/means.csv and paired_ci.csv | Mode B, imu_degraded, cal_shifted, 2% |
| Table 2 | qaf_sv_v3_1/means.csv and routing_test.csv | Mode B, cal_clean, 2%, five visual conditions |
| Table 3, Figure 3 | qaf_sv_v3/diagnostics/qi_component_diagnostics.json and qi_component_summary.csv | Train/tune summaries of seven subsets |
| Table 4 | qaf_sv_v3_1/video_shuffle.csv | Mode B, clean with cal_clean and degraded IMU with cal_shifted, 2%, three-seed means |
| Table 5 | qaf_sv_v2/benchmark.csv | Both modes, measured branch rows for synthetic JPEGs |
| Figure 2 | qaf_sv_v3_1/means.csv | Mode B, cal_clean, 2%, five visual conditions |
| Complete diagnosis | qaf_sv_v3_1/phase2_audit.json plus the v3.1 CSVs above | All scenarios, modes, protocols and levels |

The original manifests are `evidence.sha256` in qaf_sv_lite, qaf_sv_v2, qaf_sv_v3/diagnostics
and qaf_sv_v3_1. The sealed Phase 2 inventory additionally covers the v3 root audit.
`verified.json` includes the recursive protected file inventory. Point estimates are
equal-weight fold averages. Confidence intervals retain the original paired cluster draws.
Missing pairs are N/A. No marginal intervals were combined to derive a paired interval.
Raw comparisons use absolute tolerance 1e-12 and zero relative tolerance. Display values
use fixed-point formatting with three decimals, with percentage conversion before rounding.
The new manifest covers the bundle files except itself.

Use Python 3.12, the project package in editable mode, PyTorch, torchvision, OpenCV,
Pillow, scikit-learn, pandas, pyarrow, NumPy, Matplotlib, threadpoolctl and pytest.
Run `pytest -q` and `python scripts/verify_paa_bundle.py` to check the full workspace.
The verifier runs the tests by default. Use `--aggregates-only` for a public report-only
check without private inputs. LaTeX fragments use table*, booktabs and graphicx with
the Springer sn-jnl template. Import each fragment once. Vector PDFs are the print
masters and PNGs are 300 dpi.

## Remaining work

- **Q5 — AWAITING_REAL_JPEGS.** Run `python scripts/bench_real_jpeg_q5.py --jpeg-dir /path/to/authorized-images`
  only with independently sourced camera JPEGs. Keep files outside Git. Supply consecutively
  ordered event frames for each K, checking grouping boundaries. The harness reads disjoint
  batches of two or four sorted frames. Missing natural branches have zero measured runs
  and N/A percentiles. The no-trigger and complete-outage controls skip file access.
  An image-based hard fallback includes file reads, decode, quality and the hard check.
  OOD fallback adds preprocessing, pretrained MobileNetV3-Small and PCA/qV. The accepted
  path stops at the fusion handoff. No surrogate IMU, fusion-head or system latency is reported.
  Each observed path and K uses one CPU thread, 20 warm-ups and 200 measured events after
  untimed classification. The harness uses warm OS file cache, verified local ImageNet
  weights, and the locked fold-zero camera object for the matching mode. Local checkpoint
  access is required only for real Q5 measurements. Temporary test JPEGs are excluded.
- **Q4 / CCD — HOLD_LICENSE.** No acquisition or processing.
- **PDF v1 — HOLD.** M1 remains the default. v3.1 is an internal exploratory study.
  External validation and a submission check are outstanding. This package is not ready
  for submission.
