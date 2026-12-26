#!/usr/bin/env python3
"""
Stage G Data Acquisition:
  1. Locked Confirmatory Boreas-RT Test Set: ALL 10 Tunnel sequences + 1 summer Freeway sequence (~658 MB).
  2. External Cross-Platform Dataset 1: Boreas-2021 (Glen Shields, 2 multi-season seqs, applanix/imu_raw.csv, ~38 MB).
  3. External Cross-Platform Dataset 2: KITTI Raw OXTS (Karlsruhe, Germany, 2 drives via HTTP Range ZIP read, <5 MB).
Verifies Stage F SHA-256 lock BEFORE downloading and logs SHA-256 receipts for every downloaded object.
"""
import os
import sys
import io
import json
import struct
import hashlib
import zipfile
import urllib.request
import subprocess

sys.path.insert(0, os.path.abspath("sivip_discovery_20261223"))
from kmrds.data_io import download_boreas_rt_sequences, sha256_file, _download_one

CACHE_DIR = "sivip_discovery_20261223/raw_cache"
EXT_DIR = "sivip_discovery_20261223/raw_cache/external"
OUT_DIR = "sivip_discovery_20261223/stage_g"


class HTTPRangeFile:
    """Minimal seekable file-like object backed by HTTP Range requests so zipfile reads ONLY oxts/ entries."""
    def __init__(self, url: str):
        self.url = url
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "RAS-Crash-SIViP/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            self.size = int(resp.headers["Content-Length"])
        self.pos = 0
        self.bytes_fetched = 0

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=os.SEEK_SET):
        if whence == os.SEEK_SET:
            self.pos = offset
        elif whence == os.SEEK_CUR:
            self.pos += offset
        elif whence == os.SEEK_END:
            self.pos = self.size + offset
        self.pos = max(0, min(self.pos, self.size))
        return self.pos

    def read(self, n=-1):
        if self.pos >= self.size:
            return b""
        if n is None or n < 0:
            end = self.size - 1
        else:
            end = min(self.pos + n - 1, self.size - 1)
        if end < self.pos:
            return b""
        req = urllib.request.Request(
            self.url,
            headers={"Range": f"bytes={self.pos}-{end}", "User-Agent": "RAS-Crash-SIViP/1.0"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
        self.pos += len(data)
        self.bytes_fetched += len(data)
        return data


def download_kitti_oxts(drive_prefix: str, date_dir: str, out_root: str):
    """Extract ONLY oxts/timestamps.txt and oxts/data/*.txt from KITTI Raw ZIP using 1 contiguous HTTP Range read."""
    for suffix in ["extract", "sync"]:
        url = f"https://s3.eu-central-1.amazonaws.com/avg-kitti/raw_data/{drive_prefix}/{drive_prefix}_{suffix}.zip"
        try:
            rf = HTTPRangeFile(url)
            zf = zipfile.ZipFile(rf)
            oxts_infos = sorted(
                [zi for zi in zf.infolist() if "/oxts/" in zi.filename and not zi.is_dir()],
                key=lambda zi: zi.header_offset,
            )
            if not oxts_infos:
                continue
            # Fetch the contiguous byte span covering all oxts/ entries in ONE Range request!
            span_start = oxts_infos[0].header_offset
            span_end = oxts_infos[-1].header_offset + oxts_infos[-1].compress_size + 4096
            if span_end - span_start > 25_000_000:
                raise RuntimeError(f"Non-contiguous oxts span too large: {(span_end-span_start)/1e6:.1f} MB")
            rf.seek(span_start)
            buf = rf.read(span_end - span_start)
            # Parse local zip entries directly from the single in-memory buffer!
            entries = {}
            for zi in oxts_infos:
                rel = zi.header_offset - span_start
                # Local file header: 30 bytes + fname_len + extra_len
                fname_len, extra_len = struct.unpack_from("<HH", buf, rel + 26)
                data_start = rel + 30 + fname_len + extra_len
                raw = buf[data_start : data_start + zi.compress_size]
                if zi.compress_type == zipfile.ZIP_DEFLATED:
                    import zlib
                    raw = zlib.decompress(raw, -15)
                entries[zi.filename] = raw

            dst_dir = os.path.join(out_root, f"kitti_{drive_prefix}_{suffix}")
            os.makedirs(dst_dir, exist_ok=True)
            ts_name = [n for n in entries if n.endswith("timestamps.txt")][0]
            data_names = sorted([n for n in entries if "/oxts/data/" in n and n.endswith(".txt")])
            ts_lines = entries[ts_name].decode("utf-8").strip().splitlines()
            rows = []
            for ts_line, dname in zip(ts_lines, data_names):
                vals = entries[dname].decode("utf-8").strip().split()
                if len(vals) >= 23:
                    rows.append((ts_line.strip(), vals))
            out_csv = os.path.join(dst_dir, "oxts_imu.csv")
            with open(out_csv, "w") as f:
                f.write("timestamp,lat,lon,alt,roll,pitch,yaw,vn,ve,vf,vl,vu,ax,ay,az,af,al,au,wx,wy,wz,wf,wl,wu\n")
                for ts_str, v in rows:
                    f.write(f"{ts_str}," + ",".join(v[:23]) + "\n")
            return {
                "drive": f"{drive_prefix}_{suffix}",
                "url": url,
                "n_samples": len(rows),
                "http_range_bytes_fetched": rf.bytes_fetched,
                "output_csv": out_csv,
                "csv_bytes": os.path.getsize(out_csv),
                "sha256": sha256_file(out_csv),
            }
        except Exception as e:
            print(f"  [WARN] KITTI {drive_prefix}_{suffix} failed ({e}), trying next...")
    raise RuntimeError(f"Failed to acquire KITTI OXTS for {drive_prefix}")


def main():
    # 0. Verify Stage F SHA-256 lock BEFORE downloading locked test data!
    subprocess.run(
        ["sha256sum", "-c", "sivip_discovery_20261223/stage_f/PROTOCOL_SHA256.txt"],
        check=True,
    )
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(EXT_DIR, exist_ok=True)

    proto = json.load(open("sivip_discovery_20261223/stage_f/FROZEN_PROTOCOL.json"))
    locked_seqs = proto["data_splits"]["locked_confirmatory_test"]["sequences"]

    print(f"=== 1. Downloading Locked Confirmatory Test Set ({len(locked_seqs)} sequences: 10 Tunnel + 1 Freeway) ===")
    rec_locked = download_boreas_rt_sequences(
        locked_seqs, CACHE_DIR, os.path.join(OUT_DIR, "locked_test_download_receipt.json"), max_workers=8
    )
    print(f"  Locked Test: {rec_locked['n_objects']} objects, total={rec_locked['total_bytes']/1e6:.2f} MB (new={rec_locked['new_downloaded_bytes']/1e6:.2f} MB)")

    print("=== 2. Downloading External Dataset 1: Boreas-2021 (Glen Shields, CC BY 4.0) ===")
    b21_seqs = proto["data_splits"]["external_cross_platform_semi_synthetic"]["datasets"][0]["sequences"]
    b21_recs = []
    for seq in b21_seqs:
        url = f"https://boreas.s3.amazonaws.com/{seq}/applanix/imu_raw.csv"
        dst = os.path.join(EXT_DIR, "boreas2021", seq, "applanix/imu_raw.csv")
        r = _download_one(url, dst)
        r["sequence"] = seq
        b21_recs.append(r)
        print(f"  Boreas-2021 {seq}: {r['bytes']/1e6:.2f} MB (sha256={r['sha256'][:12]}...)")

    print("=== 3. Downloading External Dataset 2: KITTI Raw OXTS (Karlsruhe, Germany) via HTTP Range ===")
    kitti_drives = [
        ("2011_09_26_drive_0009", "2011_09_26"),
        ("2011_09_26_drive_0051", "2011_09_26"),
    ]
    kitti_recs = []
    for dp, dt in kitti_drives:
        kr = download_kitti_oxts(dp, dt, EXT_DIR)
        kitti_recs.append(kr)
        print(f"  KITTI {kr['drive']}: {kr['n_samples']} samples, fetched={kr['http_range_bytes_fetched']/1e6:.2f} MB, csv={kr['csv_bytes']/1e3:.1f} KB")

    ext_receipt = {
        "boreas2021": b21_recs,
        "kitti_oxts": kitti_recs,
        "external_total_bytes": sum(r["bytes"] for r in b21_recs) + sum(r["http_range_bytes_fetched"] for r in kitti_recs),
    }
    with open(os.path.join(OUT_DIR, "external_download_receipt.json"), "w") as f:
        json.dump(ext_receipt, f, indent=2)

    # Check cumulative download budget against 2.0 GB cap
    dev_rec = json.load(open("sivip_discovery_20261223/stage_c_d/dev_download_receipt.json"))
    cal_rec = json.load(open("sivip_discovery_20261223/stage_f/cal_skyway_download_receipt.json"))
    dev_b = dev_rec.get("total_bytes", sum(x["bytes"] for x in dev_rec.get("objects", [])))
    cal_b = cal_rec["total_bytes"]
    lock_b = rec_locked["total_bytes"]
    ext_b = ext_receipt["external_total_bytes"]
    cum_b = dev_b + cal_b + lock_b + ext_b
    print(f"\n=== CUMULATIVE DOWNLOAD BUDGET SUMMARY ===")
    print(f"  Dev (3 seqs):      {dev_b/1e6:7.2f} MB")
    print(f"  Cal Skyway (3):    {cal_b/1e6:7.2f} MB")
    print(f"  Locked Test (11):  {lock_b/1e6:7.2f} MB")
    print(f"  External (4):      {ext_b/1e6:7.2f} MB")
    print(f"  TOTAL CUMULATIVE:  {cum_b/1e6:7.2f} MB / 2000.00 MB cap ({100*cum_b/2e9:.1f}%)")
    assert cum_b <= 2_000_000_000, f"Exceeded 2 GB cap: {cum_b}"


if __name__ == "__main__":
    main()
