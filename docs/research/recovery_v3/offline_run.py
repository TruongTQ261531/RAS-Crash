"""Apply the original Linux socket restrictions before importing the target."""
import contextlib
import os
from pathlib import Path
import runpy
import sys

for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
sys.argv.pop(0)
guard,sep,target=Path('offline.py').read_text().partition('runpy.run_path(')
if not sep or 'seccomp_load(ctx)' not in guard or "'pilot.py'" not in target:
    raise RuntimeError('Unexpected pilot launcher')
with contextlib.redirect_stdout(sys.stderr):
    exec(compile(guard,'offline.py','exec'),{})
runpy.run_path(sys.argv[0],run_name='__main__')
