from preflight import *
from urllib.request import urlopen
from urllib.parse import quote
import concurrent.futures,time
store=Path('/workspace/scratch/autodata')
store.mkdir(exist_ok=True,mode=0o700)
meta=json.load(open('inputs.json'))
def path(key,i):
    if meta[key]['role']=='legacy':
        return Path('/workspace/scratch/straw')/f"{meta[key]['conf']}_{i}.csv"
    return store/f'{key}_{i}.csv'
def get(item):
    key,f=item
    p=path(key,f['id'])
    if p.exists():b=p.read_bytes()
    else:
        assert meta[key]['role']!='legacy'
        url='https://raw.githubusercontent.com/ansfl/MAGF-ID/4db09264c293d72406af65f0851509bd34dc2f2e/'+quote(f['key'])
        with urlopen(url,timeout=60) as r:b=r.read(f['size']+1)
    assert len(b)==f['size'] and hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==f['sha']
    if not p.exists():
        with p.open('xb') as h:h.write(b)
        p.chmod(0o400)
    return [p.name,len(b),hashlib.sha256(b).hexdigest()]
if __name__=='__main__':
    phase=sys.argv[1]
    assert phase in ['dev','confirm','reserve']
    if phase!='dev':assert Path(phase+'.sha256').exists()
    jobs=[(k,f) for k,m in meta.items() if m['role']==phase for f in m['files']]
    assert sum(f['size'] for k,m in meta.items() if m['role']!='legacy' for f in m['files'])<580000000
    with concurrent.futures.ThreadPoolExecutor(5) as ex:
        rows=list(ex.map(get,jobs))
    print(len(rows),sum(i[1] for i in rows))
    with open(f'logs/{phase}_manifest.json','x') as f:json.dump(rows,f,indent=1)
