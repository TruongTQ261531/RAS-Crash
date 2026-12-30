# Gyro-free accelerometer array registration

Research materials for **When an affine fit accepts the wrong corner assignment in a gyro-free accelerometer array**, by Tong Quang Truong, FPT University.

The paper studies assignment ambiguity under shared rotations of the two faces of a cuboid. On MAGF-ID, agreement is measured against a prespecified correspondence convention. Coverage and errors among accepted decisions must be interpreted together. The archive contains code, score tables, provenance checksums, unit tests and both journal layouts. Raw third-party measurements are excluded.

## Verify the deposited files offline

Use Python 3.12, TeX Live with pdfLaTeX and BibTeX, and Poppler utilities. Install the pinned requirements before offline use. For the extracted research ZIP, first run the checksum command below. In a Git checkout omit the checksum command because the receipt is generated at packaging time.

~~~sh
sha256sum -c SHA256SUMS
python3.12 -m venv ../array-env
. ../array-env/bin/activate
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m pip install -r requirements.txt
pytest -q
python -m audit.package
python audit/final_release_gate.py --offline
~~~

The package command generates the 10-page and 8-page layouts, both with four supplemental pages, and the standalone deposit in release_packages/. Each LaTeX ZIP contains main.tex and supplement.tex at its root. Compile the main document with pdfLaTeX, BibTeX and three further pdfLaTeX passes. Compile the supplement with four pdfLaTeX passes. Both main documents use the same approved declarations.

The offline gate checks the study locks, tables, intervals, archived numerical results and all 45 references. It also extracts both submission archives into separate empty directories and verifies exact PDF reproduction within that environment. The default local gate additionally requires the original worktrees, reviewed PNGs and correspondence drafts. See [release evidence](audit/RELEASE_CHECKS.md) and [published citation records](audit/ARXIV_CROSSWALK_RESOLVED.md).

The bundled class and bibliography style retain their own notices. LICENSE includes the original MIT notice for reused project code. It grants no rights to recordings.

The simulation and real-data locks are write-once manifests plus SHA-256 sidecars. Verify with sha256sum -c on each sidecar from this root. The simulation lock predates synthetic trials. The full-data lock predates acquisition of the Figshare archive. Machine timestamps and local hashes are internal records, without an external timestamping service. Historical source aliases use submission, technical and revision folders, with neutral names for selector scripts. The historical preservation file maps digests of relative paths to content digests. The external worktree is excluded from this distribution. To repeat that comparison only, run python audit/preserve.py with its original root as the sole argument.

## Original study workflow for separately authorized replications

The editorial audit above does not use this workflow. Output files in results/ are replaced. No network is needed for the simulations. Limit BLAS to one thread as above. The simulation driver runs three workers.

~~~sh
python -m experiments.run_sim_fair_sota
python -m experiments.run_sim_stress
~~~

After reviewing the licenses and ensuring lawful access, use a dedicated empty sibling directory named array_inputs for external data. Allow about 8 GB free. Fetchers verify the Figshare size and provider MD5 or the ten supplied board SHA-256 hashes. The provenance check additionally verifies each local SHA-256. The board script checks both the root README and calibration REAME. Never put array_inputs in an archive.

~~~sh
python -m experiments.fetch_magfid
python -m audit.verify_mimu_license
python -m audit.provenance
python -m experiments.run_magfid_full115
python -m experiments.run_mimu4444_aniso
python -m experiments.turntable
python -m audit.check_direct
~~~

The timing fields vary across machines. The original six synchronized rate comparisons are retained in rates_prior.csv for numerical regression. The recording runner enumerates the group action on scores instead of recomputing invariant fits. The direct check refits CH4 and exp_1 for two nonidentity transformations each. The real summary is by recording. -1 denotes abstention. Simulation truth -2 denotes that no release is appropriate. Raw correspondence, lower permutations and joint rotations are correlated replays. See results/consort.csv for every inclusion decision. The online metadata audit uses Crossref, DataCite, arXiv and journal sites. Check endpoint availability before replacing the archived metadata report.

~~~sh
python -m audit.verify_45_refs
python -m audit.summarize
python -m audit.tables
python -m audit.figures
bash audit/build.sh
bash audit/render.sh
python audit/assert_all_tables.py
~~~

Review every PNG after a rebuild. The metadata check compares resolution, normalized title, first author and year. It does not validate all claims in a paper. In particular the requested top-three Procrustes comparator is a spectral adaptation. Never describe it as an exact reproduction of absolute-eigenvector matching.

## Attribution

MAGF-ID by Yampolsky et al., Scientific Data 11, 1080 (2024), https://doi.org/10.1038/s41597-024-03917-6 and https://doi.org/10.6084/m9.figshare.26927089.v1, licensed under https://creativecommons.org/licenses/by/4.0/. Changes include clock alignment by overlap, rest subtraction, filtering, relabelling and aggregate scoring. The MIMU4444 source is https://github.com/hcarlsso/Self-Calibration-Inertial-Sensor-Arrays-BCD.jl/tree/2f2a8b179882f05b2343e1be6e861af50d583b3d. See audit/MIMU_LICENSE.md. Only derived results, metadata and source hashes are distributed locally.
