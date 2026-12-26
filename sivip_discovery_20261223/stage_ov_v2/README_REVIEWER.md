# Offline verification of selective inertial restoration

Private research draft. The six joint selection hypotheses failed. Start in an extracted copy with CPython as in environment.txt and packages pinned in requirements.txt. Commands below use Bash on Linux. Verification reads no network resources. Installation requires the pinned distributions locally or via an authorized package index.

    python -m venv ../review-env
    source ../review-env/bin/activate
    python -m pip install -r requirements.txt
    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
    python review.py
    (cd V && bash build.sh)

review.py checks package hashes, recomputes old score pairs and signed ranks, validates synthetic and field sufficient statistics, recalculates the gate matrix, checks tables and reproduces quantitative figure files. The tests include numerical gradient, geometry, no-oracle and Gaussian-limit checks. TeX requires latexmk, BibTeX and TeX Live with TikZ. V/main.pdf and V/supplementary_material.pdf are provided. The selected manuscript outputs are in V, score tables in S and T, numerical checks in U. All inference is offline. Numeric results include flagged last iterates.

For full synthetic regeneration use a fresh copy and an empty run directory. Preserve the packaged copy to compare numeric columns. Elapsed time, memory and machine-dependent floating point differences may vary.

    python -m S.train
    python -m S.evaluate ../run/development
    python -m S.convergence
    python -m P.verify

For T raw replay use another fresh extraction with the original sealed files. The host cache already contains the objects. Do not download again. Each input path is CACHE plus the exact relative key in T/inputs.json. The corresponding source URL is https://boreas.s3.amazonaws.com/ followed by that key. A reviewer outside this environment must obtain the files lawfully with their own approved resources. See T/PROSPECTIVE_DATA_AUDIT.md for attribution and terms. Use a new run root for every different configuration. Resume only from unchanged, matching checkpoints.

    python -m T.acquire ../run/raw
    python -m T.field ../run/raw ../run/field
    python -m T.analyse
    python -m U.derive
    python -m U.diagnose ../run
    python -m U.caps ../run
    python -m U.verify

T/ALL_METHOD_RESULTS.csv, EVENT_LEVEL_RESULTS.csv and SELECTIVE_RISK_RESULTS.csv should contain 11520, 360 and 2880 rows. Private trace checkpoints allow python -m U.traces ../run if both development and field directories exist. Never run T/freeze.py to reconcile a mismatch. It is the archived one-time seal generator. T/inputs.json authenticates content after acquisition. No public registration is claimed.

Historical raw replay needs full repository 30d96c1d4ea2bd1654751334837bc52d2072c5a2 and previously authorized caches. Only derived checks of that historical study are supplied. O/data/cache.json describes the eight historical objects. No additional authority to transfer or redistribute data is implied. The package includes adapted project code under the repository license, author-provided Springer class files under their original notices and derived measurements with source and changes described in T. Do not distribute without review.
