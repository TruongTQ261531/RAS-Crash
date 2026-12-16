#!/bin/sh
# Cloud CPU, activated dependencies. Reads one JSON object per line.
set -eu
src=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
umask 077
cp "$src"/../CODEX_01_SENSOR_VISION_20261216/offline.py "$src"/offline_run.py "$src"/replay.py "$src"/image_net.py "$src"/reference_contract.py "$work/"
cd "$work"
base64 -d "$src/dev.json.gz.b64" > dev.json.gz
curl -fsSL --retry 2 --max-time 180 'https://huggingface.co/onnx-community/mobilenetv3_small_100.lamb_in1k/resolve/b1a19675d33130739e56503b5bfd6534a0f9e01d/onnx/model.onnx' -o visual.onnx
python offline_run.py replay.py
