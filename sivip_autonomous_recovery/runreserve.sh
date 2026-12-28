set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum --quiet -c reserve.sha256
python phase2_io.py CB{0..2} RB{0..2}
python -u replication.py reserve
python evaluate_replication.py
