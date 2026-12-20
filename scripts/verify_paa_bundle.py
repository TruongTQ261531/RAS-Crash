"""Verify a completed bundle against the original manifests, without scoring any model."""
from pathlib import Path
import re
import subprocess
import sys

from build_paa_bundle import (OUT, ROOT, require, inventory, extract, verify_intermediate,
                              snapshot, trusted, B, M1, M3, M6, NO, B1, OOD, CLEAN,
                              SHIFT, DEG, MET, NAMES, VIS, NA)
from paa_render import diagnosis, tables, index


def sensitive_fields(blob, suffix):
    # Bootstrap metadata names the resampling unit without disclosing any IDs.
    if suffix in {".json", ".jsonl"}:
        blob = re.sub(rb'"unit"\s*:\s*"scene_cluster_id"(?=\s*[,}])', b'', blob)
    return bool(re.search(rb'(?i)(?:^|[,"\s])(event_id|scene_cluster_id|synshrp2_vision_feats|y_pred|y_proba)(?:[,"\s:]|$)', blob))


def hygiene():
    raw = subprocess.check_output(["git","ls-files","-z"],cwd=ROOT)
    paths = [Path(s.decode()) for s in raw.split(b"\0") if s]
    blocked=[]
    for file in paths:
        name = str(file).lower()
        if (set(name.split("/")) & {"data_features","data_raw","phase2_predictions","private"}
                or file.suffix.lower() in {".npz",".npy",".jpg",".jpeg",".jpe",".parquet",".pt",
                                          ".pth",".pkl",".pickle",".zip",".7z",".mp4",".avi",".mov"}
                or "prediction" in name or "synshrp2_features" in name
                or re.search(r"generated_keyframes|kinematic_signals|tabular_records",name)):
            blocked.append(name)
            continue
        if file.suffix.lower() in {".csv",".tsv",".json",".jsonl"}:
            # Inspect the Git index, including staged files, rather than untracked working copies.
            blob=subprocess.check_output(["git","show",":"+str(file)],cwd=ROOT)
            if sensitive_fields(blob, file.suffix.lower()):
                blocked.append(name)
    require(not blocked,"Tracked sensitive data candidates: "+str(blocked))
    return len(paths)


def availability():
    return """# PAA | Data availability and reproducibility

## Data Availability Statement

This exploratory study used SynSHRP2 v3 (Shi et al., Virginia Tech Transportation Institute,
[doi:10.15787/VTT1/FOZRSM](https://doi.org/10.15787/VTT1/FOZRSM)). Researchers can follow
the DOI to VTTI Dataverse, select the cited version, review the file-level terms and
complete any applicable access steps with the provider. The authors distribute aggregate
statistics and verification materials separately from the event data. This package excludes
raw records, images, event-level derived features, prediction files and private checkpoints.
Anyone reusing or redistributing those materials must check the original terms, attribution
obligations, privacy constraints and applicable third-party rights. The study records cite
CC BY 4.0 for SynSHRP2. Exclusion from this package is a release decision and does not
establish a blanket legal prohibition on redistribution.

The project code repository is [TruongTQ261531/RAS-Crash](https://github.com/TruongTQ261531/RAS-Crash)
(MIT). The accompanying implementation includes the SHA-256 checks in
`scripts/verify_paa_bundle.py` and the original evidence manifests listed below.
Aggregate verification requires only the locked reports and the accompanying scripts.
Some original contract tests additionally require authorized local inputs.

## Editorial and release checks

The [Pattern Analysis and Applications author instructions](https://link.springer.com/journal/10044/submission-guidelines)
require a Data Availability Statement. Data and code sharing are strongly encouraged.
This does not compel release of restricted materials or private caches. This policy summary
follows the supplied editorial brief. The publisher page returned HTTP 403 during assembly.
Recheck the current guidance, public accessibility, attribution and release-specific URL before
submission. No public release of this workspace revision has been verified. SIViP remains a
fallback subject to its own current instructions.

Git hygiene passed. The index scan found zero tracked raw or event-level SynSHRP2 data
candidates, feature caches, private prediction files or local JPEGs using file names,
extensions and tabular/JSON field checks. This scope covers the current index, not past commits.
Only aggregate research outputs are intended for release.

## Evidence map

Run `python scripts/build_paa_bundle.py` from the project root. The builder authenticates
the original manifest fingerprints before parsing source CSV or JSON. It writes the full
precision gate matrix and verified intermediate JSON before rendering with
`scripts/paa_render.py`. Source paths below are relative to `reports/`.

| Item | Locked source | Selection |
|---|---|---|
| Table 1, Figure 1 | qaf_sv_v3_1/means.csv and paired_ci.csv | Mode B, imu_degraded, cal_shifted, 2% |
| Table 2 | qaf_sv_v3_1/means.csv and routing_test.csv | Mode B, cal_clean, 2%, five visual conditions |
| Table 3, Figure 3 | qaf_sv_v3/diagnostics/qi_component_diagnostics.json and qi_component_summary.csv | Train/tune summaries of seven subsets |
| Table 4 | qaf_sv_v3_1/video_shuffle.csv | Mode B, clean with cal_clean and degraded IMU with cal_shifted, 2%, three-seed means |
| Table 5 | qaf_sv_v2/benchmark.csv | Both modes, measured branch rows for synthetic JPEGs |
| Figure 2 | qaf_sv_v3_1/means.csv | Mode B, cal_clean, 2%, five visual conditions |
| Complete diagnosis | qaf_sv_v3_1/phase2_audit.json plus the v3.1 CSVs above | All scenarios, modes, protocols and levels |

The original manifests are `evidence.sha256` in qaf_sv_lite, qaf_sv_v2, qaf_sv_v3/diagnostics
and qaf_sv_v3_1. The sealed Phase 2 inventory additionally covers the v3 root audit.
`verified.json` includes the recursive protected file inventory. Point estimates are
equal-weight fold averages. Confidence intervals retain the original paired cluster draws.
Missing pairs are N/A. No marginal intervals were combined to derive a paired interval.
Raw comparisons use absolute tolerance 1e-12 and zero relative tolerance. Display values
use fixed-point formatting with three decimals, with percentage conversion before rounding.
The new manifest covers the bundle files except itself.

Use Python 3.12, the project package in editable mode, PyTorch, torchvision, OpenCV,
Pillow, scikit-learn, pandas, pyarrow, NumPy, Matplotlib, threadpoolctl and pytest.
Run `pytest -q` and `python scripts/verify_paa_bundle.py` to check the full workspace.
The verifier runs the tests by default. Use `--aggregates-only` for a public report-only
check without private inputs. LaTeX fragments use table*, booktabs and graphicx with
the Springer sn-jnl template. Import each fragment once. Vector PDFs are the print
masters and PNGs are 300 dpi.

## Remaining work

- **Q5 — AWAITING_REAL_JPEGS.** Run `python scripts/bench_real_jpeg_q5.py --jpeg-dir /path/to/authorized-images`
  only with independently sourced camera JPEGs. Keep files outside Git. Supply consecutively
  ordered event frames for each K, checking grouping boundaries. The harness reads disjoint
  batches of two or four sorted frames. Missing natural branches have zero measured runs
  and N/A percentiles. The no-trigger and complete-outage controls skip file access.
  An image-based hard fallback includes file reads, decode, quality and the hard check.
  OOD fallback adds preprocessing, pretrained MobileNetV3-Small and PCA/qV. The accepted
  path stops at the fusion handoff. No surrogate IMU, fusion-head or system latency is reported.
  Each observed path and K uses one CPU thread, 20 warm-ups and 200 measured events after
  untimed classification. The harness uses warm OS file cache, verified local ImageNet
  weights, and the locked fold-zero camera object for the matching mode. Local checkpoint
  access is required only for real Q5 measurements. Temporary test JPEGs are excluded.
- **Q4 / CCD — HOLD_LICENSE.** No acquisition or processing.
- **PDF v1 — HOLD.** M1 remains the default. v3.1 is an internal exploratory study.
  External validation and a submission check are outstanding. This package is not ready
  for submission.
"""


def audit_latex(data):
    expected=tables(data)
    require({f.name for f in (OUT/"tables").glob("*.tex")}==set(expected),"Table inventory")
    ix=index(data)
    count=0
    for name,rendered in expected.items():
        actual=(OUT/"tables"/name).read_text()
        require(actual==rendered,"Rendered table differs: "+name)
        body=actual.split(r"\midrule")[1].split(r"\bottomrule")[0]
        rows=[[x.strip() for x in line.strip().removesuffix(r"\\").split("&")]
              for line in body.splitlines() if line.strip()]
        count+=sum(len(row) for row in rows)
        # Independently compare the display strings to the source-scale rates.
        if name.startswith(("tab1","tab2")):
            refs=([(DEG,SHIFT,k) for k in NAMES if k!=M3] if name.startswith("tab1")
                  else [(s,CLEAN,k) for s in VIS for k in (M1,B1,NO,M6,OOD)])
            for (s,p,k),row in zip(refs,rows,strict=True):
                r=ix[B,s,p,.02,k]
                start=1 if p==SHIFT else 2
                require(row[start:start+3]==[NA if r[m]==NA else "%.3f"%(100*r[m]) for m in MET],
                        "Rounded metric "+name)
    return count


def main():
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument("--aggregates-only",action="store_true")
    args=cli.parse_args()
    before=trusted()
    manifest=OUT/"evidence.sha256"
    lines=manifest.read_text().splitlines()
    actual={n:h for h,n in (line.split("  ",1) for line in lines)}
    require(len(lines)==len(actual) and actual==inventory() and "evidence.sha256" not in actual,"Bundle hashes")
    data=extract()
    verify_intermediate(data)
    require((OUT/"V3_1_COMPLETE_DIAGNOSIS.md").read_text()==diagnosis(data),"Diagnosis changed")
    cells=audit_latex(data)
    from PIL import Image
    pdfs=list((OUT/"figures").glob("*.pdf"))
    require(len(pdfs)==3,"Missing figures")
    for pdf in pdfs:
        buf=pdf.read_bytes()
        require(buf.startswith(b"%PDF") and b"/Subtype /Image" not in buf,"Expected vector PDF")
        with Image.open(pdf.with_suffix(".png")) as im:
            require(all(abs(x-300)<.05 for x in im.info["dpi"]),"PNG resolution")
            im.verify()
    if not args.aggregates_only:
        tracked=hygiene()
        require((OUT/"PAA_DATA_AVAILABILITY_AND_REPRODUCIBILITY.md").read_text()==availability(),
                "Data availability draft")
        print("Index scanned",tracked,"tracked paths, no private candidates",flush=True)
        subprocess.run([sys.executable,"-m","pytest","-q"],cwd=ROOT,check=True)
    require(before==snapshot()==data["protected"] and inventory()==actual,"Final preservation check")
    print("Verified",len(before),"protected files,",len(actual),"bundle files,",cells,
          "table cells, 3 vector PDFs and 3 PNGs. atol=1e-12, rtol=0.")
    print("Q5 AWAITING_REAL_JPEGS | Q4 HOLD_LICENSE | PDF v1 HOLD | M1 default")


if __name__=="__main__":
    main()
