# KMR-Select technical revision

Start with BAO_CAO.md, manuscript/main.pdf and supplement/supplement.pdf. Private review artifact. Parent repository d6c1edace65b804a3ef53725e8766b0b47175baa. The historic R2 sources, simulations and measurements stay separate. No approval to submit or redistribute raw measurements is implied.

## Verifying the release

Use Python 3.12 with requirements.txt, TeX Live including pdfLaTeX and BibTeX, Poppler and GNU coreutils. In the extracted root run

    sha256sum --quiet -c SHA256SUMS
    bash verify.sh

This checks source locks and outputs, executes the numerical tests, regenerates Tables 5–8, numerical summaries and two new vector figures in a disposable copy, and checks the built PDFs. Byte-identical PDF checks target the original TeX, font and Matplotlib environment. The other TeX inputs, Tables 1–4 and original figures are retained inputs from the previously audited release. Building the article alone needs only bash build.sh in the source package.

To rerun every simulation without sensor files or network, use

    export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
    python -B src/replay_simulation.py

This regenerates each trial and compares the ordered rows with the stored outputs. It checks categorical decisions exactly and continuous columns at CSV precision (atol 1e-12, rtol 1e-10). It never overwrites a simulation. The two supplemental designs deliberately reuse nuisance draws across conditions. Do not add their rows to the primary sample size. CSV state 'rolling' denotes periodic pitch around y.

## Evidence map

* PROTOCOL.md, RATE_LOCK.md, GUARD_LOCK.md and records/*.sha256 document the order of decisions. These local locks are not externally timestamped registrations.
* records/gate_trials.csv.gz and original_margins.csv concern earlier analyses. results/fresh.csv.gz and results/fresh_summary.csv describe the new grid. A decision of -1 means abstain, truth -2 means no identifiable target. In paired.csv only discordant outcomes enter the exact two-sided test. The p-values are descriptive and not adjusted for multiplicity. A displayed zero for extreme tail probabilities can be floating-point underflow.
* results/stress_slices.csv separates passed_veto counts from final errors. The secondary upper-face experiment has its own guard.csv.gz, guard_summary.csv and guard_real.csv. The secondary screen never changes the original Dual column. diagnostic_decision.json covers the narrow original regression criteria only.
* results/observed.csv uses source identifiers plus publication aliases. joint.csv contains every joint transformation. record_intervals.csv uses all-or-none success per recording for the joint challenge. MIMU4444 has one board. The saved calibrations use 20 static poses. Lower agreement is relative to the stated comparator. No physical wiring was inspected.
* results/branches.csv is the acceleration-only solve ledger. In TT*.npz arrays 0 and 1 are the independently optimized original and opposite starts. branch_lock.json binds those data before reference scoring. rates.csv uses the synchronized times only. selected denotes the skew rule. consensus.csv and objective_only.csv are separate retrospective decisions. TT1_mechanism.csv includes reference samples for diagnosis only. filter_audit.csv decomposes the signed forward update. Input hashes for this workspace are in records/input.json. The after check is in results/integrity.json.

## Optional replay from authorized measurement caches

The bundle provides saved predictions and parsers without raw board signals or the original full recordings. These inputs are not required by verify.sh. Do not run measurement stages in the reference bundle. Use a separate copy with an empty results directory. Input paths below match the original Linux workspace.

MAGF-ID provenance, calibration and coordinate conventions are in DATA_AND_SCOPE.md. records/inputs.json and extended.json give the original source names, sizes and Git blob IDs. The archived prepare_extended.py expects those manifests one directory above and in its working directory respectively. It reads known local files under the supplied base in straw, autodata and kmr/raw, checks Git blobs and builds kmr/signal. src/probe.py expects /workspace/scratch/kmr/signal. The gyroscope files ending _ref.npz are used only in score_rates.py. For MIMU4444 the source list and SHA-256 are in records/mimu_source.json and mimu_inputs.sha256. With permission, put the official IMU_positions.csv in upgrade/mimu and run records/mimu_parser.py's parse(path) with src on the Python import path from the parent directory. Save its dictionary as exp_N.npz under upgrade/mimu alongside the revision directory. Confirm units and exact input hashes against records/input.json before attributing any differences to the method.

With the caches mounted in the same layout, run python -B src/real_eval.py, then python -B src/branch.py, python -B src/filter_audit.py, python -B src/score_rates.py and python -B src/consensus.py. The branch script hashes both starts before rate evaluation. src/sim.py and src/safety.py write the simulation ledgers in a new working copy. Finish with src/report.py, src/figures.py and bash build.sh. Neither registration nor selection reads MEMSense data. The six admitted identifiers are historical synchronization choices.

DATA_AND_SCOPE.md, HUMAN_CHECKLIST.md, REF_VERIFICATION.csv and audit/ carry the original source checks. Historical paths beginning work/ refer to the parent R2 release. The active registration source is src/kmr_select.py. Code and report packaging does not imply that current publisher instructions or experimental data rights have been confirmed.
