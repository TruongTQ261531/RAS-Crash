import hashlib,subprocess,json,time
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
subprocess.run(['sha256sum','--quiet','-c','extended.sha256'],check=True)
base=Path('/workspace/scratch/kmr/raw')
base.mkdir(mode=0o700,exist_ok=True)
d=json.load(open('extended.json'))
def fetch(job):
    k,f=job
    p=base/(k+'_'+f['id']+'.csv')
    for i in range(3):
        try:
            if p.exists():b=p.read_bytes()
            else:
                with urlopen('https://raw.githubusercontent.com/ansfl/MAGF-ID/'+d['commit']+'/'+quote(f['key']),timeout=50) as r:b=r.read(f['size']+1)
            assert len(b)==f['size'] and hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==f['sha']
            if not p.exists():
                with p.open('xb') as out:out.write(b)
                p.chmod(0o400)
            return hashlib.sha256(b).hexdigest()+'  '+p.name
        except Exception as e:
            print(k,f['id'],str(e),flush=True)
            if i==2:raise
            time.sleep(3+i)
with ThreadPoolExecutor(5) as pool:
    rows=list(pool.map(fetch,[(k,f) for k,v in d['records'].items() for f in v['files']]))
with open('raw.sha256','x') as out:out.write('\n'.join(rows)+'\n')
print('checked',len(rows),'files',d['bytes'],'bytes')
