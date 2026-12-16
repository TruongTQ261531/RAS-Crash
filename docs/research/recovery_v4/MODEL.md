# R4 motion replay and reproducibility

**Research prototype only** • version r4-clean-motion-fold0 • [parameters](fold0.b64) • [benchmark](benchmark.json). Fits 540 experimental episodes from families 2–4, calibrates on family 1, replays family 0. Coded geometry and clean simulated 10 Hz velocity/gyro plus RGB only. No patient, driver or emergency action. A positive denotes a simulated contact classifier crossing its cutoff. No on-road, medical, emergency, mobile or production validation.

## Commands

Run from the implementation branch root, disposable Linux cloud with CPython 3.12.16, Mesa software EGL and CPU wheels. The shipped inference command needs only NumPy, OpenCV and Pillow from the lock, plus the repository's V3 reference. The complete environment includes MuJoCo and PyTorch CPU.

```sh
R=docs/research/recovery_v4
python -m unittest discover -s tests -p test_recovery_v4.py -v
python -m venv /tmp/ras4-env
. /tmp/ras4-env/bin/activate
python -m pip install -r "$R/requirements.txt"
sh "$R/reproduce.sh"
```

Use PILOT=1 before sh to include the rejected cohort. The scratch folder printed by the script contains generated development inputs. No data-service account required. From the scratch directory replay a real solver example with the following commands.

```sh
python replay.py --example > request.jsonl
python replay.py < request.jsonl
python benchmark.py
python check.py
```

The repository CLI also accepts this generated JSONL via stdin. A valid request contains a printable event_id up to 100 characters, ms and frame_ms as identical nonnegative integer lists of 21 timestamps 100 ms apart, units ["m/s","m/s","rad/s"], sensor as 21 rows of forward velocity, left velocity and yaw rate, plus jpeg_b64 as 21 base64-encoded 128×72 JPEGs up to 40,000 bytes each. In-process Replay.run takes frames as bytes instead. Use one client, then close the worker. Only use bounded trusted research inputs. Archive preparation, camera acquisition, transfer, base64 and outer request parsing are outside the prepared-event measurement. The 2 s observation precedes inference. Cold imports, artifact load and first inference are measured separately.

The RF sensor candidate is provisional at 0.621875. Every aligned valid observation runs the camera branch, including low sensor scores. A second RF and the alignment head corroborate at 0.20039349935979714. Missing, corrupt, rejected or delayed camera data retain exact sensor probability and provisional status. Missing sensor data are unresolved. A fused negative cannot erase a high sensor flag. JSON includes both scores, flags, reason, status and model SHA-256. A disagreement is unresolved for a high sensor candidate. The worker discards late output, with busy fallback until it finishes. The 200 ms deadline is a software policy, without hard real-time guarantees. The low-tracking guard was exercised separately with blank frames. Scientific score files reflect the estimator, without the runtime guard.

## Measurements

Xeon Platinum 8573C, OpenCV and BLAS limited to one thread, one vision worker, batch one, no cached features. Timed validation, sensor features, candidate decision, decode, optical tracks, both RF branches, correction and JSON serialization. Repeated 180 unique paired development observations for throughput, no claim of 1,000 independent events. RSS check uses V3's 32 MiB median last versus first 200 limit.

| Stream | n | mean / p50 / p95 / p99 ms | requests/s |
|---|---:|---|---:|
| Sensor-only fallback | 1,000 | 0.151 / 0.127 / 0.217 / 0.605 | 6,619 |
| Aligned full | 1,000 | 23.20 / 22.37 / 27.58 / 38.53 | 43.10 |
| Mixed including the above aligned requests | 1,100 | 21.13 / 22.10 / 27.46 / 36.99 | 47.32 |

Imports 207.93 ms, model setup 19.85 ms, first call 148.49 ms. Peak RSS 73.18 MiB, median growth 0.008 MiB. The decoded gzip artifact is 108,192 bytes, SHA-256 a6a40c9c5f986e50e77688bf9299453593252e350b44384f1fe4cee1e66776a4. All 180 replay decisions matched the development scores with maximum error 2.23e−16. 1,025/1,100 mixed vision entries include 25 corrupt inputs. All 1,000 valid pairs completed. There were 25 each missing sensor, missing camera, corrupt camera and misaligned camera. 476 confirmed, 524 negatives, 69 unresolved and 31 provisional. Zero unhandled errors. [Checks](benchmark.py) cover a forced delayed callback, malformed inputs, bad weights, alignment and fallback. [Seven failure sweeps](missing.json) use each fold's sensor on all events and exercise only rejection paths. No selective acquisition claim. This artifact cannot justify promotion of a failed scientific candidate.
