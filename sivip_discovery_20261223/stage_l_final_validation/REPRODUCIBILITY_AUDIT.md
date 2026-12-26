# Reviewer instructions and reproducibility boundary

**Option B.** This package reproduces the derived audit offline. Raw replay requires the full repository at 2834010a634927215c91c7e79248ecea2032dade and authorized external inputs. No raw replay, new data authorization or independently verified clock history is claimed.

## Derived entry point

Check the external SHA-256 before extracting. From the extracted root with CPython 3.12.14 on Linux x86-64, use an environment with requirements.txt already satisfied, or provision the listed packages separately. The verification itself requires no network.

~~~sh
cd sivip_discovery_20261223/stage_l_final_validation
python -I -B verify.py
~~~

Run without optimization. A nonzero exit is failure. Expect 11 named solver functions, 210 prospective and 112 Study 2 comparisons, 92 gaps, 96 ordering changes, 80 pair reversals, two expected violations of latency invariance and 18 regenerated files. The script compares their contents including the numerical negative probes, checks the manuscript fragments and verifies both manifests relative to the extracted root. The PDF is hash-checked. To compile a reading copy use sh manuscript/build.sh with latexmk, pdfLaTeX, BibTeX and TikZ (TeX Live). Recompiling in a different toolchain can change the PDF digest. Use a separate copy for compilation.

The clean-room run uses an extracted ZIP, CPython isolated mode, a fresh venv with only the pinned packages copied from the provisioned installation, and a stripped environment. It tests separation from the working tree, not installation from a new package index. CLEANROOM_RECEIPT and the ZIP digest are external to avoid circular hashes. To rebuild in the full repository use inventory.py, audit.py, mechanisms.py, exhibits.py, manuscript/build.sh, isolate.py and package.py from Stage L. Packaging utilities and protected-repository hashes are outside the reviewer ZIP.

## What the earlier package can verify

Stage K ZIP has 65 entries, CRC valid, SHA-256 34e937bc1dc3370e7928d430929e706005d93944281b5a4f79d6a801f7a4230b. Its derived entry point also ran in the isolated venv. Its generic text fallback for v1 tests and its positive status are insufficient to verify scientific claims. Stage L calls every named test directly, checks unoptimized assertions and compares the test list and numerical results. The original test for a single unnormalized weight is retained separately from the new scalar analysis.

DEPENDENCIES.csv records recursive Python imports including function-level imports for Stage K and the G/J paths, with full-checkout hashes. The old ZIP flattened scripts under code/stage_k_scripts and omitted run_confirmatory_eval and run_phase4_fairness_and_stats. In the full checkout, Stage K v2 imports its original Phase 5 helper, navinst_bag_reader, candidate_kmrds, kmrds, G and J. J imports G in turn. Stage K Phase 6 imports the original helper for diagnostics. K Phase 3 imports Phase 2. The old figure generator also uses matplotlib, which the revised TeX chart does not require. Stage L includes the complete import closure for its own tests and score calculations. It does not need historical plotting or data acquisition utilities.

## Raw replay dependencies, for provenance only

Historical scripts resolve sivip_discovery_20261223 from repository root. Never invoke historical main routines against protected results. They can write outputs or fetch data. A future authorized raw replay must use a disposable copy of the pinned tree with verified input files and separate outputs. In the discovery directory the relevant locations are:

* raw_cache/<sequence> for development, Skyway calibration and G. See stage_f/FROZEN_PROTOCOL.json, PROTOCOL_SHA256, stage_g/run_confirmatory_eval.py and run_studies_2_to_5.py. The J matched controls also consume G scores. J uses stage_j_hardening/phase5_cache and EXTERNAL_PROTOCOL.json. K Phase 1 requires J cluster and matched CSVs and the G and J caches.
* stage_k_scientific_strengthening/phase5_k_cache/navinst/urban02_chunks_100_299.bin and phase5_k_cache/boreas_rt/<sequence> for K v2. The first evaluator contains acquisition code and the original lock. Only run_phase5_prospective_confirmation_v2.py represents the amended results. The setup URL is in the frozen protocol. Obtain the missing calibration and connection metadata independently before interpreting a reconstruction. Alignments are hard-coded or estimated by v2. The original four-file lock omits transitive helpers. Published fixed statistics are checked directly from retained scores.

DATA_INPUTS.csv enumerates historical payloads by versioned date/key, receipt hash, license as recorded and URL. Dev URLs are reconstructed from the reader's S3 base. KITTI range counts have derived CSV hashes only. NavINST setup and bag index hashes are unavailable. The source manifest covers exactly the included derived inputs, not unobserved raw bytes. Boreas-2021 and KITTI entries are for historical accounting only. No unverified data license grants republication rights here. Keep original license notices.

## Budget reconciliation

Stage K's 1,924,628,623 bytes use stored sizes. Sum the actual recorded KITTI ranges (3,683,155 and 3,646,661) instead of extracted CSV sizes (1,937,423 and 1,936,532). This adds 3,455,861 bytes. Dev 376,577,940 + Cal 224,627,596 + G locked 658,058,290 + G external 57,581,139 + J 355,648,305 + K NavINST 164,982,223 + K Regional 90,608,991 = 1,928,084,484 bytes. Payload headroom is at most 71,915,516 bytes before metadata. BUDGET.json separately charges successful documentation bodies and the earlier 142,800-byte index range for a more conservative estimate. Setup text (~3.5 KB), unrecorded transfers, retries and headers prevent exact wire accounting. No raw cache available to weigh or rehash. No new sensor bytes were fetched and no headroom is allocated to another experiment.
