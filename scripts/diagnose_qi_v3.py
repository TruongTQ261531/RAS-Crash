"""Read-only Step 0 attribution. Run from the RAS-Crash root with python -B."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd

from qaf_sv import data, preflight_v3 as step0
from qaf_sv.eval import degrade_imu

AUDIT = Path("reports/qaf_sv_v3/audit.json")
OUT = AUDIT.parent / "diagnostics"
NAMES = ("jitter", "flatline", "kin_res")
SUBSETS = ((0, 1, 2), (1, 2), (0, 2), (0, 1), (0,), (1,), (2,))
SOURCE = {
    "preflight_v3.py": "b34ecff813dfc481ae3a9f89295d5cbb4ae104a8fa7b23ccaa389fdc363e04ba",
    "eval.py": "0729410508add8b13a8d4f6153923076f1f7379a37601bcaf6cdeeda2fe8415e",
    "data.py": "bea25dfeb1b4d65b2ba3ef4561715e1602fdf4b506f2b6ed4e7e4118b2fa1123",
}


def require(condition, reason):
    if not condition:
        raise SystemExit(reason)


def snapshot():
    return {**step0.snapshot(), str(AUDIT): step0.digest(AUDIT)}


def verify_inputs(audit):
    split = step0.CACHE / "split.npz"
    if not split.exists():
        split = step0.SOURCE
    require(split.is_file() and step0.digest(split) == step0.SPLIT_SHA == audit["split_sha256"],
            "BLOCKED_SPLIT")
    require(step0.ARCHIVE.stat().st_size == audit["size"] == 115437356 and
            step0.digest(step0.ARCHIVE) == step0.ARCHIVE_SHA == audit["zip_sha256"],
            "BLOCKED_ARCHIVE")
    require(audit["status"] == "BLOCKED_QI_CONFOUNDING"
            and audit["component_order"] == list(NAMES)
            and audit["limits"] == {"max_gap": .05, "min_sep": .15}
            and len(audit["folds"]) == 5, "Insufficient evidence for original configuration")
    for file, expected in SOURCE.items():
        require(step0.digest(Path(step0.__file__).with_name(file)) == expected,
                f"Cannot verify Step 0 source: {file}")
    return split


def read_partition(pack, indices):
    """Filter before conversion to model arrays. Recover original split order, not ID order."""
    positions = set(indices.tolist())
    require(len(positions) == len(indices), "Duplicate indices")
    with pack.open("synshrp2_metadata.csv") as stream:
        meta = pd.read_csv(stream, usecols=["Event_ID", "Event_type"], dtype=str,
                           skiprows=lambda row: row > 0 and row - 1 not in positions)
    ids = meta.Event_ID.to_numpy()
    require(len(ids) == len(indices) and meta.Event_ID.is_unique, "Invalid selected IDs")
    with pack.open("synshrp2_imu_series.parquet") as stream:
        frame = pd.read_parquet(stream, engine="pyarrow",
                                filters=[("Event_ID", "in", ids.tolist())])
    require(np.array_equal(frame.Event_ID, ids.repeat(80)) and
            np.array_equal(frame.TimeStamp, np.tile(np.arange(-2000, 6000, 100), len(ids))),
            "Selected IMU rows are out of order")
    order = np.searchsorted(np.sort(indices), indices)
    values = frame[data.CHANNELS].to_numpy().reshape(len(ids), 80, 8)[order]
    return values, (meta.Event_type == "Crash").to_numpy()[order]


def subset_stats(name, fold, clean, degraded, crash):
    pos = float(clean[crash].mean())
    neg = float(clean[~crash].mean())
    diff = pos - neg
    sep = float(clean.mean() - degraded.mean())
    return dict(subset=name, fold=fold, mean_clean_crash=pos, mean_clean_near_crash=neg,
                signed_diff=diff, gap=abs(diff), sep=sep, pass_gap=abs(diff) <= .05,
                pass_sep=sep >= .15, pass_fold=abs(diff) <= .05 and sep >= .15)


def component_stats(clean, degraded, crash):
    pos, neg = clean[crash], clean[~crash]
    return dict(mean_crash=pos.mean(), mean_near_crash=neg.mean(),
                diff_crash_minus_near=pos.mean() - neg.mean(),
                median_crash=np.median(pos), median_near_crash=np.median(neg),
                p95_crash=np.percentile(pos, 95), p95_near_crash=np.percentile(neg, 95),
                mean_clean=clean.mean(), mean_degraded=degraded.mean(),
                median_degraded=np.median(degraded),
                mean_degraded_minus_mean_clean=degraded.mean() - clean.mean())


def replay(pack, split, f, ref):
    require(ref["fold"] == f and ref["tune_seed"] == 1000 + f, "Unverified fold or seed")
    tr, tu = split[f"{f}_train"], split[f"{f}_tune"]
    require(not np.intersect1d(tr, tu).size, "Partition overlap")
    train, _ = read_partition(pack, tr)
    tune, crash = read_partition(pack, tu)
    sign, quantiles, errors = step0.fit_proxy(train)
    require(sign == ref["sign"], "Sign differs from original run")
    np.testing.assert_allclose(quantiles, ref["train_quantiles"], atol=1e-12, rtol=0)
    shifted = degrade_imu(tune, ref["tune_seed"])
    clean_q, degraded_q = (step0.quality(x, sign, quantiles) for x in (tune, shifted))
    full = subset_stats("+".join(NAMES), f, clean_q, degraded_q, crash)
    sanity = {}
    for key in ("gap", "sep"):
        error = abs(full[key] - ref[key])
        require(error <= 1e-12, f"Replay mismatch in fold {f}: {key}")
        sanity[key] = dict(recorded=ref[key], replay=full[key], absolute_error=error, match=True)
    info = dict(fold=f, s_f=sign, sign_median_errors=errors, seed=ref["tune_seed"],
                n_train=len(tr), n_tune=len(tu), n_tune_crash=int(crash.sum()),
                train_order_sha256=sha256(tr.tobytes()).hexdigest(),
                tune_order_sha256=sha256(tu.tobytes()).hexdigest(), sanity=sanity)
    return info, crash, quantiles, step0.components(tune, sign), step0.components(shifted, sign)


def attribute(info, crash, quantiles, clean, degraded):
    p50, p95 = quantiles
    denom = np.maximum(p95 - p50, 1e-6)
    z, zd = (np.maximum(0., (c - p50) / denom) for c in (clean, degraded))
    info["components"] = {}
    for j, key in enumerate(NAMES):
        info["components"][key] = dict(
            train_clean_p50=p50[j], train_clean_p95=p95[j], denom=denom[j], s_f=info["s_f"],
            raw=component_stats(clean[:, j], degraded[:, j], crash),
            normalized=component_stats(z[:, j], zd[:, j], crash))
    rows = []
    for cols in SUBSETS:
        label = "+".join(NAMES[j] for j in cols)
        pair = [np.exp(-np.mean(a[:, cols], axis=1)) for a in (z, zd)]
        rows.append(subset_stats(label, info["fold"], *pair, crash))
    for field in ("gap", "sep"):
        np.testing.assert_allclose(rows[0][field], info["sanity"][field]["replay"], atol=1e-12, rtol=0)
    return rows


def summarize(rows):
    result = {}
    for name in dict.fromkeys(r["subset"] for r in rows):
        group = [r for r in rows if r["subset"] == name]
        require(len(group) == 5, "Incomplete folds")
        result[name] = dict(folds_passed=sum(r["pass_fold"] for r in group),
                            worst_fold_gap=max(r["gap"] for r in group),
                            worst_fold_sep=min(r["sep"] for r in group),
                            all_5_folds_pass=all(r["pass_fold"] for r in group))
    return result


def diagnose():
    audit = json.loads(AUDIT.read_text())
    path = verify_inputs(audit)
    with np.load(path, allow_pickle=False) as split, ZipFile(step0.ARCHIVE) as pack:
        replayed = [replay(pack, split, f, ref) for f, ref in enumerate(audit["folds"])]
    rows = [row for item in replayed for row in attribute(*item)]
    return dict(status=audit["status"], diagnostic_only=True, source_sha256=SOURCE,
                archive_bytes=audit["size"], archive_sha256=audit["zip_sha256"],
                split_path=str(path), split_sha256=audit["split_sha256"],
                limits=audit["limits"], replay_atol=1e-12, replay_rtol=0,
                folds=[item[0] for item in replayed], subsets=rows, summary=summarize(rows))


def readme(result):
    folds, rows = result["folds"], result["subsets"]
    lines = [
        "# QAF-SV v3 · Chẩn đoán thành phần q_I_v3",
        "",
        "**BLOCKED_QI_CONFOUNDING giữ nguyên.** M1 vẫn là mặc định. PDF v1 tiếp tục HOLD.",
        "",
        "Chỉ dùng train và tune trên 5 fold của cùng bộ SynSHRP2. Không huấn luyện mô hình. "
        "Không đọc chỉ mục cal hoặc test. Mỗi fold lọc IMU và metadata theo phân vùng rồi "
        "khôi phục thứ tự mẫu trong split đã khóa. Không dùng đặc trưng ảnh.",
        "",
        "## Tái hiện Step 0",
        "",
        "Dùng trực tiếp fit_proxy, components, quality và degrade_imu từ mã gốc. "
        "Đối chiếu cả 10 số gap và sep với audit ở độ chính xác đã lưu (atol 1e-12, rtol 0). "
        "Các giá trị trong bảng được làm tròn để đọc. Quyết định dùng số đầy đủ.",
        "",
        "| Fold | Seed | Dấu | Crash | Near-Crash | Δq sạch | gap | sep | Sai số lớn nhất |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for f in folds:
        r = next(row for row in rows if row["fold"] == f["fold"] and row["subset"] == "+".join(NAMES))
        err = max(m["absolute_error"] for m in f["sanity"].values())
        lines.append(f"| {f['fold']} | {f['seed']} | {f['s_f']:+d} | {r['mean_clean_crash']:.6f} | "
                     f"{r['mean_clean_near_crash']:.6f} | {r['signed_diff']:+.6f} | "
                     f"{r['gap']:.6f} | {r['sep']:.6f} | {err:.2g} |")
    lines += [
        "",
        "Trên train sạch, chọn dấu giảm thiểu trung vị của sai số tuyệt đối theo từng bước. "
        "Fold 0, 1, 2 và 4 hòa giữa hai dấu nên mã gốc chọn +1 trước. Fold 3 ưu tiên +1. "
        "Tốc độ được chia cho 3,6 để đổi sang m/s. Gia tốc dọc nhân 9,80665 rồi tích phân "
        "trong 0,1 s cho mỗi trong 15 khoảng thời gian.",
        "",
        "## Chênh lệch có dấu theo thành phần",
        "",
        "Δ lớp = trung bình Crash trừ trung bình Near-Crash trên tune sạch. "
        "Δ suy giảm = trung bình tune suy giảm trừ trung bình tune sạch, gộp hai lớp. "
        "Raw là giá trị gốc. z là phần vượt p50, chia cho max(p95 − p50, 1e-6) rồi chặn dưới ở 0. "
        "Các phân vị lấy từ train sạch của đúng fold. Chỉ so sánh trực tiếp giữa các thành phần sau chuẩn hóa.",
        "",
        "| Fold | Thành phần | Δ lớp raw | Δ lớp z | Δ suy giảm raw | Δ suy giảm z |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    for f in folds:
        for name, c in f["components"].items():
            raw, z = c["raw"], c["normalized"]
            lines.append(f"| {f['fold']} | {name} | {raw['diff_crash_minus_near']:+.7g} | "
                         f"{z['diff_crash_minus_near']:+.6f} | "
                         f"{raw['mean_degraded_minus_mean_clean']:+.7g} | "
                         f"{z['mean_degraded_minus_mean_clean']:+.6f} |")
    lines += [
        "",
        "## Đủ 7 tổ hợp",
        "",
        "Với mỗi sự kiện, q = exp(−trung bình z của các thành phần đang xét). "
        "gap = |Δq sạch|. sep = trung bình q sạch trừ trung bình q suy giảm. "
        "Mỗi fold phải có gap ≤ 0,05 và sep ≥ 0,15. Hai cực trị có thể nằm ở các fold khác nhau.",
        "",
        "| Thành phần giữ lại | Thay đổi | Fold đạt | gap lớn nhất | sep nhỏ nhất | Đạt cả 5 |",
        "|---|---|---:|---:|---:|---|",
    ]
    for name, s in result["summary"].items():
        omitted = [c for c in NAMES if c not in name.split("+")]
        change = "Gốc" if not omitted else ("Bỏ " + omitted[0] if len(omitted) == 1 else "Đơn")
        lines.append(f"| {name} | {change} | {s['folds_passed']}/5 | "
                     f"{s['worst_fold_gap']:.6f} | {s['worst_fold_sep']:.6f} | "
                     f"{'Có' if s['all_5_folds_pass'] else 'Không'} |")
    lines += [
        "",
        "## Diễn giải",
        "",
        "- Cả 5 fold đều có q gốc trung bình thấp hơn ở Crash. Phần vượt chuẩn hóa của "
        "flatline và kin_res đều cao hơn ở Crash, còn jitter thấp hơn. Hàm mũ phi tuyến "
        "và việc đổi số thành phần trong mẫu số khiến các hiệu ứng bỏ từng biến không cộng được.",
        "- Bỏ flatline làm số fold đạt tăng từ 0 lên 4. Bỏ kin_res cho 3 fold đạt. "
        "Bỏ jitter vẫn có 0 fold đạt. Không có cặp nào đạt cả 5 fold.",
        "- Jitter đứng riêng có gap nhỏ nhất ở fold xấu nhất và sep tối thiểu lớn nhất. "
        "kin_res cũng tách được suy giảm nhưng giữ chênh lệch theo lớp. Flatline đứng riêng "
        "cho sep âm vì các bước liên tiếp bằng nhau ít xuất hiện hơn khi có nhiễu.",
        "",
        "Đây là phép quy thuộc mô tả trên cửa sổ hồi cứu 0:16 (−2.000 đến −500 ms). "
        "Nội suy hai chiều của gói đầu vào và RMS cả 80 mẫu dùng để tạo nhiễu giới hạn diễn giải. "
        "Kết quả chỉ xác định thành phần chi phối Δ lớp, gap và sep trong giao thức này. "
        "Không suy ra cơ chế vật lý nhân quả hoặc mở khóa QAF-SV v3. "
        "Mọi biến thể tương lai, kể cả M6_no_qI hay thay đổi q_I, phải được ghi thành "
        "thiết kế thăm dò mới, giữ B1_EarlyConcat làm đối chứng và giữ nguyên bản ghi "
        "BLOCKED_QI_CONFOUNDING trong audit.json.",
        "",
        "Xem [35 dòng theo fold](qi_component_summary.csv) và [thống kê, dấu, phân vị, "
        "kiểm tra replay cùng hai ảnh chụp SHA-256](qi_component_diagnostics.json). "
        "Từ thư mục này chạy `sha256sum -c evidence.sha256` để xác minh ba tệp kết quả.",
    ]
    return "\n".join(lines) + "\n"


def main():
    require(not OUT.exists() or not any(OUT.iterdir()), "Refusing to overwrite diagnostics")
    before = snapshot()
    try:
        result = diagnose()
        OUT.mkdir(exist_ok=True)
        with (OUT/"qi_component_summary.csv").open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(result["subsets"][0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(result["subsets"])
        (OUT/"qi_diagnostics_README.md").write_text(readme(result), encoding="utf-8")
    finally:
        after = snapshot()
        require(before == after, "Recursive protected snapshot changed")
    result["integrity"] = dict(before=before, after=after, identical=True)
    (OUT/"qi_component_diagnostics.json").write_text(
        json.dumps(result, indent=2, allow_nan=False, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest = OUT/"evidence.sha256"
    lines = [f"{step0.digest(p)}  {p.relative_to(OUT)}\n"
             for p in sorted(OUT.rglob("*")) if p.is_file() and p != manifest]
    with manifest.open("x", encoding="utf-8") as stream:
        stream.writelines(lines)
    require(snapshot() == before, "Protected records changed during output packaging")
    print(f"Replay matched. Protected files: {len(before)}. Manifest entries: {len(lines)}.")


if __name__ == "__main__":
    main()
