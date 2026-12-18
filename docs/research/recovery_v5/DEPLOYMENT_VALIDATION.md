# M1 deployment validation • 16 December 2026

**Engineering acceptance withheld.** The prepared CPU latency checks passed for the failed M1 pilot. No scientifically accepted model exists to integrate. These runs establish neither field utility nor a weighted engineering score of 8.

## Reference run

Linux x86-64, Intel Xeon Platinum 8573C, CPython 3.12.16 in a fresh virtual environment with system packages disabled. The test used a clean copy of the replay package, the V4 motion module and a link to the development archive. No independent host was available. See [commands and pins](ENGINEERING.md). OpenCL was disabled. OpenCV, OpenMP, MKL and OpenBLAS each had one thread requested. One serial caller used a single camera worker. This was a shared cloud CPU.

| Prepared workload | Requests | Mean ms | p50 | p95 | p99 | Events/s |
|---|---:|---:|---:|---:|---:|---:|
| Sensor | 1000 | 0.958 | 0.786 | 1.812 | 3.065 | 1044.27 |
| Paired | 1000 | 28.990 | 27.437 | 41.591 | 50.790 | 34.49 |
| Mixed including paired | 1100 | 26.452 | 26.823 | 41.166 | 50.274 | 37.80 |

The prepared interval begins with a Python object containing numeric lists and compressed JPEG bytes and ends with serialized JSON. There are no cached features. Throughput is the reciprocal of mean time for serial requests. A development pass and regression tests preceded the timed stress run. A seeded permutation (731) of the 960 records repeats the first 40 to reach 1000 requests per path. Repetitions add no scientific evidence. The mixed run interleaves 25 each of missing camera, damaged image, shifted clock and missing sensor. All 1000 valid pairs invoked Vision, plus 25 damaged requests attempted decode. No selective savings are claimed.

[Component timings](LATENCY_BENCHMARK.csv) give p95 of 0.953 ms for input validation, 1.538 for sensor preprocessing and forest inference together, 0.042 for alignment and dispatch checks, 3.563 for JPEG validation and decoding, 35.839 for visual motion features, 1.257 for the runtime guard, visual forest and fusion together and 0.081 for serialization. Scheduling contributes to end-to-end timing. Component quantiles are not additive.

- The harness measured 264.25 ms for imports, 20.99 ms for model setup and 56.93 ms for the first paired request including worker startup. These exclude interpreter startup and loading benchmark data.
- Outer JSON/Base64 parsing of one representative alert request repeated 100 times had mean 0.485 ms and p95 0.693 ms. The simulated observation spans 2000 ms. Wall-clock acquisition, sensor buffering, transport, stdin/stdout and physical trigger latency were not measured. No smartphone or emergency-response claim follows.
- Zero observed unhandled errors or valid-path budget overruns. Peak process RSS including input data and harness was 206.51 MiB. Median RSS in the last 200 mixed requests exceeded the first 200 by 0.238 MiB, below the 32 MiB check. This finite workload cannot rule out longer-term growth. The model occupies 148051 bytes.

After adding the one-trial smoke mode and explicit p95 assertions to the harness, a full repeat on the same host measured 3.919 ms sensor p95 and 55.340 ms paired p95. Peak RSS was 206.38 MiB with +0.227 MiB drift. All checks passed again. This variation limits timing precision on the shared CPU. The CSV and JSON retain the first complete run.

## Policy fidelity and failure behavior

[Full results](bench.json) compare the actual guarded adapter to `pilot5.py` on 960 paired developmental records, including 684 contacts. All were scorable. Max absolute differences were 9.72e-17 for sensor and 2.23e-16 for fusion (rounded up). No threshold or rejection decisions differed. Agreement validates score transport only. Both implementations share feature extraction.

The sensor flagged 622 contacts (90.94%), with zero false positives among 276 noncontacts. Fusion confirmed 544 (79.53%), with zero false positives. The remaining 78 alerted contacts retained the alert and became unresolved. The 338 negatives included 62 contacts. The runtime counts unresolved and provisional cases as misses. Thus the 78 lost confirmations are visible in deployment and the scientific failure persists.

The strict-input sweep repeated all 960 records for each of nine faults. One +2 ms timestamp error, a 100 ms gap, 50 Hz input and absent sensor each caused 960 unresolved results, zero sensor scores and zero camera invocations. With no camera, one missing frame, +100 ms camera offset, damaged JPEG or a blank sequence, all 622 high sensor alerts were preserved in each condition, with 338 unresolved and zero confirmed cases. Each of these conditions has zero confirmed recall. Offline resampling results describe a different input policy.

The 24 regression checks also cover malformed JSON, wrong units, invalid shapes, nonfinite numbers, booleans, invalid event ID, oversized or wrong-sized JPEGs, score retention, model tampering, JSONL round trip and recovery. A controlled worker stall with a 30 ms test budget exercised timeout, busy fallback and recovery. Normal timed runs used 200 ms. Forced quality rejection and negative fusion exercised fallback semantics outside the latency sample.

## Reproduction keys

| SHA-256 input | Value |
|---|---|
| Split manifest | `727fb3933388f699db7add32440c2c2f5007ce2ef436d1c53979acee3aae8903` |
| Development archive from pilot | `1db251a505de7a57d2e2e6cfa38e128feb901d8af21e26f64f3502d0da96a53d` |
| Committed M1 artifact | `4bfe3e76c4b930ce3dd2468e015f333d4658188572b90bcb949abb0a86c77be6` |
| Replay implementation | `bd0ef8280a8d4aa2b933e3f8a7f2e69641dc1bd27632e992df48781f1306cfe8` |

See [provenance](DATA_PROVENANCE.json) for simulator inputs. Re-run the complete suite on a scientifically selected replacement before accepting deployment. The smoke test is CI-compatible. A local pass is separate from hosted CI evidence.

## 18 December independent environment replay

[AMD EPYC 9V74](bench_amd.json) on a second cloud CPU after the workspace reset. [Timing breakdown](LATENCY_AMD.csv) covers 1,000 prepared sensor requests, 1,000 paired requests and mixed degradation. Sensor p95 0.587 ms and paired 20.394 ms, peak RSS 201.76 MiB and +0.242 MiB change, zero unhandled exceptions. The 24 smoke checks and 960 policy parity checks passed. The complete generated data manifest, exported weights and dev archive matched the original digests. [Replication](replication.json) compares 1,080 aggregate table rows across two mounts. No TP or FP counts changed. Maximum AP change was .000153 rounded upward. Floating scores and neural thresholds varied, so the entire training stack is not bitwise deterministic across CPUs. The M1 checks do not benchmark M4–6. This rerun is internal and does not establish independent scientific acceptance.
