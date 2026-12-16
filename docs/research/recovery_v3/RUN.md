# Reproduction and CPU replay

Run on disposable cloud Linux x86-64 from the implementation branch root. The study used CPython 3.12.16, Debian 13, libseccomp.so.2, curl, GNU coreutils and the [package versions](requirements.txt). Use an isolated environment and private scratch with sparse file support. The prepared image arrays alone use about 7.4 GB. Keep raw inputs, IDs, embeddings, request logs, fitted caches and prediction files out of Git. Allow network only for public acquisition and dependencies. The Linux launcher denies new socket use during training and inference. Use standard Python without assertion stripping.

## Quick checks and inference

```sh
R=docs/research/recovery_v3
python -m unittest discover -s tests -p test_v3_recovery.py -v
python -m venv /tmp/ras-v3-env
. /tmp/ras-v3-env/bin/activate
python -m pip install -r "$R/requirements.txt"
sh "$R/demo.sh" < /path/to/private_request.jsonl
```

The last line accepts private JSONL. To generate an actual paired example, run the study script below. For a data-free fallback check the following exercises only the unsupported-input path.

```sh
printf '%s\n' '{}' | sh "$R/demo.sh"
```

The demo fetches the pinned public encoder, verifies the SHA-256 embedded in the hash-checked artifact and runs the CLI offline. The per-process model loads once. Input uses event_id (printable string), timestamps_ms (50 numbers exactly 100 ms apart), units ["g","g","g","km/h"], sensor (50 rows of longitudinal, lateral, vertical, speed in order), optional image_b64 (1920×1080 End JPEG up to 1 MB) and image_timestamp_ms equal to the last sample in the retrospective adapter. The adapter assigns the nominal endpoint to End, with no independently measured camera clock. Do not supply event labels. For an in-process client use Replay.run with image bytes instead of image_b64, one request at a time, then close the worker.

JSON output includes reason, model version, compressed weight hash, sensor score, optional fused score, provisional_alert, vision_invoked and status. Invalid sensor data return unresolved. Missing, misaligned or corrupt images retain the sensor score and any provisional alert. Disagreement cannot clear a high sensor alert. A confirmed status means only threshold crossing in this research prototype. No notification or dispatch. The deadline bounds the wait for vision and discards late results. The single worker can finish in the background and reject further vision while busy. This is not a hard real-time guarantee or an untrusted public file service. Application-level parsing of JSONL and base64 occurs before the prepared-payload benchmark.

## Rebuild the evidence

```sh
sh docs/research/recovery_v3/reproduce.sh
```

The script prints the private run directory. It recreates the pilot sparse archives using the original downloader and validates the receipt, then extends only registered development intervals. It checks 77 range hashes and the audit before running the frozen encoders, grouped training, controls, export and replay. The copied public JSON files serve as references. Each computation overwrites its own output in scratch. Require successful exit and compare against the committed aggregates. Wall times vary. The bitwise export check is intentionally strict for the reference environment. A different compression library, BLAS or CPU can require numerical diagnosis. No automatic promotion of changed artifacts. To replay the generated request in that directory run the following.

```sh
python offline_run.py replay.py < private_request.jsonl
sh smoke.sh
```

For demo-000 the observed sensor score was 0.0025 and fused score about 0.00135819. The score agreement test covers all 192 fold-3 development events at tolerance 1e-5 with identical decisions. The scripts were run in stages on a reused verified pilot cache. The demo was also exercised with a fresh model download and unpacked weights in a clean folder. Independent clean-room retraining remains outstanding.

## Provenance

Shi, Jiang, Yuan, Guo and Perez, [SynSHRP2 V3](https://doi.org/10.15787/VTT1/FOZRSM), VTTI, CC BY 4.0 per [original release and range receipt](../CODEX_01_SENSOR_VISION_20261216/receipt.json). Modified by event selection, cropping, resizing, signal feature extraction and training. Only derived aggregate evidence, code and compact fitted deployment parameters are included here. See the [pilot](../CODEX_01_SENSOR_VISION_20261216/README.md) for label provenance, synthesis and MobileNetV3 source. The [MobileNet ONNX conversion](https://huggingface.co/onnx-community/mobilenetv3_small_100.lamb_in1k/tree/b1a19675d33130739e56503b5bfd6534a0f9e01d) is fetched separately. [Meta DINOv2-Small](https://huggingface.co/facebook/dinov2-small/tree/ed25f3a31f01632728cabb09d1542f84ab7b0056) lists Apache-2.0. Revision, config and safetensors hashes are pinned in reproduce.sh and dino.py. No external encoder weights in Git. Reference checks copied unchanged from the review branch at 53a071d.
