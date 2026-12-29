from pathlib import Path
from hashlib import file_digest
import os,json,sys
here=Path(__file__).resolve().parents[1]
os.chdir(here)
base=Path('/workspace')
def digest(p):
    with p.open('rb') as f:return file_digest(f,'sha256').hexdigest()
def collect():
    m={}
    for key in ['sivip-pr','scratch/kmrds360','RAS-Crash','scratch/kmr/raw','scratch/kmr/signal','scratch/lit','scratch/straw','scratch/autodata','scratch/mimu','scratch/facestudy']:
        for sub,dirs,names in os.walk(base/key):
            dirs[:]=[d for d in dirs if d not in ['.git','.venv','__pycache__','.pytest_cache','data_features','data_raw','AA','kmr_revision_final']]
            for name in names:
                p=Path(sub)/name
                if p.is_file() and not p.is_symlink():m[str(p.relative_to(base))]=digest(p)
    for p in (base/'shared').glob('KMR_R2*'):m[str(p.relative_to(base))]=digest(p)
    counts={}
    for p in [base/'scratch/kmrds360/sivip_discovery_20261223/stage_wzaa_v3/manifests/before.sha256',*[here.parent/q/'evidence.sha256' for q in ['.','kmr_core','kmr_revision']]]:
        lines=p.read_text().splitlines()
        root=base/'scratch/kmrds360' if p.name=='before.sha256' else p.parent
        for line in lines:
            h,k=line.split(None,1)
            assert m[str((root/k).relative_to(base))]==h,k
        counts[str(p.relative_to(base))]=len(lines)
    return dict(sha256=m,verified=counts)
if __name__=='__main__':
    p=Path('manifests/INPUT_SHA256.json')
    d=collect()
    if sys.argv[1]=='before':
        with p.open('x') as f:json.dump(d,f,sort_keys=True,indent=1)
    else:
        assert d==json.loads(p.read_text())
        Path('manifests/HISTORICAL_PRESERVATION_OK.json').write_text(json.dumps(dict(unchanged=len(d['sha256']),modified=0,verified=d['verified'],input_snapshot=digest(p)),indent=2))
    print(len(d['sha256']),d['verified'])
