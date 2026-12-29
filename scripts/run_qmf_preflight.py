"""Run QMF-adapted fixtures in a minimal public archive of the locked base."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = "83c21eaa6dbb3cb6949ae8b08f0039d97e02b720"
OUT = ROOT / "reports/qaf_sv_qmf_preflight"
TEST = "tests/test_qmf_adapted_preflight.py"
MODEL = "src/qaf_sv/qmf_adapted.py"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot():
    paths = [ROOT / "src/qaf_sv/v3_1.py"]
    for name in ("qaf_sv_lite", "qaf_sv_v2", "qaf_sv_v3", "qaf_sv_v3_1",
                 "qaf_sv_t1_aug_diag", "paa_paper_bundle", "paa_manuscript_t4b",
                 "qaf_sv_temporal_pilot"):
        paths.extend(sorted((ROOT / "reports" / name).rglob("*")))
    return {str(p.relative_to(ROOT)): sha(p) for p in paths if p.is_file()}


def run(work, audit):
    # Only the package marker and pytest configuration are needed from Git.
    archive = subprocess.check_output(["git", "archive", BASE, "pyproject.toml",
                                       "src/qaf_sv/__init__.py"], cwd=ROOT)
    subprocess.run(["tar", "-xf", "-"], input=archive, cwd=work, check=True)
    for path in (MODEL, TEST):
        (work / path).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT / path, work / path)
    audit["checkout_files"] = sorted(str(p.relative_to(work)) for p in work.rglob("*")
                                     if p.is_file())
    env = dict(os.environ, PYTHONPATH=str(work / "src"), PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
               PYTEST_ADDOPTS="", CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1",
               QMF_PREFLIGHT_TIMING=str(work / "timing.json"))
    result = subprocess.run([sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider",
                             "-v", "--junitxml=checks.xml", TEST], cwd=work, env=env)
    checks = audit["checks"]
    for case in ET.parse(work / "checks.xml").iter("testcase"):
        checks[case.attrib["name"]] = not any(case.find(tag) is not None
                                               for tag in ("error", "failure", "skipped"))
    audit["pytest_exit"] = result.returncode
    checks["complete_suite"] = result.returncode == 0 and len(checks) == 8
    if (work / "timing.json").exists():
        audit["synthetic_cost"] = json.loads((work / "timing.json").read_text())
    checks["cost_recorded"] = "synthetic_cost" in audit


def main():
    OUT.mkdir(exist_ok=True)
    before = snapshot()
    audit = dict(model="QMF-adapted", base=BASE, synshrp2_pack_loaded=False,
                 test_accessed=False, detach_fusion_weights=False,
                 cam_dropout_policy="raw_zero_input", architecture="2 x (64 -> 32 ReLU -> 2)",
                 optimizer="Adam", lr=.001, seed=42, lambda_rank=.1,
                 ranking=dict(margin=.05, history="prior running CE per augmented train row, "
                              "detached update after ranking", pairs="seen only, low to high "
                              "once per modality, difference > 1e-12, mean hinge or zero"),
                 protected_before=before, checks={}, PREFLIGHT_VERDICT="FAIL_STOP")
    try:
        audit["sources"] = {str(p.relative_to(ROOT)): sha(p) for p in
                            (ROOT / MODEL, ROOT / TEST, Path(__file__).resolve(),
                             OUT / "FAIR_COMPARISON_SPEC.md")}
        with tempfile.TemporaryDirectory() as tmp:
            run(Path(tmp), audit)
    finally:
        after = snapshot()
        audit["protected_after"] = after
        audit["checks"]["protected_identical"] = before == after
        if audit["checks"].get("complete_suite") and all(audit["checks"].values()):
            audit["PREFLIGHT_VERDICT"] = "PASS_READY_FOR_REVIEW"
        (OUT / "preflight_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
        print(audit["PREFLIGHT_VERDICT"], len(before), "protected files")
        assert before == after, "Protected files changed"
    return int(audit["PREFLIGHT_VERDICT"] == "FAIL_STOP")


if __name__ == "__main__":
    sys.exit(main())
