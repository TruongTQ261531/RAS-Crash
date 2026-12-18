"""Offline notebook integration check with local fixtures and cached torchvision weights.

Install the qaf extra plus torchvision, opencv-python-headless, requests and tqdm.
Cache MobileNetV3 Small DEFAULT weights before running. No training or VTTI data.
"""
from contextlib import nullcontext
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import Mock, patch
import zipfile

import cv2
import numpy as np
import torch
from torchvision.models import MobileNet_V3_Small_Weights

from qaf_sv.data import CHANNELS, load_pack

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    release = json.loads((ROOT / "docs/research/CODEX_01_SENSOR_VISION_20261216/receipt.json").read_text())
    csv = "Event_ID,Event_start,Event_type\n" + "".join(
        f"{i},0,{'Crash' if i < 1340 else 'Near-Crash'}\n" for i in range(6531))
    photos, sensors = BytesIO(), BytesIO()
    rng = np.random.default_rng(42)
    row = dict.fromkeys(CHANNELS, 1)
    row["TimeStamp"] = 0
    events = {0: [row, dict(row, Ped_BS=0)], 1: [], 2: [dict(row, TimeStamp=6000)],
              3: [{"TimeStamp": 0}], 4: [dict(row, Speed=None)], 1340: [row]}
    with zipfile.ZipFile(photos, "w") as images, zipfile.ZipFile(sensors, "w") as signals:
        for eid, records in events.items():
            signals.writestr(f"Kinematic_Signals/{eid}.json", json.dumps(records))
            for frame in ("Prior", "Start", "End", "Reaction"):
                rgb = rng.integers(0, 256, (64, 64, 3), dtype=np.uint8)
                images.writestr(f"Generated_Keyframes/{eid}/{frame}.jpg",
                                cv2.imencode(".jpg", rgb)[1].tobytes())
    parts = np.array_split(np.frombuffer(photos.getvalue(), dtype=np.uint8), 7)
    payloads = [csv.encode(), *(p.tobytes() for p in parts), sensors.getvalue(), b"fixture"]
    files = []
    for i, entry in enumerate(release["release_manifest"]):
        entry.update(id=i, md5=hashlib.md5(payloads[i]).hexdigest())
        files.append(dict(dataFile=entry))
    version = dict(versionNumber=3, versionMinorNumber=0, termsOfUse=release["terms"], files=files)
    return version, payloads


def main():
    weights = MobileNet_V3_Small_Weights.DEFAULT
    checkpoint = Path(torch.hub.get_dir()) / "checkpoints" / Path(weights.url).name
    if not checkpoint.is_file():
        raise FileNotFoundError(checkpoint)
    version, payloads = fixture()
    response = Mock(status_code=200)
    response.json.return_value = dict(data=version)

    def get(url, **kwargs):
        index = int(url.split("?")[0].split("/")[-1])
        item = Mock(status_code=200)
        item.iter_content.return_value = [payloads[index]]
        return nullcontext(item)

    notebook = json.loads((ROOT / "notebooks/01_colab_extract_features.ipynb").read_text())
    colab = Mock()
    with tempfile.TemporaryDirectory() as tmp, patch("requests.Session.get", return_value=response), \
            patch("requests.get", side_effect=get) as downloads, \
            patch.dict(sys.modules, {"google.colab": colab}), patch("torch.cuda.is_available", return_value=False):
        scope = {}
        for cell in notebook["cells"]:
            if cell["cell_type"] != "code":
                continue
            source = "".join(cell["source"]).replace("/content", tmp)
            code = compile(source, cell["id"], "exec")
            exec(code, scope)
            if source.startswith("grid ="):
                exec(code, scope)
        assert downloads.call_count == 10
        colab.files.download.assert_called_once_with(str(scope["PACK"]))
        meta, imu, vision, report = load_pack(tmp)
        assert list(meta.Event_ID) == ["0", "4", "1340"]
        assert imu.shape == (3, 80, 8) and (imu[0, :, 4] == 0).all()
        assert (imu[1, :, 3] == 0).all()
        assert set(report["imu_excluded"]) == {"1", "2", "3"}
        assert report["imu_duplicate_rows_merged"] == {"0": 1}
        assert vision["clean"].shape == (3, 3, 576)
        print("All notebook cells and CPU pack loader passed.")


if __name__ == "__main__":
    main()
