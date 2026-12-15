"""SynSHRP2 V3 development pilot. Run after fetch.py in a private directory."""
import csv
from collections import Counter
import hashlib
import io
import itertools
import json
from pathlib import Path
import time
import zipfile

import numpy as np
import cv2
import onnx
from PIL import Image
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from fetch import selection, sha256

SEED = 1567
CHANNELS = ("Lon_Acc", "Lat_Acc", "Ver_Acc", "Speed")


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()


def vision(session, payload):
    image = Image.open(io.BytesIO(payload)).convert("RGB")
    thumb = np.asarray(image.resize((9, 8), Image.Resampling.LANCZOS).convert("L"))
    dhash = int.from_bytes(np.packbits(thumb[:, 1:] > thumb[:, :-1]).tobytes())
    w, h = image.size
    scaled = image.resize((int(w * 256 / min(w, h)), int(h * 256 / min(w, h))),
                          Image.Resampling.BICUBIC)
    left, top = (scaled.width - 224) // 2, (scaled.height - 224) // 2
    crop = scaled.crop((left, top, left+224, top+224))
    pixels = np.asarray(crop, dtype=np.float32) / 255.0
    pixels = (pixels - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    batch = pixels.transpose(2, 0, 1)[None].astype(np.float32)
    session.setInput(batch)
    logits = session.forward().reshape(1000)
    if not np.isfinite(logits).all():
        raise ValueError("Nonfinite visual embedding")
    return logits, dhash, image.size


def features(values):
    # Fixed, class-blind interpolation of partial speed gaps in the observed window.
    values = values.copy()
    good = np.isfinite(values[:, 3])
    values[:, 3] = np.interp(np.arange(len(values)), np.flatnonzero(good), values[good, 3])
    delta = np.diff(values, axis=0)
    return np.concatenate([values.mean(0), values.std(0), values.min(0), values.max(0),
                           *np.percentile(values, [10, 50, 90], axis=0),
                           np.abs(delta).max(0), delta.std(0), values[-1]-values[0]])


def prepare():
    cv2.setNumThreads(1)
    cv2.ocl.setUseOpenCL(False)
    model = onnx.load("visual.onnx", load_external_data=False)
    for dim, size in zip(model.graph.input[0].type.tensor_type.shape.dim, (1, 3, 224, 224)):
        dim.dim_value = size
    onnx.checker.check_model(model)
    session = cv2.dnn.readNetFromONNX(np.frombuffer(model.SerializeToString(), dtype=np.uint8))
    session.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
    session.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
    samples, hashes, timings, file_sizes = [], [], [], []
    counts, reasons, sizes, modes = Counter(), Counter(), Counter(), Counter()
    missing = np.zeros(4, dtype=int)
    with zipfile.ZipFile("frames.zip") as images, zipfile.ZipFile("signals.zip") as signals:
        chosen = selection(images, signals)
        end_ids = {i.filename.split("/")[1] for i in images.infolist()
                   if i.filename.endswith("/End.jpg")}
        signal_ids = {Path(i.filename).stem for i in signals.infolist() if i.filename.endswith(".json")}
        inventory = {"end_ids": len(end_ids), "json_ids": len(signal_ids),
                     "intersection": len(end_ids & signal_ids),
                     "keyframe_names": dict(Counter(Path(i.filename).name for i in images.infolist()
                                                    if i.filename.split("/")[-1] in
                                                    {"Start.jpg", "End.jpg", "Impact.jpg", "Prior.jpg", "Reaction.jpg"}))}
        labels = {}
        with open("original.csv", newline="", encoding="utf-8-sig") as source:
            for row in csv.DictReader(source):
                event = row["Event_ID"]
                if event in chosen:
                    if event in labels:
                        raise ValueError("Duplicate selected event label")
                    labels[event] = {k: row[k] for k in ("Event_type", "Event_start", "Event_end", "Impact")}
        counts["selected"] = len(chosen)
        counts["label_matches"] = len(labels)
        for event, (block, frame, signal) in chosen.items():
            if signal is None or event not in labels:
                reasons["unmatched"] += 1
                continue
            record = labels[event]
            label = {"Crash": 1, "Near-Crash": 0}[record["Event_type"]]
            group = record["Event_type"]
            counts[group] += 1
            counts[group + "_impact_time_numeric"] += int(record["Impact"].isnumeric())
            counts[group + "_impact_jpg_listed"] += int(frame.filename.replace("End.jpg", "Impact.jpg") in images.NameToInfo)
            counts["start_zero"] += int(float(record["Event_start"]) == 0)
            end = float(record["Event_end"])
            measurements = json.loads(signals.read(signal))
            timestamp = np.array([p["TimeStamp"] for p in measurements], float)
            dt = np.diff(timestamp)
            counts["exact_end"] += int(np.any(timestamp == end))
            counts["full_trace_100ms_grid"] += int(np.all(dt == 100))
            counts["median_dt_100ms"] += int(np.median(dt) == 100)
            counts["repeated_timestamps"] += len(timestamp) - len(np.unique(timestamp))
            counts["reverse_steps"] += int((dt < 0).sum())
            counts["gaps_over_100ms"] += int((dt > 100).sum())
            window = [p for p in measurements if end-5000 < p["TimeStamp"] <= end]
            values = np.array([[p[c] for c in CHANNELS] for p in window], dtype=float)
            payload = images.read(frame)
            counts["crc_checked_pairs"] += 1
            if not np.array_equal([p["TimeStamp"] for p in window], end + np.arange(-4900, 1, 100)):
                reasons["invalid_window_clock"] += 1
                continue
            counts["regular_window_rows"] += len(values)
            missing += (~np.isfinite(values)).sum(0)
            if not np.isfinite(values[:, :3]).all() or not np.isfinite(values[:, 3]).any():
                reasons["missing_required_channels"] += 1
                continue
            counts["partial_speed_interpolated"] += int(not np.isfinite(values[:, 3]).all())
            start = time.perf_counter()
            encoded, dhash, size = vision(session, payload)
            timings.append((time.perf_counter()-start)*1000)
            sizes[str(size)] += 1
            file_sizes.append(len(payload))
            hashes.append((fingerprint(values.tobytes()), fingerprint(payload), dhash, block))
            samples.append((block, label, features(values), encoded))
            modes[group] += 1
    duplicates = Counter({"sensor_exact": 0, "jpeg_exact": 0, "dhash_distance_le_4": 0,
                          "cross_block_candidates": 0})
    for a, b in itertools.combinations(hashes, 2):
        near = (a[2] ^ b[2]).bit_count() <= 4
        duplicates["sensor_exact"] += int(a[0] == b[0])
        duplicates["jpeg_exact"] += int(a[1] == b[1])
        duplicates["dhash_distance_le_4"] += int(near)
        duplicates["cross_block_candidates"] += int(a[3] != b[3] and (a[0] == b[0] or a[1] == b[1] or near))
    audit = {"archive_index": inventory, "selected_audit": dict(counts), "exclusions": dict(reasons),
             "regular_window_missing": dict(zip(CHANNELS, missing.tolist())),
             "usable": dict(modes), "image_sizes": dict(sizes), "duplicate_pairs": dict(duplicates),
             "visual_decode_preprocess_onnx_ms_p50_p95": np.percentile(timings, [50, 95]).tolist()}
    blocks, labels, sensor, visual = map(np.asarray, zip(*samples))
    audit["diagnostic_jpeg_bytes_auc_larger_is_crash"] = float(roc_auc_score(labels, file_sizes))
    return audit, blocks, labels, sensor, visual


def predict(train, evaluate, y, sensor, visual):
    rf = RandomForestClassifier(n_estimators=300, min_samples_leaf=2, max_features="sqrt",
                                n_jobs=1, random_state=SEED)
    sensor_p = rf.fit(sensor[train], y[train]).predict_proba(sensor[evaluate])[:, 1]
    head = make_pipeline(StandardScaler(), LogisticRegression(C=0.001, max_iter=1000))
    vision_p = head.fit(visual[train], y[train]).predict_proba(visual[evaluate])[:, 1]
    return np.column_stack([sensor_p, vision_p])


def threshold(y, probabilities):
    positive = np.sort(probabilities[y == 1])[::-1]
    return positive[int(np.ceil(0.90 * len(positive))) - 1]


def combine(scores, boundary, radius):
    sensor, visual = scores.T
    late = (sensor + visual) / 2
    route = np.abs(sensor - boundary) <= radius
    return np.column_stack([sensor, visual, late, np.where(route, late, sensor)]), route


def metrics(y, p, alarm):
    tp = int(alarm[y == 1].sum())
    fp = int(alarm[y == 0].sum())
    return {"AP": float(average_precision_score(y, p)), "AUROC": float(roc_auc_score(y, p)),
            "Brier": float(brier_score_loss(y, p)), "TP": tp, "FP": fp,
            "recall": tp / int(y.sum()), "near_crash_FPR": fp / int((1-y).sum())}


def compare(y, predictions, alarms, subset, column):
    target = y[subset]
    old, new = alarms[subset, 0], alarms[subset, column]
    scores = predictions[subset]
    return {"n": len(target), "crashes": int(target.sum()),
            "corrected": int(((old != target) & (new == target)).sum()),
            "introduced": int(((old == target) & (new != target)).sum()),
            "delta_Brier": float(np.mean((scores[:, column]-target)**2 - (scores[:, 0]-target)**2)),
            "delta_AP": float(average_precision_score(target, scores[:, column])
                              - average_precision_score(target, scores[:, 0])),
            "delta_TP": int(new[target == 1].sum()) - int(old[target == 1].sum()),
            "delta_FP": int(new[target == 0].sum()) - int(old[target == 0].sum())}


def evaluate(blocks, y, sensor, visual):
    names = ["sensor", "vision", "late", "selective", "calibrated_sensor", "calibrated_late"]
    predictions = np.zeros((len(y), len(names)))
    alarms = np.zeros_like(predictions, dtype=bool)
    invoked = np.zeros(len(y), dtype=bool)
    folds = []
    # Outer evaluation and inner threshold fitting use disjoint archive blocks.
    fold = blocks % 4
    for outer in range(4):
        held = fold == outer
        train = ~held
        inner_p = np.full((len(y), 2), np.nan)
        for inner in sorted(set(fold[train])):
            calibration = fold == inner
            inner_p[calibration] = predict(train & ~calibration, calibration, y, sensor, visual)
        boundary = threshold(y[train], inner_p[train, 0])
        radius = np.median(np.abs(inner_p[train, 0] - boundary))
        inner_scores, _ = combine(inner_p[train], boundary, radius)
        thresholds = [threshold(y[train], col) for col in inner_scores.T]
        outer_scores = predict(train, held, y, sensor, visual)
        base, invoked[held] = combine(outer_scores, boundary, radius)
        # Post-pilot diagnostic. Fit each sigmoid on outer-training OOF scores only.
        train_cal, held_cal = [], []
        for channel in range(2):
            x_train = inner_p[train, channel, None]
            calibrator = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=1000))
            calibrator.fit(x_train, y[train])
            train_cal.append(calibrator.predict_proba(x_train)[:, 1])
            held_cal.append(calibrator.predict_proba(outer_scores[:, channel, None])[:, 1])
        thresholds.extend([threshold(y[train], train_cal[0]),
                           threshold(y[train], np.mean(train_cal, axis=0))])
        predictions[held] = np.column_stack([base, held_cal[0], np.mean(held_cal, axis=0)])
        alarms[held] = predictions[held] >= thresholds
        folds.append({"fold": outer, "n": int(held.sum()), "positive": int(y[held].sum()),
                      "thresholds": dict(zip(names, thresholds)), "radius": radius,
                      "invoked": int(invoked[held].sum()),
                      "late_vs_sensor": compare(y, predictions, alarms, held, 2)})
    results = {name: metrics(y, predictions[:, i], alarms[:, i]) for i, name in enumerate(names)}
    all_rows = np.ones(len(y), dtype=bool)
    results["selective"]["invoked"] = int(invoked.sum())
    results["selective"]["invocation_rate"] = float(invoked.mean())
    utility = {"late_vs_sensor": compare(y, predictions, alarms, all_rows, 2),
               "selective_vs_sensor": compare(y, predictions, alarms, all_rows, 3),
               "late_vs_sensor_routed": compare(y, predictions, alarms, invoked, 2),
               "late_vs_sensor_unrouted": compare(y, predictions, alarms, ~invoked, 2)}
    utility["calibrated_late_vs_calibrated_sensor"] = compare(
        y, predictions[:, 4:], alarms[:, 4:], all_rows, 1)
    # Paired descriptive sensitivity only. Archive blocks are not verified independent trips.
    rng = np.random.default_rng(SEED)
    draws = []
    for _ in range(2000):
        picked = rng.choice(np.unique(blocks), size=8, replace=True)
        idx = np.concatenate([np.flatnonzero(blocks == b) for b in picked])
        if len(np.unique(y[idx])) < 2:
            continue
        draws.append([compare(y, predictions, alarms, idx, i)["delta_AP"] for i in (2, 3)])
    sensitivity = {"paired_block_draws": len(draws), "AP_delta_percentiles_2_5_97_5":
                   dict(zip(["late", "selective"], np.percentile(draws, [2.5, 97.5], axis=0).T.tolist()))}
    return {"folds": folds, "pooled": results, "utility": utility, "sensitivity": sensitivity}


if __name__ == "__main__":
    receipt = json.loads(Path("receipt.json").read_text())
    if sha256(Path("visual.onnx")) != receipt["model_sha256"]:
        raise ValueError("Model checksum mismatch")
    for name, digest in receipt["complete_or_index_sha256"].items():
        if sha256(Path(name)) != digest:
            raise ValueError("Input checksum mismatch")
    for entry in receipt["ranges"]:
        offset = 0 if entry["id"] == 5792 else (entry["id"]-5785)*1_000_000_000
        with open("signals.zip" if entry["id"] == 5792 else "frames.zip", "rb") as f:
            f.seek(offset + entry["start"])
            if fingerprint(f.read(entry["stop_exclusive"] - entry["start"])) != entry["sha256"]:
                raise ValueError("Sparse archive range checksum mismatch")
    audit, blocks, y, sensor, visual = prepare()
    print(json.dumps(audit, indent=2), flush=True)
    if audit["duplicate_pairs"]["cross_block_candidates"]:
        raise ValueError("Resolve cross-block duplicate candidates before validation")
    results = {"audit": audit, **evaluate(blocks, y, sensor, visual)}
    Path("results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
