"""Fetch only development ZIP spans and public SynSHRP2 v3 metadata."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

HOST = "https://dataverse.vtti.vt.edu/api/"
VERSION = "datasets/:persistentId/versions/3.0?persistentId=doi:10.15787/VTT1/FOZRSM"
IMAGE_SIZE = 6415909512
SENSOR_SIZE = 34386060
BLOCK_COUNT = 8
BLOCK_SIZE = 32


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download(name, endpoint, span=None):
    path = Path(name)
    if path.exists():
        return path
    temp = path.with_suffix(".tmp-" + path.suffix[1:])
    header = Path(str(path) + ".head")
    command = ["curl", "-fsSL", "--max-time", "180", "--retry", "3",
               "--retry-delay", "4", "-D", str(header), "-o", str(temp)]
    if span:
        start, stop = span
        command += ["--range", f"{start}-{stop-1}", "--max-filesize", str(stop-start)]
    subprocess.run(command + [HOST + endpoint], check=True)
    if span:
        expected = f"content-range: bytes {start}-{stop-1}/"
        if expected not in header.read_text().lower() or temp.stat().st_size != stop-start:
            raise ValueError(f"Unexpected range for {name}")
    temp.replace(path)
    header.unlink()
    return path


def archive(name, length, directory):
    path = Path(name)
    with path.open("wb") as out:
        out.seek(length - directory.stat().st_size)
        out.write(directory.read_bytes())
    return zipfile.ZipFile(path)


def selection(frames, sensors):
    ends = [i for i in frames.infolist()
            if re.fullmatch(r"Generated_Keyframes/\d+/End.jpg", i.filename)]
    signals = {Path(i.filename).stem: i for i in sensors.infolist()
               if i.filename.endswith(".json")}
    by_id = {i.filename.split("/")[1]: i for i in ends}
    if len(by_id) != len(ends) or len(ends) != 6531:
        raise ValueError("Unexpected V3 frame directory")
    selected = {}
    for block in range(BLOCK_COUNT):
        first = block * len(ends) // BLOCK_COUNT
        for item in ends[first:first+BLOCK_SIZE]:
            event = item.filename.split("/")[1]
            selected[event] = (block, item, signals.get(event))
    return selected


def spans(selected):
    for block in range(BLOCK_COUNT):
        for index, kind in [(1, "image"), (2, "sensor")]:
            members = [row[index] for row in selected.values()
                       if row[0] == block and row[index] is not None]
            members.sort(key=lambda i: i.header_offset)
            start = members[0].header_offset
            last = members[-1]
            stop = last.header_offset + 30 + len(last.filename.encode()) + last.compress_size
            if stop - start > (55_000_000 if index == 1 else 500_000):
                raise ValueError("Unexpected archive order")
            while start < stop:
                part = start // 1_000_000_000
                offset = part * 1_000_000_000
                end = min(stop, offset+1_000_000_000, start+8_000_000)
                file_id = 5785 + part if index == 1 else 5792
                yield kind, file_id, start, end, offset
                start = end


def fetch_span(args):
    kind, file_id, start, end, offset = args
    path = download(f"{kind}-{start}-{end}.bin", f"access/datafile/{file_id}",
                    (start-offset, end-offset))
    print(kind, start, path.stat().st_size, flush=True)
    return path


def main():
    meta = json.loads(download("meta.json", VERSION).read_bytes())["data"]
    if meta["id"] != 686 or meta["versionNumber"] != 3 or "CC BY" not in meta["termsOfUse"]:
        raise ValueError("Check the dataset terms and version")
    files = {f["dataFile"]["id"]: f for f in meta["files"]}
    if any(f["restricted"] for f in files.values()):
        raise ValueError("Restricted file")
    dictionary = download("dict.pdf", "access/datafile/5807")
    if hashlib.md5(dictionary.read_bytes()).hexdigest() != files[5807]["dataFile"]["md5"]:
        raise ValueError("Dictionary checksum")
    labels = download("original.csv", "access/datafile/5784?format=original")
    if hashlib.md5(labels.read_bytes()).hexdigest() != files[5784]["dataFile"]["md5"]:
        raise ValueError("Original CSV checksum")
    model = Path("visual.onnx")
    model_url = ("https://huggingface.co/onnx-community/mobilenetv3_small_100.lamb_in1k/"
                 "resolve/b1a19675d33130739e56503b5bfd6534a0f9e01d/onnx/model.onnx")
    if not model.exists():
        subprocess.run(["curl", "-fsSL", "--retry", "2", "-o", str(model), model_url], check=True)
    if sha256(model) != "d36eea8c3298d339c232581dff18beed6651eacd607d0a531b7bdb100f8dc713":
        raise ValueError("Unexpected visual model")
    images = download("cd.part", "access/datafile/5791", (411172868, 415909512))
    signals = download("kcd.part", "access/datafile/5792", (33643352, SENSOR_SIZE))
    with archive("frames.zip", IMAGE_SIZE, images) as frames, archive("signals.zip", SENSOR_SIZE, signals) as sensors:
        selected = selection(frames, sensors)
        jobs = list(spans(selected))
    print("Development blocks", len(selected), "range bytes", sum(j[3]-j[2] for j in jobs), flush=True)
    with ThreadPoolExecutor(4) as executor:
        tasks = [executor.submit(fetch_span, job) for job in jobs]
        for task in tasks:
            task.result()
    receipt = {
        "doi": meta["datasetPersistentId"], "version": "3.0", "released": meta["releaseTime"],
        "terms": meta["termsOfUse"], "model": model_url, "model_sha256": sha256(model),
        "release_manifest": [{key: files[i]["dataFile"].get(key)
                              for key in ("id", "filename", "filesize", "md5", "originalFileName", "originalFileSize")}
                             for i in sorted(files)],
        "complete_or_index_sha256": {p.name: sha256(p) for p in (dictionary, labels, images, signals)},
        "ranges": []
    }
    for job in jobs:
        kind, file_id, start, end, offset = job
        chunk = Path(f"{kind}-{start}-{end}.bin")
        receipt["ranges"].append({"id": file_id, "start": start-offset, "stop_exclusive": end-offset,
                                  "sha256": sha256(chunk)})
        with open("frames.zip" if kind == "image" else "signals.zip", "r+b") as out:
            out.seek(start)
            out.write(chunk.read_bytes())
    Path("receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
