"""Read the Colab bundle without extracting private files."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

CHANNELS = "Lon_Acc Lat_Acc Ver_Acc Speed Ped_BS W_Lane Dist_L Dist_R".split()
VARIANTS = ("clean", "dark", "occlusion", "blur")


def load_pack(root="data_features", *, oversize_sha256=None):
    """Allow an explicitly fingerprinted oversized pack for exploratory runs only."""
    import_path = Path(root) / "synshrp2_features_pack.zip"
    if not import_path.is_file():
        raise FileNotFoundError(f"Missing {import_path}. Run the Colab notebook first.")
    if import_path.stat().st_size >= 100_000_000:
        from hashlib import file_digest
        import warnings

        if not oversize_sha256:
            raise ValueError("Gate 1: pack must be below 100 MB")
        with import_path.open("rb") as src:
            if file_digest(src, "sha256").hexdigest() != oversize_sha256:
                raise ValueError("Unexpected oversized archive SHA256")
        warnings.warn("Gate 1 size failed. Exploratory run only.", stacklevel=2)
    import pandas as pd

    with ZipFile(import_path) as bundle:
        hashes = {name: digest for digest, name in
                  (line.split() for line in bundle.read("manifest_sha256.txt").decode().splitlines())}

        def read(name):
            raw = bundle.read(name)
            if sha256(raw).hexdigest() != hashes[name]:
                raise ValueError(f"Invalid SHA256 for {name}")
            return BytesIO(raw)

        report = json.load(read("schema_report.json"))
        meta = pd.read_csv(read("synshrp2_metadata.csv"), dtype=str)
        imu = pd.read_parquet(read("synshrp2_imu_series.parquet"))
        with np.load(read("synshrp2_vision_feats.npz"), allow_pickle=False) as f:
            vision = dict(f)
    ids = meta.Event_ID.to_numpy()
    if (not len(ids) or meta.isna().any().any() or meta.Event_ID.duplicated().any()
            or set(meta.Event_type) != {"Crash", "Near-Crash"}
            or not np.array_equal(ids, vision["Event_ID"])
            or not np.array_equal(imu.Event_ID, ids.repeat(80))
            or not np.array_equal(imu.TimeStamp, np.tile(np.arange(-2000, 6000, 100), len(ids)))):
        raise ValueError("Invalid event alignment or labels")
    frames = ["Prior.jpg", "Start.jpg", "End.jpg"]
    if all(report["rates"]["Impact.jpg"][c] >= .95 for c in ("Crash", "Near-Crash")):
        frames.insert(2, "Impact.jpg")
    if report["frames"] != frames:
        raise ValueError("Gate 0: unsafe frame selection")
    x = imu[CHANNELS].to_numpy().reshape(len(ids), 80, 8)
    if not np.isfinite(x).all():
        raise ValueError("Nonfinite IMU")
    for name in VARIANTS:
        for key, width in [(name, 576), (name + "_quality", 3)]:
            a = vision[key]
            if a.shape != (len(ids), len(frames), width) or not np.isfinite(a).all():
                raise ValueError(f"Invalid {key}")
    return meta, x, vision, report


def check_splits(*groups):
    seen = set()
    for group in groups:
        ids = list(map(str, group))
        if not ids or len(ids) != len(set(ids)) or seen.intersection(ids):
            raise ValueError("Empty split or Event_ID leakage")
        seen.update(ids)


def split(meta, seed=42):
    """70/15/15, subdividing validation for independent calibration."""
    from sklearn.model_selection import train_test_split

    def divide(idx, fraction):
        return train_test_split(idx, test_size=fraction, random_state=seed,
                                stratify=meta.Event_type.iloc[idx])

    train, rest = divide(np.arange(len(meta)), .30)
    val, test = divide(rest, .5)
    tune, cal = divide(val, .5)
    parts = train, tune, cal, test
    for column in ("Event_ID", "phash"):
        check_splits(*(meta[column].iloc[i] for i in parts))
    return parts


MODES = {"post_event_verification": 4, "prior_start_ablation": 2}


def select_frames(a, mode):
    """Both modes retain the full IMU window."""
    return a[:, :MODES[mode]]
