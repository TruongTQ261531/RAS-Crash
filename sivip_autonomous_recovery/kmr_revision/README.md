# KMR-Select revision

Start in sivip_autonomous_recovery/kmr_revision after extracting the entire bundle. This folder is the new track. The enclosing directory retains its IG-CFD checkpoint and historical decisions. Read BAO_CAO.md, paper/article.pdf, paper/supplement.pdf and decision.json together.

## Current decision and evidence

The main API is kmr_final.run. The one-command hardware example in HARDWARE_REPLICATION_PROTOCOL.md calls it. kmr_select.run is the frozen pre-veto ablation. All original observational labels are unchanged, including abstentions. gate_records.csv and gate_joint.csv verify this. The frozen mc.csv.gz contains the original M1. The G rows in gate_trials.csv.gz are the new M1. gated_evidence.py merges the two under the names M1-base and M1. No new random trials were used. REVISION_LOCK.md and the revision_lock and downstream digests record the local protocol. Do not use the earlier kmr_core results as independent observations.

The 96-row decomposition.csv uses raw acceleration only and covers the 24 designs for each of two methods and two records. To recompute it, run python3 compression.py with /workspace/scratch/kmr/signal populated. A separate CLI option for this path is given below. rate_records.csv is paired by key. The rate_traces.json logs local convergence. sign.csv reports the post hoc signed-versus-magnitude check. No estimates were sign-corrected. The article reports both recording medians and timestamp-pooled errors. Only the revised abstract, tables and S4 in this directory should be used for the new draft. D1–D4 are display aliases only.

## Offline verification

Use Python 3.12 with ../requirements.txt, a TeX Live installation with pdflatex, BibTeX, pdfpages and Latin Modern, Poppler tools and GNU coreutils. The class and BibTeX style are bundled. Run

    bash verify.sh

This checks parent and child SHA-256 manifests, the ordered protocol receipts, ten tests, historical shake correspondence, empirical and simulated outcome tables, direct permutations and the figure arrays. It rebuilds the summary, figures, TeX tables and PDFs in a disposable copy, then compares bytes. The build uses a fixed source date. Different TeX and font versions may alter PDF bytes. The archived layouts.pdf and historical.pdf are source inputs to this build. No remote calls or raw data are required. This is a stored-evidence and typesetting check.

## Data and full replay

The parent includes the ten previously exposed MIMU4444 arrays and the associated MIT license. MAGF-ID is credited in EXTENDED_MAGFID_PROTOCOL.md. The new download receipt covers 140 files. No raw MAGF-ID CSV, GNSS coordinates or private prepared streams are included. The extension supplies the two illustrated records as time-relative trace arrays. The parent includes its own published analysis inputs and receipts.

For replay work from a disposable extraction. Keep the original package sealed. Use a root R with straw/CONF_ID.csv for legacy records and autodata/KEY_ID.csv for other prior records per ../inputs.json. Use kmr/raw/KEY_ID.csv for the 14 new records per extended.json. CONF, KEY and ID are the configuration, record key and file id, respectively. All files use the pinned repository paths, byte lengths and Git blob digests. For an authorized online acquisition of only the new records, acquire.py expects R=/workspace/scratch and an existing /workspace/scratch/kmr directory. In a disposable copy move raw.sha256 aside first, since the downloader exclusively creates that receipt. Compare it to the saved original. No acquisition is part of verify.sh.

Set R to the absolute cache root and run the following from the disposable kmr_revision directory.

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
    root=$PWD
    (cd "$R/kmr/raw" && sha256sum -c --quiet "$root/raw.sha256")
    python3 prepare_extended.py "$R"
    (cd "$R/kmr/signal" && sha256sum -c --quiet "$root/signal.sha256")
    python3 real.py "$R/kmr/signal"
    python3 direct.py "$R/kmr/signal"
    python3 evaluate_full.py "$R/kmr/signal"
    python3 monte.py
    python3 compression.py "$R/kmr/signal"
    python3 check_gate.py "$R/kmr/signal"
    python3 downstream.py "$R/kmr/signal"
    python3 rate_check.py "$R/kmr/signal"
    python3 summarize.py
    python3 validate.py "$R/kmr/signal"
    python3 displays.py
    python3 analysis_tables.py
    bash paper/build.sh

Compare decompressed simulation rows because gzip headers may vary. The signal manifest covers 36 pairs of independent files for acceleration inputs and reference-only scoring. The independent QR check in validate.py uses the acceleration arrays. New code never selects a mapping using the reference streams. See HARDWARE_REPLICATION_PROTOCOL.md for prospective acquisition.

## Evidence map

- EXTENDED_MAGFID_PROTOCOL.md and extended.sha256 freeze sources and criteria locally. The other locks cover implementation, clock exception, prepared inputs, assignment decisions and direct injections. This is a local sequence of hash receipts without a third-party timestamp.
- prepare.log retains the original clock failure. CLOCK_EXCEPTION.md and prepare_extended.py isolate RN0–RN3 before measured assignment. Column primary_clock governs eligibility. support.csv, clock_exception.csv and sync.csv retain coverage and exclusions.
- decisions.csv holds diagnostic top ranks and actual decisions. Only label is actionable. A value of -1 withholds. full.csv is per-record common-support scoring. metrics.csv summarizes paired gains. conditional.csv uses working anchors only. No surveyed mapping truth can be inferred from a disagreement.
- direct.csv checks stress.csv by explicit input reordering. mc.csv.gz holds all simulation rows. curve.csv, snr.csv and motion.csv separate margin, SNR and motion effects. first_counterexample.log retains the failed unqualified uniqueness check. test_kmr.py encodes its corrected conditions.
- history_after.log, audit.log, direct.log and build.log record the completed checks. unit.log is the original six core tests. verify.sh additionally exercises the prospective interface. The revision adds three gate tests. See the delivered verification log for the clean extraction.
