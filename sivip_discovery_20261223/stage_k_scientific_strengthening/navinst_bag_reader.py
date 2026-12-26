"""
Pure-Python ROS1 Bag V2.0 Chunk Parser for NavINST sensor_msgs/Imu topics.
Supports exact HTTP 206 Partial Content chunk-range downloading (zero ROS installation required)
and strict byte-length assertions on every decoded sensor_msgs/Imu message.
"""
import os
import struct
import hashlib
import urllib.request
from typing import Dict, List, Tuple, Any
import numpy as np


def _parse_fields(buf: bytes) -> Dict[str, bytes]:
    fields, p = {}, 0
    n = len(buf)
    while p < n:
        flen = struct.unpack_from("<I", buf, p)[0]
        p += 4
        kv = buf[p : p + flen]
        p += flen
        k, v = kv.split(b"=", 1)
        fields[k.decode("ascii")] = v
    return fields


def decode_sensor_msgs_imu(msg: bytes) -> Tuple[float, float, float, float, float, float, float]:
    """Decode ROS1 sensor_msgs/Imu -> (t_stamp_s, wx, wy, wz, ax, ay, az)."""
    seq, secs, nsecs, fid_len = struct.unpack_from("<IIII", msg, 0)
    off = 16 + fid_len
    if off + 296 != len(msg):
        raise ValueError(f"Unexpected sensor_msgs/Imu payload size: off={off}, total={len(msg)}")
    # Skip orientation (32B) + orientation_covariance (72B) = 104B
    wx, wy, wz = struct.unpack_from("<ddd", msg, off + 104)
    # Skip angular_velocity (24B) + angular_velocity_covariance (72B) = 96B -> off + 200
    ax, ay, az = struct.unpack_from("<ddd", msg, off + 200)
    t_s = float(secs) + float(nsecs) * 1e-9
    return t_s, wx, wy, wz, ax, ay, az


def download_range_verified(url: str, start_byte: int, end_byte_inclusive: int, dst: str) -> Dict[str, Any]:
    """Download an exact HTTP 206 byte range to dst with SHA-256 verification."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    expected_len = end_byte_inclusive - start_byte + 1
    if os.path.exists(dst) and os.path.getsize(dst) == expected_len:
        h = hashlib.sha256()
        with open(dst, "rb") as f:
            for ch in iter(lambda: f.read(1 << 20), b""):
                h.update(ch)
        return {"url": url, "path": dst, "range": [start_byte, end_byte_inclusive],
                "bytes": expected_len, "sha256": h.hexdigest(), "cached": True}

    tmp = dst + ".part"
    req = urllib.request.Request(
        url,
        headers={
            "Range": f"bytes={start_byte}-{end_byte_inclusive}",
            "User-Agent": "RAS-Crash-SIViP-Research/1.0",
        },
    )
    h = hashlib.sha256()
    got = 0
    with urllib.request.urlopen(req, timeout=300) as resp, open(tmp, "wb") as out:
        if resp.status not in (200, 206):
            raise RuntimeError(f"HTTP status {resp.status} for range download")
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            out.write(chunk)
            h.update(chunk)
            got += len(chunk)
    if got != expected_len:
        raise RuntimeError(f"Expected {expected_len} bytes, got {got}")
    os.replace(tmp, dst)
    return {"url": url, "path": dst, "range": [start_byte, end_byte_inclusive],
            "bytes": got, "sha256": h.hexdigest(), "cached": False}


def parse_bag_chunks_imu(
    chunk_bytes_path: str,
    conn_map: Dict[int, str],
    target_topics: List[str],
) -> Dict[str, Dict[str, np.ndarray]]:
    """
    Parse concatenated uncompressed ROSBAG V2.0 chunk records (op=0x05) into numpy arrays
    for all target sensor_msgs/Imu topics.
    """
    target_cids = {cid: top for cid, top in conn_map.items() if top in target_topics}
    bufs: Dict[str, List[Tuple[float, float, float, float, float, float, float]]] = {top: [] for top in target_topics}

    with open(chunk_bytes_path, "rb") as f:
        data = f.read()

    pos = 0
    n = len(data)
    n_chunks = 0
    while pos + 8 <= n:
        hlen = struct.unpack_from("<I", data, pos)[0]
        pos += 4
        if pos + hlen + 4 > n:
            break
        hf = _parse_fields(data[pos : pos + hlen])
        pos += hlen
        dlen = struct.unpack_from("<I", data, pos)[0]
        pos += 4
        if pos + dlen > n:
            break
        op = hf["op"][0]
        if op == 0x05:  # CHUNK
            comp = hf.get("compression", b"none").decode("ascii")
            if comp != "none":
                raise NotImplementedError(f"Unsupported chunk compression: {comp}")
            chunk_end = pos + dlen
            cpos = pos
            while cpos + 8 <= chunk_end:
                ihlen = struct.unpack_from("<I", data, cpos)[0]
                cpos += 4
                ihf = _parse_fields(data[cpos : cpos + ihlen])
                cpos += ihlen
                idlen = struct.unpack_from("<I", data, cpos)[0]
                cpos += 4
                iop = ihf["op"][0]
                if iop == 0x02:  # MESSAGE_DATA
                    cid = struct.unpack_from("<I", ihf["conn"], 0)[0]
                    if cid in target_cids:
                        rec = decode_sensor_msgs_imu(data[cpos : cpos + idlen])
                        bufs[target_cids[cid]].append(rec)
                cpos += idlen
            n_chunks += 1
        pos += dlen

    out: Dict[str, Dict[str, np.ndarray]] = {}
    for top, recs in bufs.items():
        if not recs:
            out[top] = {"t": np.zeros(0), "w": np.zeros((0, 3)), "a": np.zeros((0, 3)), "n_chunks": n_chunks}
            continue
        arr = np.asarray(recs, dtype=np.float64)
        # Sort by header timestamp and deduplicate non-increasing stamps
        order = np.argsort(arr[:, 0], kind="mergesort")
        arr = arr[order]
        ok = np.concatenate([[True], np.diff(arr[:, 0]) > 0.0])
        arr = arr[ok]
        out[top] = {
            "t": arr[:, 0],
            "w": arr[:, 1:4],
            "a": arr[:, 4:7],
            "n_chunks": n_chunks,
        }
    return out
