"""Bundle enumerated project files only. Never include a raw directory."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib
def sha(b):return hashlib.sha256(b).hexdigest()
def pack():
 files={}
 for base in 'OPQRSTUV':
  for p in Path(base).rglob('*'):
   if p.is_file() and p.suffix in ('.tex','.py','.md','.csv','.json','.bib','.bst','.cls','.sh','.pdf') and p.name not in ('access.py','AUTHOR_ACTIONS_REQUIRED.md'):
    assert not p.is_symlink()
    files[p.as_posix()]=p.read_bytes()
 for name in ['README_REVIEWER.md','review.py','requirements.txt','environment.txt','LICENSE']:
  files[name]=Path(name).read_bytes()
 for name,body in files.items():
  if not name.endswith('.pdf'):
   for b in (b'/home/',b'/workspace/',b'/Users/',b'github_pat_',b'ghp_',b'PRIVATE KEY',b'Authorization: Bearer'):
    assert b not in body,name
 files['SHA256SUMS.txt']=''.join(sha(files[k])+'  '+k+'\n' for k in sorted(files)).encode()
 path=Path('V/reviewer_artifact.zip')
 with ZipFile(path,'w',ZIP_DEFLATED,compresslevel=8) as f:
  for k in sorted(files):f.writestr(k,files[k])
 with ZipFile(path) as f:assert f.testzip() is None and len(f.namelist())==len(files)
 Path('V/REVIEWER_ARTIFACT_SHA256.txt').write_text(sha(path.read_bytes())+'  reviewer_artifact.zip\n')
 print(len(files),path.stat().st_size)
if __name__=='__main__':pack()
