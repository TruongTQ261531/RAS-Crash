import hashlib,json
from pathlib import Path
def snapshot():
    root=Path('/workspace')
    old=root/'RAS-Crash/sivip_stckms'
    files=list(old.rglob('*'))+list((root/'scratch/straw').glob('*.csv'))
    files+=[root/'shared'/n for n in ['RAS_Crash_ST_CKMS_Pilot_PRIVATE.zip','ST_CKMS_decision.json','ST_CKMS_manifest.json','ST_CKMS_metrics.csv','BAO_CAO_ST_CKMS.md']]
    out={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(files) if f.is_file()}
    assert out['shared/RAS_Crash_ST_CKMS_Pilot_PRIVATE.zip']=='464f40896f5a1c483737731c179f96076fdc5f176502e21230766d683165550e'
    for m in json.load(open(old/'manifest.json')):
        assert out['scratch/straw/'+m['local']]==m['sha256']
    assert json.load(open(old/'results/decision.json'))['decision']=='NO_GO_EXPANSION'
    return out
if __name__=='__main__':
    import sys
    result=snapshot()
    with open(sys.argv[1],'x') as f:json.dump(result,f,indent=2)
    assert result==json.load(open('before.json'))
    print(len(result),'unchanged')
