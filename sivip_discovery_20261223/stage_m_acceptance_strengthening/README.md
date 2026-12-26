# Stage M | Offline dual-IMU restoration

**Partial integration result. Real-recording Gaussian censored-likelihood comparison BLOCKED_INPUT.** No new method scores on actual sensor recordings, no new prospective test and no promotion. The Stage L evidence gate and H1–H4 remain unchanged. This folder preserves the 12 supplied files, including the handoff and the original authors' review notes. The independently observed outcomes of this integration are in validation/. Treat claims in the supplied material separately from the checks below.

## What was verified

* Reference commit 6fb965b2a0ac0de5f4c852f9a3379404f50f9ee7 matched local HEAD and remote main at integration start. All 677 prior tracked files matched before and after. The uploaded ZIP passed CRC checks and all 11 manifest entries matched SHA-256. The ZIP digest identifies the upload, with no separate external signature supplied.
* Re-executed both requested scripts in a disposable working copy. The practical-value receipt and both tables reproduced byte for byte. The five synthetic checks passed. The local solver reached CONVERGED_NEWTON for 62 rail samples and satisfied the derivative, curvature, B4 limit, sign symmetry and two-world checks. The mask gave lower fixture RMSE (0.00003723 versus 0.00009107 rad/s). This is a numerical fixture, not an estimate of comparative performance on vehicles. See SYNTHETIC_LOCAL.json for actual local values. ENVIRONMENT.json describes the supplied environment. The installed stack differed and some floating-point results differ in low-order digits.
* The new wrapper was tested on 16 synthetic groups (all eight scenarios on yaw and lateral acceleration). Its 208 historical control and AB scores matched the original window evaluator on both metrics, including the null-mask convention. The 16 new baseline solves returned convergence. Missing data, hash mismatch, numerical hold retention, empty masks and isolated job interception were tested. The full raw preprocessing path remains unexecuted.
* The archived two-world argument is valid for unrestricted additive faults with identical observations and metadata. The triangle inequality bounds the larger of the two errors below by half the truth separation. The midpoint achieves that bound. No guarantee about realistic fault priors or physical vehicle trajectories follows.
* Source details and access limitations for eight papers are in validation/RELATED_WORK.md. No claims of priority. The supplied MANUSCRIPT_PATCH.md is a proposal for author review. Keep the bounded offline manuscript pending actual replay and source checks.

## Historical score reanalysis only

5,720 rows covering 440 matched groups from Stage K, AB against 12 existing controls. The 1,008 cells comprise separate whole-window and fault-grid metrics. Eleven comparator means of zero leave relative gains undefined. The 48 F1/F5 break-even calculations interpolate historical errors and cannot estimate fault prevalence. Leave-one-window-out ranges are descriptive. The new Gaussian censored-likelihood estimator is absent from these tables.

|Track|Yaw F5 full-window reduction vs B2|Yaw F5 fault-grid reduction vs B2|F5 fault-grid strict wins|Yaw F8 fault-grid AB excess over B2|F8 fault-grid strict wins|
|---|---:|---:|---:|---:|---:|
|Boreas 5B2|46.82%|16.07%|6/8|115.28%|1/8|
|NavINST 5A1|50.36%|35.12%|12/12|79.28%|2/12|
|NavINST 5A2|48.57%|10.29%|12/12|132.27%|0/12|

These are controlled primary step (F5) and freeze (F8) injections on previously accessed recordings. B2 is the locally aligned low-pass secondary estimate. Step results favor AB in the mean even when dropping any single window. Freeze results favor B2. The two NavINST configurations share one drive. Only 5A1 yaw uses a separate physical gyro reference. No additional natural fault evidence, population inference, streaming claim or absolute acceleration claim is supported.

## Verification and replay

From this folder, use the project virtual environment and run the following. The standalone practical audit rewrites its own three outputs, so use a disposable copy of the discovery tree to invoke it directly. The tests redirect those writes to a temporary folder.

~~~sh
sha256sum -c SHA256SUMS.txt
sha256sum -c validation/INTEGRATION_SHA256.txt
python -B -m pytest -q test_stage_m.py
~~~

The local cache audit found none of the eight expected inputs. See validation/CACHE_AUDIT.json for the precise relative paths, lengths and SHA-256 from the existing receipts. The three-stream NavINST slice and seven Boreas objects total 255,591,214 bytes. Each dataset alone exceeds the available transfer budget. Stored scalar scores cannot recover the time series. No sensor downloads, test tuning or overwrite of Stage K/L occurred.

After **authorized local cache** restoration, run the command below with the path to phase5_k_cache and a fresh output directory outside the checkout. No automatic fetching. The default cache path is Stage K's phase5_k_cache.

~~~sh
python -B replay_cached.py --cache "$CACHE_PATH" --out "$NEW_OUTPUT_DIRECTORY"
~~~

A cache-only preflight can be run with --check-only and a different fresh output directory. Replay verifies historical code and score inputs, validates all eight cache objects, isolates v2 setup and calibration writes, captures 32 original window jobs, and uses the original scenario order, seeds and shared inputs. Expected output is 440 groups × 14 methods, including all old controls. The script records counts, prediction hashes (little-endian float64 in grid order), both RMSE metrics and the new solver status, iterations and gradient. Historical RETURNED indicates the old API returned an array, without a convergence certificate. An empty fault mask produces a blank fault RMSE. A numerical hold remains visible even if an iterate can be scored. Historical score mismatch, missing rows or failed solves prevent a COMPLETE receipt. A COMPLETE receipt would indicate a diagnostic replay, never prospective validation.

Urban03 Day remains optional and blocked. No source identity, setup revision, connection map, clock and calibration guards or eligible windows were authenticated for this recording. No new protocol was locked or data viewed. The handoff's 65,000,000-byte ceiling does not authorize downloading the old cache. No paper submission or public release is implied.
