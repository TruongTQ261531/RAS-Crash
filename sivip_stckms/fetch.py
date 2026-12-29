from preflight import *
from urllib.request import urlopen
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
commit='4db09264c293d72406af65f0851509bd34dc2f2e'
root=Path('/workspace/scratch/straw')
def inventory():
    cache=Path('/workspace/scratch/stmeta/tree')
    src=json.loads(cache.read_bytes() if cache.exists() else urlopen('https://api.github.com/repos/ansfl/MAGF-ID/git/trees/'+commit+'?recursive=1').read())
    assert src['sha']==commit and not src['truncated']
    tree={a['path']:a for a in src['tree']}
    out=[]
    for c,platform,label,total in [(2,'Car','bloom square 2',23645614),(3,'ROSBOT','sine fast 2',10609536)]:
        for i in IDs+['MRU']:
            rel='MRU/MRU measurs' if i=='MRU' else f"DOTs/{'Bottom' if i in IDs[:4] else 'Top'}/DOT {i}"
            k=f'Data/{platform}_Exp/Conf_{c}/{rel} {label}.csv'
            m=tree[k]
            out.append(dict(path=k,local=f'{c}_{i}.csv',blob=m['sha'],size=m['size'],url=f'https://raw.githubusercontent.com/ansfl/MAGF-ID/{commit}/'+quote(k)))
        assert sum(a['size'] for a in out[-9:])==total
    return out
def get(a):
    path=root/a['local']
    if path.exists():data=path.read_bytes()
    else:
        with urlopen(a['url'],timeout=60) as f:data=f.read(a['size']+1)
    assert len(data)==a['size'] and hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==a['blob']
    if not path.exists():
        with path.open('xb') as f:f.write(data)
        path.chmod(0o400)
    print(a['local'],len(data),flush=True)
    return dict(**a,sha256=hashlib.sha256(data).hexdigest())
if __name__=='__main__':
    root.mkdir(exist_ok=True,mode=0o700)
    with ThreadPoolExecutor(4) as pool: rows=list(pool.map(get,inventory()))
    j=json.dumps(rows,indent=2)
    if Path('manifest.json').exists():assert Path('manifest.json').read_text()==j
    else:Path('manifest.json').write_text(j)
