import json,hashlib,datetime
from pathlib import Path
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def lock(name,config,extra):
    files=sorted([str(p) for p in Path('src').glob('*.py')]+extra)
    manifest=Path('manifests',name+'.json')
    obj=dict(time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),config=config,files={f:sha(f) for f in files})
    with manifest.open('x') as f:json.dump(obj,f,indent=2,sort_keys=True)
    with manifest.with_suffix('.sha256').open('x') as f:print(sha(manifest),manifest,file=f)
def check(name='PROTOCOL_LOCK_BEFORE_FULL115'):
    manifest=Path('manifests',name+'.json')
    assert sha(manifest)==manifest.with_suffix('.sha256').read_text().split()[0]
    obj=json.loads(manifest.read_text())
    assert all(sha(f)==s for f,s in obj['files'].items())
    assert set(str(p) for p in Path('src').glob('*.py'))<=obj['files'].keys()
    return obj
