"""Network opt-in for one bounded acquisition. Default is digest verification."""
import json,hashlib,sys,urllib.request as url
from pathlib import Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify():
 import csv
 for row in csv.DictReader(open('T/FROZEN_DEPENDENCY_MANIFEST.csv')):
  if sha(Path(row['path']))!=row['sha256']: raise ValueError('changed dependency '+row['path'])
def acquire(cache,download=False):
 verify()
 meta=json.loads(Path('O/headers.json').read_text())
 assert len(meta)==12 and sum(v[0] for v in meta.values())<57000000
 receipt=Path('T/inputs.json');old=json.loads(receipt.read_text()) if receipt.exists() else {}
 rows={}
 cache.mkdir(parents=True,exist_ok=True)
 for k,(n,size,etag) in meta.items():
  assert int(size)==n
  p=cache/k
  if not p.exists():
   if not download:raise FileNotFoundError(k)
   p.parent.mkdir(exist_ok=True,parents=True)
   with (cache/'requests.log').open('a+') as f:
    f.seek(0)
    if k in f.read().splitlines():raise RuntimeError('interrupted transfer, do not repeat')
    f.write(k+'\n')
   with url.urlopen('https://boreas.s3.amazonaws.com/'+k,timeout=90) as r:
    if r.status!=200 or r.getheader('ETag')!=etag or int(r.getheader('Content-Length'))!=n:raise ValueError(k)
    blob=r.read(n)
   p.write_bytes(blob)
  assert p.stat().st_size==n
  rows[k]=dict(bytes=n,sha256=sha(p))
  if old and old[k]!=rows[k]:raise ValueError('cache digest mismatch')
  print(k,n,flush=True)
 if not old:receipt.write_text(json.dumps(rows,indent=2))
 return list(dict.fromkeys(k.split('/')[0] for k in meta))
if __name__=='__main__':acquire(Path(sys.argv[1]),'--download' in sys.argv)
