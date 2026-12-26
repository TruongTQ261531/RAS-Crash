"""Run in the root of an extracted artifact."""
import sys,os,subprocess,hashlib,tempfile,json,re,shutil
from pathlib import Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*args):
 s=subprocess.run([sys.executable,*args],capture_output=True,text=True)
 if s.returncode:raise RuntimeError(s.stdout+s.stderr)
 return s.stdout
def main():
 assert sys.flags.optimize==0
 os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
 manifest=Path('SHA256SUMS.txt')
 files={name:val for val,name in (line.split('  ',1) for line in manifest.read_text().splitlines())}
 for name,v in files.items():assert sha(Path(name))==v,name
 with tempfile.TemporaryDirectory() as tmp:
  dest=Path(tmp)/'check'
  for name in files:
   p=dest/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(name,p)
  old=Path.cwd();os.chdir(dest)
  run('O/reconcile.py');run('-m','P.verify');run('-m','T.analyse');run('-m','U.derive')
  s=json.loads(run('-m','U.verify'))
  assert s==dict(rows=20592,tests=3456,gates=100,curves=2880,status='PASS')
  run('-m','U.check_paper')
  run('V/exhibits.py')
  tests=run('-m','pytest','-p','no:cacheprovider','-q','R')
  assert re.search(r'\b7 passed in ',tests),tests
  changed=[name for name,v in files.items() if sha(Path(name))!=v]
  assert not changed,changed
  os.chdir(old)
 print(json.dumps(dict(files=len(files),tables=5,quantitative_figures=4,tests=7,checks=s,raw=False),indent=2))
if __name__=='__main__':main()
