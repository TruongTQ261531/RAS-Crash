# KMR-Select private audit

Start with manuscript/main.pdf, supplement/supplement.pdf, audit/AUDIT_REPORT.md and audit/HUMAN_CHECKLIST.md. The LaTeX archive contains the two source trees and build.sh. The full archive is needed for offline verification. Do not treat work/paper as the revised manuscript. It is the immutable R2 comparison copy.

## Offline procedure

Use Python 3.12 with the versions in requirements.txt installed beforehand. The build uses TeX Live with pdflatex, BibTeX, the included Springer class and bibliography style, Latin Modern, and Poppler (pdfinfo, pdftotext, pdffonts, pdfimages, pdftoppm). Use bash and GNU coreutils. From the unpacked kmr_revision_final directory run

    sha256sum -c --quiet manifests/OUTPUT_SHA256.txt
    bash verify_offline.sh

The verifier checks the manifest first. It works in a temporary child directory, repeating table regeneration twice, comparing all TeX bytes with the delivery, rerunning sensitivity and mathematical tests, regenerating figures and compiling both PDFs. PDF byte identity depends on the exact TeX, font and plot toolchain. The original scratch environment had SymPy and mpmath installed in .deps. That directory is excluded from the archive. No command in this verification path contacts a service or requires external streams.

To edit a personal copy, run bash build.sh to build the two documents and bash audit/render.sh to create review PNGs. Alterations invalidate the stored output manifest. The LaTeX-only archive includes the figures.

## Evidence boundary

The offline check uses saved simulation rows, empirical totals, derived traces, independent assignment grids and the results of the synchronized rate replay. All raw data, protected datasets, downloaded full texts, external credentials and package caches are excluded. Reproducing from sensors requires separate licensed data and the corresponding preprocessing paths. In the original workspace only, the additional entry points ran as follows with single-thread BLAS.

    (cd work && python -B ../audit/replay8.py)
    (cd work && python -B ../audit/margins.py)
    python -B audit/common_support.py
    python -B audit/preserve.py after

The historical hash scan requires the original trees. On a separate machine the tests check the receipt against the saved input snapshot and the copied R2 material. The bibliography checks use acquired metadata. Public lookup scripts and logs are an audit trail, outside the offline path. No need to replay old research protocols or run acquisition scripts. The table audit does not submit, upload, or train anything.
