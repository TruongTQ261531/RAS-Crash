"""Audit aggregate invariants and optionally compare an independent rerun."""
import json
from pathlib import Path
import sys

def check(path):
    result = json.loads(Path(path).read_text())
    audit = result["audit"]
    total = sum(audit["usable"].values())
    positives = audit["usable"]["Crash"]
    negatives = total - positives
    counts = audit["selected_audit"]
    assert counts["label_matches"] == counts["selected"] == counts["crc_checked_pairs"]
    assert total + sum(audit["exclusions"].values()) == counts["selected"]
    assert not audit["duplicate_pairs"]["cross_block_candidates"]
    folds = result["folds"]
    assert {f["fold"] for f in folds} == set(range(4))
    assert sum(f["n"] for f in folds) == total
    assert sum(f["positive"] for f in folds) == positives
    scores = result["pooled"]
    assert sum(f["invoked"] for f in folds) == scores["selective"]["invoked"]
    for row in scores.values():
        assert row["recall"] == row["TP"] / positives
        assert row["near_crash_FPR"] == row["FP"] / negatives
        assert all(0 <= row[k] <= 1 for k in ("AP", "AUROC", "Brier"))
    for key, baseline in [("late", "sensor"), ("selective", "sensor"),
                          ("calibrated_late", "calibrated_sensor")]:
        diff = result["utility"][key + "_vs_" + baseline]
        assert diff["delta_FP"] == scores[key]["FP"] - scores[baseline]["FP"]
        assert diff["delta_TP"] == scores[key]["TP"] - scores[baseline]["TP"]
        assert diff["introduced"] - diff["corrected"] == diff["delta_FP"] - diff["delta_TP"]
    del audit["visual_decode_preprocess_onnx_ms_p50_p95"]
    return result


current = check("results.json")
if len(sys.argv) == 2:
    assert check(sys.argv[1]) == current, "Non-timing outputs differ"
print("Aggregate checks passed")
