#!/bin/bash
# Build a disposable isolated environment from already installed, pinned packages.
set -eu
python -m venv --without-pip "$1"
target=$("$1/bin/python" -c 'import sysconfig; print(sysconfig.get_path("purelib"))')
python - "$target" <<'PY'
from importlib.metadata import distribution
import sys,shutil,pathlib
for line in open('requirements.txt'):
 name,v=line.strip().split('==')
 d=distribution(name);assert d.version==v
 for f in d.files:
  if '..' in f.parts or '__pycache__' in f.parts or f.is_absolute():continue
  p=pathlib.Path(sys.argv[1])/f
  p.parent.mkdir(exist_ok=True,parents=True)
  if f.locate().is_file():shutil.copyfile(f.locate(),p)
PY
