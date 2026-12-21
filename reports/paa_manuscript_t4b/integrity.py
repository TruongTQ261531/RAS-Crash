"""Snapshot only the archived reports, relative to the repository root."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
T1 = "reports/qaf_sv_t1_aug_diag/"
PROTECTED = ("qaf_sv_lite", "qaf_sv_v2", "qaf_sv_v3", "qaf_sv_v3_1", "paa_paper_bundle")


def snapshot():
    paths = [ROOT / "reports" / d for d in PROTECTED] + [ROOT / T1]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for d in paths for p in sorted(d.rglob("*")) if p.is_file()}


def save(phase):
    data = snapshot()
    with (OUT / f"sha256_{phase}.json").open("x") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    t1 = sum(k.startswith(T1) for k in data)
    print(phase, "T1", t1, "protected", len(data) - t1)
    return data


def compare():
    a = json.loads((OUT / "sha256_before.json").read_text())
    b = save("after")
    rows = ["## SHA-256 theo từng tệp", "", "| Tệp | Trước | Sau | Khớp |",
            "|---|---|---|---|"]
    for p in sorted(set(a) | set(b)):
        rows.append(f"| `{p}` | `{a.get(p, 'MISSING')}` | `{b.get(p, 'MISSING')}` | {'PASS' if a.get(p) == b.get(p) else 'FAIL'} |")
    audit = OUT / "T4B_RECONCILIATION_AUDIT.md"
    with audit.open("a") as f:
        f.write("\n" + "\n".join(rows) + "\n")
    return a == b and sum(not k.startswith(T1) for k in a) == 65
