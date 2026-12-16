# Development engineering evidence • 2026-12-16

The artifact is the fold-3 RF plus letterboxed MobileNetV3 hidden head and additive logit fusion, the combination selected on that fold's inner predictions. It is independent scaffolding. These timings do not describe the three-seed CNN plus four DINO frames. The export retrains on 563 rows after duplicate purging. It includes 300 portable decision trees and two linear mappings with folded standardization. The compressed [parameters](dev.json.gz.b64) and pinned ONNX together use 10,284,816 bytes before base64. See [runbook](RUN.md).

## Performance

Intel Xeon Platinum 8573C cloud CPU, batch 1, one OpenCV thread, BLAS/OMP limited to one, one vision worker. Same deterministic order repeating 192 real development requests, no cached features. Warm-up includes parity checks. Direct elapsed time from in-memory raw samples and encoded JPEG bytes to serialized output, including validation, feature computation, routing, image processing and fusion. No acquisition, disk, network, outer CLI parsing or 5 s observation interval. Throughput is reciprocal mean service time for serial execution.

| Final replay | n | mean ms | p50 | p95 | p99 | requests/s |
|---|---:|---:|---:|---:|---:|---:|
| Sensor, no image | 1,000 | 1.04 | 0.98 | 1.49 | 2.16 | 960 |
| Full paired | 1,000 | 20.72 | 19.73 | 26.90 | 34.70 | 48.3 |

[Final strict run](bench_reuse.json) had zero over-budget valid or sensor requests. Cold Python imports 1041 ms from module start, model setup 326 ms, first inference 107 ms. These intervals exclude interpreter launch and input preparation. Peak RSS including replay buffers 154.15 MiB. Median last minus first 200 requests 0 MiB against a predeclared 32 MiB flag. This finite run cannot establish long-term stability. [Initial run](bench_initial.json) gave 1.28 / 29.55 ms p95 before stricter input types and launcher output cleanup.

The mixed stream had 1,000 valid plus 25 each missing image, corrupt JPEG, misaligned image and missing sensor. Of 1,100 requests, 608 returned near-crash, 387 confirmed, 27 provisional and 78 unresolved. No uncaught exceptions on the final stream. Repeats serve timing only. The 192 distinct valid requests had maximum absolute RF error 0 and fused error 3.13e-9 or less versus held development predictions. Separate tests exercise invalid shape, units, nonfinite values, negative speed, oversize image and forced delayed callbacks. See [benchmark](bench.py).

## Failure and correction

[Reloading every request](reload_failure.json) initially failed the 200 ms deadline screen, including a 211 ms first call. The parity guard stopped that baseline after 139 of 192 fused responses. The rest timed out or found the worker busy. A subsequent timeout test exposed stale test state after a deliberately corrupt image. The harness now isolates the delayed callback and resets the old future. The real worker remains bounded.

For uncensored timing only, a separate 2 s watchdog allowed slow responses to complete. Acceptance still counts every request exceeding 200 ms. [Reload](bench_reload_timing.json) versus [session reuse](bench_reuse_timing.json) on identical inputs gave mean 50.93 vs 21.01 ms, p95 64.26 vs 30.14 ms and 2 vs 0 valid overruns. Both invoke vision for every valid pair. No selective speedup is claimed. Shared-host contention and run order can affect timing. The final strict run retained the 200 ms service deadline.

Engineering acceptance HOLD. Prototype latency and parity are measured. A scientifically accepted model, end-to-end parity for that model, independent reproduction and deployment validation remain unavailable. CI exercises public evidence and contract checks without raw data. Real-model checks run in the private CPU workflow.
