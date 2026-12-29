import sys,hashlib,json
from pathlib import Path
src=Path('../kmr_technical')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def snapshot():
    baseline=json.loads((src/'records/input.json').read_text())
    assert len(baseline)==757
    a={k:sha(src/k) for k in baseline}
    b={p.relative_to(src).as_posix():sha(p) for p in sorted(src.rglob('*')) if p.is_file()}
    assert a==baseline
    for line in (src/'SHA256SUMS').read_text().splitlines():
        h,k=line.split('  ',1)
        assert b[k]==h,k
    return {'history':a,'kmr_technical':b}
s=snapshot()
pre=Path('manifests/before.json')
print({k:len(v) for k,v in s.items()})
if sys.argv[1]=='before':
    with pre.open('x') as f:json.dump(s,f,indent=1)
else:
    old=json.loads(pre.read_text())
    Path('manifests/SHA256_PRESERVATION.json').write_text(json.dumps({'before':old,'after':s,'matched':{k:len(v) for k,v in s.items() if v==old[k]},'identical':old==s},indent=1))
    assert old==s
