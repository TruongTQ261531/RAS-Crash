"""Restrict inference and training to local resources."""
import sys, os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
sys.argv.pop(0)
exec(open('offline.py').read().replace("'pilot.py'",'sys.argv[0]'))
