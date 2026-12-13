# P03-F results and R3 feasibility • 2026-12-13

**The primary reversal did not recur in the three evaluable ISO files. Confirmation is inconclusive for the 25-file set.** The fixed window excluded 22 files. There is no basis for promoting the DEV finding to a general collision-detection result. The separate physical model passed numerical verification but lacks a defensible reference for producing longer crash trajectories.

## One prospective execution

[Protocol](P03_F_FIXED_CORPUS_PROTOCOL_20261213.md) at `92f4c9df7a55365927ca50b7e4601c88adef12b9`. [Preflight definitions](P03_F_FREEZE.md) and [frozen evaluator](https://github.com/TruongTQ261531/RAS-Crash/commit/6766403bad03c5058e75b47cc38034df1a72a7f4) were on main before any ISO transfer. Configuration SHA-256 `d0c91e33b3a489305cbfed21bfc9c8abe94e64467fe94ca6ee82fdd6e423bc74`. The evaluator checked its parent, clean checkout, IDs, hashes and versions. All 48 cloud tests passed before transfer, including six synthetic and metadata tests. Synthetic smoke outputs matched in repeat runs on the same revision.

[Execution receipt](p03f_receipt.json) records 13:21:55 UTC before the first transfer through 13:22:33 UTC, zero resumes and no reported transfer errors. Elapsed 42.04 s including DEV checks, CPU 4.72 s, peak RSS 169,124 KiB. Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, pandas 2.2.3. No second ISO execution or outcome-driven adjustment. The two additional offline receipt tests brought the cloud suite to 50 passes. CI with base packages skips research-only dependencies.

Source attribution: Philipp Rodegast, Steffen Maier, Jonas Kneifl and Jörg Fehr (2023), [DaRUS motorcycle simulations v1.0](https://doi.org/10.18419/DARUS-3301), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Derived aggregate timing, eligibility and signal statistics only. [Manifest](DARUS_3301_v1.csv) remains the historical partition. ISO is now observed and closed. testData was never requested.

### File accounting

[All 25 dispositions](p03f_files.csv) cover 6,060,397 bytes and 5,847 rows. All passed original-size and delimiter-normalized MD5 checks, finite Time, signed MotoBody_linaccX and CrashLabelML, 0.5 ms cadence within 1 µs, and a unique latched 0→1 transition. All 25 response SHA-256 values were distinct and absent from DEV. No within-file duplicate time/X/label triples.

- 22 files have exactly 100 samples starting with the first positive, ending at +49.5 ms. The protocol requires 101 through +50 ms. Seven of these also have fewer than 50 pre-contact samples. There was no padding, deadline substitution or rescue analysis.
- Only 172603, 172612 and 172620 qualified (3/25, 12%). No whole ISO trace length matches a DEV run length (151, 3901 or 4001). The frozen numerical equality check on qualifying files found no exact signed-X trace or crop matches with the verified 300 DEV runs and their specified crops or with each other. Excluded files have no valid crop and were not scored or entered into the numerical crop screen. Blank fields mean unevaluated.
- All three qualifying files shared at least one exact pre-contact acceleration value with another qualifying ISO file. None shared one with DEV contact prefixes. Dropping shared prefixes leaves zero cases, so that sensitivity is unestimable. A shared sample alone does not prove duplicated events. Scenario lineage remains unknown.

### Threshold-free endpoint

At 200 Hz, ±2g and 41 taps, A is the largest interior absolute jerk after clipping then filtering, B after filtering then clipping. Each phase 1–9 contributes eight interior scores. Each direction is a file-level indicator across those phases.

| ISO file ID | Any A > 1.1 B | Any B > 1.1 A | Both | Phase spread |
|---|---|---|---|---:|
| 172603 | No | Yes | No | 0.177379 |
| 172612 | No | Yes | No | 0.140973 |
| 172620 | No | Yes | No | 0.171626 |

Zero confirmed reversals among 25 designated files, **0/3 evaluable** versus exploratory DEV 23/180. The 22 exclusions are unknowns. Spread of (A−B)/(A+B) across phases had median 0.171626 and maximum 0.177379. All three supplied additional history and retained exactly the same interior features (maximum absolute change zero, 0/3 reversals). This follows from complete FIR support on identical timestamps. It does not demonstrate robustness to arbitrary streaming starts.

### Frozen secondary alarms

[Per-file counts](p03f_alarms.csv) include mean, any and all-phase results. Paired entries list clipping before filtering first and clipping after filtering second. Counts of phase opportunities describe the same three files repeatedly.

| Rule | 50 ms timely phases, before / after | Files with any hit | Files with all hits | 12 ms late phases | No crossing through 50 ms |
|---|---|---|---|---|---|
| Local jerk | 30/30, 25/30 | 3 / 3 | 3 / 0 | 30 / 25 | 0 / 5 |
| Matched peak | 30/30, 30/30 | 3 / 3 | 3 / 3 | 30 / 30 | 0 / 0 |
| Shared jerk | 14/27, 22/27 | 2 / 3 | 0 / 0 | 14 / 22 | 13 / 5 |

No 12 ms timely hits, no missing opportunities, no early alarms and no two-direction alarm reversals at either deadline. Early alarms are structurally impossible because the first score arrives at 0–4.5 ms relative to the label. Local versus shared jerk counts change which order has more hits, under different DEV calibration and phase sets. No independent normal risk estimate, general detector ranking, population confidence interval or smartphone timing claim follows.

## R3 • Separate DEV-only assessment

Reproduced `node docs/research/P02_11_contact_smoke.js` on Node v24.24.0. [Smoke results](r3_smoke.json) include 27 stiffness/speed/damping settings and 81 RK4 integrations. Maximum relative energy, momentum and impulse residuals were 4.07e−6, 3.87e−15 and 3.03e−15 at 0.125 ms. Largest 0.25→0.125 ms duration and final velocity-change differences were 1.26e−7 s and 8.07e−5 m/s. Elastic duration error stayed within 2.64e−11 s. The small maximum restitution overshoot of 5.73e−8 is numerical.

At 300 kN/m and 10 m/s, increasing damping parameter from 0 through 0.2 to 0.5 shortened contact from 75.88 through 71.70 to 67.14 ms. Full velocity changes were −17.50, −15.37 and −13.53 m/s. Peak magnitude was nonmonotone (362, 297, 362 m/s²). The 1-D law scales peak with speed and square root of stiffness at fixed damping parameter, while duration scales inversely with square root of stiffness. These are properties of the assumed two masses and compression-only damping.

[Reference code](../../scripts/r3_dev.py) runs from the repository root with `python scripts/r3_dev.py "$DEV_DIR"`. It verifies the training file digest and uses only the 180 existing contact stretches. Analytic compression to zero relative speed followed by elastic unloading gives an independent arithmetic check on the three numerical examples (maximum duration difference 3.17e−9 s or less). [Results](r3_dev.json) compare the original 27 settings over the same inclusive 0–50 ms grid at 2 kHz. No parameter fitting, ISO inputs or generated trajectory release.

| Measurement | DaRUS DEV | Original model |
|---|---:|---:|
| Median absolute peak, m/s² | 206.82 | 313.74 |
| Peak range, m/s² | 11.41–19404.74 | 85.85–941.24 |
| Median peak time, ms | 37 | 22 |
| Median signed acceleration integral, m/s | −2.45 | −11.05 |
| Signed integral range, m/s | −12.32 to +9.01 | −26.25 to −2.77 |
| Both acceleration signs present | 172/180 | 0/27 |

The sign check counts even tiny fluctuations. Median absolute net area divided by total absolute area is 0.991 in DEV versus 1 in the model. DEV absolute mismatch between integrated body X acceleration and reported X velocity change ranges up to 5.86 m/s (median 0.0099). Without a verified common point, axis, rotation and gravity convention, the integral is only an impulse-per-mass proxy.

The latch records onset, not separation. Nonzero front/rear wheel–car force is an offline support check only. It appears in 158 clips, already active at onset in 117 and active at the last tick in 145. Only seven have observed support bounded away from both edges, with first-to-last spans of 0–31.5 ms. Four clips show multiple runs. This cannot time whole-vehicle contact. Model contact spans 38.77–131.42 ms, exceeding 50 ms in 18/27 settings. Configuration, impact geometry, vehicle compliance and suspension are unmatched. Neither the distributions nor their discrepancies validate physical parameters.

**Simulator boundary.** Direct Python import failed (pychrono absent) and no conda, mamba or micromamba executable was available. The [official bindings](https://projectchrono.org/pychrono/) are BSD-3 and [official installation](https://api.projectchrono.org/pychrono_installation.html) uses conda. A second solver cannot resolve the absent physical reference. No additional installation, third-party assets or claim of a successful PyChrono run. The original headless model alone was executed.

## Decisions

1. **R2-F scientific contribution: insufficient.** Keep the descriptive phase study and this prospective null observation. Coverage and the empty prefix sensitivity preclude a supported recurrence claim. No external validation, naturalistic traffic-crash inference or handset performance.
2. **R3: numerical pass, physical NO-GO.** Contact duration is mostly censored, sensor frames and physical parameters unverified. Generating long trajectories as validated evidence is unjustified.
3. **Self-supervised multimodal recovery: NO-GO.** The aligned long views and credible normal/control mechanisms are missing. Two transforms of the same latent simulation would not establish independent sensing. No R2b training or full P03 freeze.
4. **Q3 and Q2: not submission-ready.** Archive the bounded negative result and reproducible methods. Neither a new detector nor a robust new physical effect is established. Close both routes under the present scope without further ISO analyses.
