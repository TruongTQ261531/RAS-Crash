set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum --quiet -c confirm.sha256
sha256sum -c logs/analysis.sha256
python io_mag.py CH{0..5} RH{0..5}
python -u hypothesis.py confirm
python evaluate.py
