# Face-specific transfer in an accelerometer array

Start with [the manuscript](paper/article.pdf), its [supplement](paper/supplement.pdf), the [current Vietnamese report](upgrade/BAO_CAO_IG_CFD.md) or the [internal challenge review](REVIEW.md). The successful experiment concerns correspondence and vertical angular acceleration over six recording excerpts. The earlier two composite checks failed. The batch rate estimator did not beat a strong offline control. No release, submission or hardware-cause claim is authorized.

## IG-CFD extension

Read CHECKPOINT_FINAL.json and upgrade/BAO_CAO_IG_CFD.md first. The original MAGF-ID decisions and all 28 exposure labels remain in force. Results of the independent MIMU4444 correspondence screen are conditional on the nominal corner table of one board. The additional translation screen applies to a separate simulation run only. No submission or algorithm promotion follows.

The original manuscript, prior reference matrix, checkpoint and evidence index are in legacy/. Its original_evidence.sha256 refers to the previous package. Use the root evidence.sha256 for this revision. The old temporal.py and test_science.py are protocol-locked. The separate clock audit and new suite live in support_clock.py and upgrade/test_science.py. No protocol lock was rewritten.

## What is reproducible

The supplied archive contains numerical code, all three evaluation protocols, manifests, per-record tables, solver histories, processed reference and acceleration contrasts, time-aligned face arrays, checks and LaTeX sources. It omits complete source CSVs, navigation traces, earlier private ZIPs, unrelated research artifacts and the old optimizer starts. It is a private research handoff. Relative paths below start at the directory containing this file. Use a clean copy. Avoid running individual legacy acquisition or analysis scripts over the original outputs.

On Linux, use Python 3.12 (measured with 3.12.14) and the packages listed in requirements.txt. For a new environment with package access, install dependencies once with `python3 -m pip install -r requirements.txt`. All verification runs below are offline. Do not use Python optimization flags, which disable checks.

```bash
sha256sum --quiet -c evidence.sha256
bash verify_offline.sh
```

The SHA-256 file covers every member except itself. It is created at packaging time. The earlier protocol checksums are separate. The verification run reads saved arrays, recomputes the primary findings, checks all optimization certificates, compares decisions and summaries, executes the legacy and extension suites and regenerates the TeX data inputs and figures in a temporary directory. It requires no permission to access private records. The raw checks also derive the two reference tables directly from the input recordings. Underlying layouts are tested by independent formulas in crosscheck.py and independent.py. Re-running an analysis by its authors cannot establish replication by a separate research group.

For a different interpreter, set PYTHON_BIN to its full path. A missing module produces an installation hint before the computation starts. The verification reads every saved trial and recalculates aggregate errors and decisions. To regenerate both complete random experiments in a disposable directory, add --full to the command above. replay_simulation.py is also available separately. The pinned versions and one-thread BLAS settings are important. See upgrade/logs/install.log for the full tested installation. Bytewise plot reproducibility also depends on font and renderer versions.

## Second source and reproducibility boundaries

The source of the MIMU4444 measurements is Håkan Carlsson and colleagues, [Self-Calibration of Inertial Sensor Arrays](https://doi.org/10.1109/JSEN.2021.3050010), [author repository at the locked revision](https://github.com/hcarlsso/Self-Calibration-Inertial-Sensor-Arrays-BCD.jl/tree/2f2a8b179882f05b2343e1be6e861af50d583b3d). See upgrade/mimu/LICENSE for the MIT notice and REAME.md for the original measurement documentation. The derived arrays retain calibrated acceleration and time, without gyro scoring. The original 10 HDF files are outside this archive. Their names, sizes and Git blob IDs are in locks/mimu_source.json and their byte hashes in locks/mimu_inputs.sha256.

The following commands are optional. Only the first accesses the network. It requires permission to retrieve the original measurements. The second verifies and parses an existing private directory. It does not refit any method on the motion phase. The last command checks both sources offline, using the MAGF-ID input directory described below.

    python3 -B get_mimu.py /private/mimu
    python3 -B mimu.py /private/mimu
    bash verify_raw.sh /private/new-input-directory /private/mimu

A third argument to verify_raw.sh can point at the original 12 NPZ cache files in locks/rate_input.sha256 for exact replay of the spectral inputs. Without that cache, verify_offline.sh uses the packaged time-aligned rate traces. get_mimu.py is never called by the validation scripts. The independent board and conditional error screen have separate locks. See HARDWARE_REPLICATION_PROTOCOL.md for a future blind mounting check.

## Rebuild from authorized source inputs

Source credit goes to Zeev Yampolsky and colleagues, *Multiple and Gyro-Free Inertial Datasets*, [data DOI](https://doi.org/10.6084/m9.figshare.26927089.v1), [dataset paper](https://doi.org/10.1038/s41597-024-03917-6), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See logs/attribution.json for creator and rights metadata. This study used the [pinned research copy](https://github.com/ansfl/MAGF-ID/tree/4db09264c293d72406af65f0851509bd34dc2f2e). The DOI metadata provides the license. File identity was checked against Git for full files. The two hosts were not compared exhaustively. Changes include selection, conversion to SI, subtraction of stationary means, resampling, differentiation, filtering, comparison of two label conventions and export of derived signals. No endorsement is implied.

The exact paths, byte ranges, blob IDs, sizes and SHA-256 digests are in source_index.csv. inputs.json and face_inputs.json give the ordered sensor sets. Full recordings use eight DOT files and one MRU file each. The six excerpt sets each use only eight finite byte ranges. Their full blob IDs are metadata only. Their range digests and lengths were verified. A reader with a permitted MAGF-ID checkout can prepare a new private directory outside this project as follows.

```bash
python3 -B local_inputs.py /path/to/MAGF-ID /private/new-input-directory
python3 -B replay.py /private/new-input-directory
python3 -B replay_checks.py /private/new-input-directory
```

The local adapter symlinks only the selected full files and copies only the declared ranges. No full clone is required if the selected files are available locally. In the original executor the input directory already exists at /workspace/scratch. Use the two replay commands with that path directly. Both replays check the protocol locks and run in a fresh temporary tree. They translate only absolute storage prefixes in disposable script copies, preserving numerical implementation and source locks. Four worker processes, one BLAS thread each. Full replay does not need old checkpoints. The optional continuation in devopt.py is a distinct historical diagnostic requiring the two original ST-NoEnd starts. Its stored traces are in logs/newton*.csv.

The main replay compared 78 regenerated CSVs at absolute tolerance 1e-10 with zero relative tolerance, the three decisions, and convergence flags and accepted update counts. It independently re-read each waveform source. replay_checks.py additionally tested exact time support, margins to a reference tie and the MRU-P face decomposition. It compared two CSVs and two TeX tables byte-for-byte. See logs/replay.log, logs/replay_checks.log, logs/verify.txt and logs/raw_validation.log. Timings, PDF metadata and CPU-dependent condition estimates are not replay criteria.

## Manuscript

Use a separate working copy with a TeX Live installation, pdfLaTeX, BibTeX and pdfinfo. After extracting and verifying the archive, run the following in that working copy.

```bash
export SOURCE_DATE_EPOCH=1770000000
python3 -B bibliography.py
python3 -B displays.py
python3 -B verify_paper.py
bash paper/build.sh
```

The supplied radius and cross-reference tables are produced by the auxiliary raw-data replay. Numerical results are unchanged by compilation. PDFs and auxiliary logs can acquire new dates, so a rebuilt directory is no longer byte-identical to the delivery. The local Springer Nature class and bibliography style were recovered from the historical project. Confirm current journal policy, rights and author declarations before any external release. The bundled draft contains explicit author placeholders.

## Evidence map

| Question | Sources |
|---|---|
| What was preserved? | inventory.py, logs/history.json, logs/history_after.log and CHECKPOINT_1.md |
| What was selected before scoring? | DATA.md, CONFIRM.md, REPLICATION.md, FACE_STUDY.md and their SHA-256 locks |
| Which implementation changed during development? | logs/ml_pre_patch.py.txt, logs/confirm_pre_patch.sha256, logs/ml.patch and logs/patch.txt |
| What was learned about the optimizer? | solver.py, temporal.py, devopt.py, logs/devopt.log, results/*/*/{figure,registered}.json |
| How did the first and second evaluations fail? | tables/verdict.json, replication_tables/verdict.json, per-record mechanism.csv, logs/schema_RH4.json and logs/RH4_repair.log |
| Which measurement passed? | faces/results.csv, faces/decision.json, faces/secondary.csv and logs/face_independent.txt |
| What is post hoc? | tables/cross_instrument.csv, tables/measurement_checks.csv and the non-primary rows of faces/secondary.csv |
| Which methods and layouts were compared? | tables/rates.csv, spatial.py, ml.py, temporal.py, hypothesis.py and replication.py |
| What was actually reviewed? | novelty.csv, paper/sources.bib and REVIEW.md |

The original source and analysis locks use local SHA-256 receipts without external timestamping. The history check is specific to the original workspace. Failure logs remain deliberately visible. logs/verification.log records an initial audit launched before CB2 was complete. logs/reserve_download.log records a rejected file. Later complete checks are separate.

The original Vietnamese report predates IG-CFD. That historical report can be rebuilt from the project root with Python using build_vn.py, Pandoc, XeLaTeX and Noto Sans after generating the plots. The file is paper/report_vn.pdf.
