import os,hashlib,zipfile,json,subprocess,sys
from pathlib import Path
root=Path('/workspace')
s=root/'scratch/kmrds360/sivip_discovery_20261223'
assert subprocess.check_output(['git','-C',s,'rev-parse','HEAD']).decode().strip()=='360ecc5898d7dad0585bd438333a0fc4ad400814'
def digest(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
names='KMRDS_v3_PRIVATE Phase_C_compact Phase_C_MAGFID_P1 RAS_Crash_Phase_C_Sync_Recovery_V2_PRIVATE E0 RAS_Crash_ST_CKMS_Pilot_PRIVATE ST_CKMS_Recovery_PRIVATE'.split()
report={}
for name in names:
    hits=[p for p in list((root/'shared').glob('**/*.zip'))+list((root/'attachments').glob('*/*.zip')) if p.stem==name]
    if not hits:report[name]='HISTORICAL_ARTIFACT_UNAVAILABLE';continue
    f=hits[0]
    with zipfile.ZipFile(f) as z:
        # W-Z selectively restored earlier. Do not open members of the reserve archive.
        if name!='KMRDS_v3_PRIVATE':assert z.testzip() is None
        report[name]=[digest(f),f.stat().st_size,len(z.namelist())]
files={}
for folder in [root/'RAS-Crash/sivip_stckms',root/'RAS-Crash/sivip_stckms_recovery',root/'shared/E0',root/'scratch/straw',s]:
    for base,dirs,names in os.walk(folder):
        dirs[:]=[d for d in dirs if d not in ['AA','__pycache__','.git']]
        for k in names:
            f=Path(base)/k
            if f.is_file():files[str(f.relative_to(root))]=digest(f)
for folder in [root/'RAS-Crash/sivip_stckms',root/'RAS-Crash/sivip_stckms_recovery']:
    subprocess.run(['sha256sum','--quiet','-c','evidence.sha256'],cwd=folder,check=True)
out=dict(archives=report,files=files)
print(report,len(files))
p=Path('logs/history.json')
if p.exists():assert json.loads(p.read_text())==out
else:p.write_text(json.dumps(out,indent=1))
