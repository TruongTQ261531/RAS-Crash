from pathlib import Path
import json,sys,hashlib
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
roots=[Path('../kmr_revision_final'),Path('../kmr_revision'),Path('../upgrade/mimu'),Path('/workspace/scratch/kmr/signal')]
d={str(p):sha(p) for r in roots for p in sorted(r.rglob('*')) if p.is_file() and not any(x.startswith('.') and x!='..' for x in p.parts)}
log=Path('records/input.json')
if sys.argv[1]=='before':
    with log.open('x') as f:json.dump(d,f,indent=1)
else:
    assert d==json.loads(log.read_text())
    Path('results/integrity.json').write_text(json.dumps(dict(unchanged=len(d),modified=0,sha256=sha(log)),indent=1))
print('checked',len(d))
