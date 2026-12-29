# Data, coordinates and scope of comparison

## MAGF-ID

The source is Yampolsky et al., [Scientific Data 11, 1080](https://doi.org/10.1038/s41597-024-03917-6), [Figshare version 1](https://doi.org/10.6084/m9.figshare.26927089.v1), and the [GitHub snapshot](https://github.com/ansfl/MAGF-ID/tree/4db09264c293d72406af65f0851509bd34dc2f2e). DataCite's version-specific rightsList says CC BY 4.0. The Figshare API lists MAGF_ID_code_Data.zip as 1,581,124,263 bytes (1.473 GiB or 1.581 GB). The size is metadata, not a claim that the archive was downloaded here. Credit the authors and cite both identifiers for reuse. We include derived statistics and relative-time traces.

Figshare describes 45 hours. The publication separates driving (35 h) and turntable (10 h). The pinned GitHub introduction describes the mobile subset as 35 h. The [earlier version](https://arxiv.org/pdf/2403.15494v1) describes 47.14 h of recording before trimming stationary intervals to 35 h of driving. Adding that duration to turntable time or treating it as a remeasurement of the released total would mix definitions.

| Table I of the earlier version | MRU-P | DOT |
|---|---:|---:|
| Sampling frequency (Hz) | 100 | 120 |
| In-run accelerometer stability (mg) | 0.005 | 0.03 |
| In-run gyroscope stability (degrees/h) | 1 | 10 |

The earlier PDF itself prints 120 mg/√Hz for the DOT acceleration noise density. The problematic value therefore cannot be attributed solely to PMC conversion. No unit correction was inferred. That entry was excluded from calibration. The sensitivity experiment uses the specified 0.00912 m/s² SD as an assumption, not an independently certified specification.

Only the eight DOT corners inform registration. The comparison reference on MC1 is a MEMSense IMU3025. The other MAGF-ID reference is MRU-P. Positions come from work/kmr_select.py. File mappings are in inputs.json and work/extended.json. work/prepare_extended.py reads DOTs 9, 10, 11, 15, 5, 7, 8 and 12 in order. No absolute civil timestamps, coordinates or new reference estimates are needed for the offline audit. D1, D2, D3 and D4 are display aliases of C0, R0, C1 and R1. The equipment configuration called C1 is separate.

## MIMU4444

The exact [repository directory](https://github.com/hcarlsso/Self-Calibration-Inertial-Sensor-Arrays-BCD.jl/tree/2f2a8b179882f05b2343e1be6e861af50d583b3d/experimental_data/calibration) contains exp_1 through exp_10, each with measurements_static_and_dynamic.hdf. See mimu_source.json for per-blob IDs and sizes. The repository's REAME.md and IMU_positions.csv identify the device, 62.5 Hz sampling and the eight corner units. Their nominal positions are all combinations of ±9.45, ±9.45 and ±1 mm. Static alignment precedes the supplied dynamic intervals. Ten nominal identity checks on one board yielded zero M1 changes. The 240 lower injections and 40 joint orientations derive from the same ten recordings.

The software accompanies [Carlsson, Skog and Jaldén](https://doi.org/10.1109/JSEN.2021.3050010). The associated [array geometry study](https://doi.org/10.1109/JSEN.2021.3090273), Fig. 1 and accompanying text, describes a 32-IMU two-sided board and underside package rotation of 180° about y=x. [Skog et al.](https://arxiv.org/pdf/1509.06494) describe a 32-unit platform and refer to OpenShoe. Distinguish the two 4×4 faces from the four corners per face actually recorded. The exact commercial “Osmium” designation, serial identity across papers and vendor provenance of these recordings remain REQUIRES_HUMAN_VERIFICATION.

The [pinned MIT notice](https://github.com/hcarlsso/Self-Calibration-Inertial-Sensor-Arrays-BCD.jl/blob/2f2a8b179882f05b2343e1be6e861af50d583b3d/LICENSE) names Håkan Carlsson (2021) and refers to software and documentation. Recording-specific rights remain REQUIRES_HUMAN_LICENSE_CONFIRMATION. No HDF data or board streams accompany this package. audit/LICENSE is a copy of that repository notice, not a blanket license for this bundle.

## Limits on the novelty argument

The comparison concerns a known rectangular corner dictionary and signed skew–trace transfer under reindexing. It makes no claim of a priority date, better performance than all registration algorithms or causal diagnosis of wiring. The citation keys below index REF_VERIFICATION.csv. Full-text availability and technical verification are separate from DOI resolution.

| Works or source passages | Question separated from the present test |
|---|---|
| skog, field §2, naa | Kinematics and inference for a given set of offsets. Here the mapping of streams to offsets is itself tested. |
| smimu, experimental section with pairs {12,9}, {5,11}, {7,15}, {8,10} | These pairs agree with the drawing. This check does not reconstruct the authors' software or ascribe a fault to it. |
| unc Fig. 1, yang motion degeneracy analysis, carl software | Continuous positions and observability differ from the correspondence to named slots. Known motion or priors can remove the unrestricted affine ambiguity. |
| micro Eqs. 6–9, tune and gauge author versions | Integration and branch checks, virtual-frame construction and truncation effects are distinct from testing a finite assignment. Signed recovery can remain ambiguous after registration. |
| unlab, liang Thm. 1.1, slaw, peng, icml, upca | Compare generic design recovery, sparse permutation, transformation families and low-rank models with an exact stabilizer in a particular deterministic design. No sample threshold from these models was used here. |
| koka Thm. 1, cross, spectral rigid matching example | Sparse channels, subspaces and matching with translation removal are relevant alternatives. This experiment checks rigid-field spectra after intercept removal. |
| toepl Thm. 8, detect Thm. 1.2 | Structured sensing and detecting an unknown shuffle are separate questions from selecting one orientation under a specific motion condition. |
| hoff, beckreg | The spectral distance is derived in the article. Beck and Eldar's paper concerns bounded-noise regression. It is not used as proof of the projection lemma. |
| yangchen, chang, lu, de, nie, distill, pan and publisher versions still under review | Bibliographic context only. No performance comparison, equivalence ruling, or exclusion from prior art follows from inaccessible texts. |

Crossref and author-version receipts are in source_receipts.json and sources2.json through sources10.json. A successful HTTP response containing only a challenge page does not count as a retrieved paper. Failed queries remain recorded. No institutional access was bypassed.
