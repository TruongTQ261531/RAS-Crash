"""Provision a local, offline test environment using only pinned installed packages."""
from pathlib import Path
import sys,shutil,venv,sysconfig
L=Path(__file__).resolve().parent
env=L/'.local'/'isolated'
venv.EnvBuilder(with_pip=False).create(env)
src=Path(sysconfig.get_path('purelib'))
dst=env/'lib'/('python%d.%d'%sys.version_info[:2])/'site-packages'
for pattern in ['numpy*','scipy*','pandas*','dateutil','python_dateutil*','tzdata*']:
    for d in src.glob(pattern):
        shutil.copytree(d,dst/d.name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
