"""Opt-in acquisition into a new private directory. No scoring."""
import hashlib,json,sys
from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor

def acquire(dst):
    meta=json.load(open('locks/mimu_source.json'))
    dst.mkdir(exist_ok=True,parents=True)
    def get(f):
        p=dst/(f['path'].split('/')[-2]+'.hdf')
        if p.is_file():
            b=p.read_bytes()
        else:
            url=meta['url']+f['path']
            with urlopen(url,timeout=80) as h:b=h.read(f['size']+1)
        if len(b)!=f['size'] or hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()!=f['sha']:
            raise ValueError('source mismatch '+p.name)
        if not p.exists():
            with p.open('xb') as out:out.write(b)
        print(hashlib.sha256(b).hexdigest(),p.name,flush=True)
    with ThreadPoolExecutor(3) as pool:list(pool.map(get,meta['files']))

if __name__=='__main__':acquire(Path(sys.argv[1]))
