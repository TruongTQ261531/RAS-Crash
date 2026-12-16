# M1 development replay

**Final integration remains blocked.** This executable evaluates the V5 OACC pilot on two simulated solver domains. Scientific selection failed. Timing a pilot does not establish that a future candidate will be fast enough. No use for alerts outside offline research.

## Run from a disposable copy

Use Linux x86-64 and CPython 3.12. Retain the sibling `../recovery_v4/motion.py`. The inference package consists of that file plus `runtime.py`, `infer.py`, `features.py` and `model.b64`. No training framework or network connection is needed for replay after installation.

```bash
cd docs/research/recovery_v5
python3.12 -m venv /tmp/ras-replay
source /tmp/ras-replay/bin/activate
python -m pip install numpy==2.3.5 opencv-python-headless==4.13.0.92 pillow==13.0.0 psutil==7.2.2
python -m pip install scipy==1.17.0 pymunk==7.2.0 mujoco==3.3.7
python -B bench.py --smoke
```

The second install adds simulator prerequisites for the one-event integration check. The benchmark uses psutil. The CLI itself requires only the first three packages. Smoke regenerates DEVELOPMENT A seed 102000, family 0, offset −2.2, then verifies the JSONL round trip, numerical predictions and 24 regression checks. It needs neither a replay archive nor a full training run. No confirmation or final groups enter the test.

After following [REPRODUCIBILITY.md](REPRODUCIBILITY.md) through `pilot5.py` in the training environment, make the resulting `dev.npz` available in the replay directory. Replay developmental records only. Keep regenerated weights separate until their digest is compared to the committed artifact.

```bash
sha256sum model.b64 dev.npz
python -B runtime.py --example --index 0 | python -B runtime.py
python -B bench.py
```

The first record returned sensor 0.9982118373233366, fused 0.9989943646904236 and status `confirmed` on the reference CPU. The full suite checks every development record against scores exported before portable inference, then writes [bench.json](bench.json) and [LATENCY_BENCHMARK.csv](LATENCY_BENCHMARK.csv). Run without Python optimization. Exit is nonzero on assertion failure. The test asserts prediction parity to 1e-6, exact decisions, stability, invocation counts and both p95 budgets.

## Input and decisions

Send one UTF-8 JSON object per line to `python -B runtime.py`. For an example of a missing-camera request without a data archive, the following exercises the sensor path with a zero trace as a format test only.

```bash
python - <<'PY' | python -B runtime.py
import json
print(json.dumps(dict(event_id='format-test', units=['m/s2']*3+['rad/s'],
                      ms=list(range(0,2001,10)), sensor=[[0,0,0,0]]*201)))
PY
```

- A printable `event_id` of 1–100 characters identifies the response. The sensor matrix must have exactly 201 rows of four finite JSON numbers, absolute value below 100000. The columns are simulated mounted linear acceleration x/y/z excluding gravity in m/s² and yaw rate in rad/s. The magnitude bound guards the parser and does not establish physical plausibility.
- The integer `ms` array runs from 0 to 2000 by 10 inclusive. The paired request adds `frame_ms` from 0 to 2000 by 100 and `jpeg_b64` containing 21 ordered Base64 JPEGs of 128 × 72 pixels, each at most 40000 bytes after decoding. The prepared Python API uses `frames` with JPEG bytes. It requires a single caller. Both clocks share an event-relative origin. The adapter can catch reported time offsets but cannot detect a relabeled or incorrectly paired replay.
- The sensor branch extracts acceleration, jerk, pulse and support features, evaluates the forest and scores the calibrated sensor logit. At or above 0.9982118373233366 it raises `provisional_alert`. Invalid sensor input yields `unresolved` with no scores. No interpolation is applied.
- The paired branch validates timing, checks JPEG geometry, decodes grayscale, tracks motion with V4 pixel features and runs the same tracking guard and reliability-weighted correction as the pilot. All properly aligned pairs invoke Vision regardless of sensor score. Fusion at or above 0.9985366990599444 gives `confirmed`. Below threshold, an existing sensor alert remains visible as `unresolved`, otherwise the result is `negative`.
- Absent, corrupt, misaligned, untrackable, busy or late Vision returns a null fused score and preserves the sensor score. A high sensor alert stays `provisional`, other cases are `unresolved`. The response records `reason`, invocation, scores, status, event ID, model name and artifact SHA-256. A provisional alert is never counted as a confirmed crash.
- One worker handles camera processing. A 200 ms deadline from prepared input bounds the wait for camera work. Late results are discarded. Until the worker finishes, later calls return the fallback without queuing camera jobs. Sensor work, OS scheduling and process shutdown can exceed the budget. This is a soft deadline and offers no hard real-time guarantee.

The runtime verifies SHA-256 before loading compressed JSON trees. Use an exact binary checkout, preserving LF in the Base64 file. This check detects changes relative to the pinned source, without establishing source authenticity. The CLI is for bounded, trusted offline streams. It lacks hostile-input isolation, remote service controls, physical acquisition and field validation.
