import hashlib,zipfile,sys
from pathlib import Path
def pack(label):
    files=sorted(p for p in Path('.').rglob('*') if p.is_file() and '.pytest_cache' not in p.parts and '__pycache__' not in p.parts and p.name!='evidence.sha256' and p.suffix not in ['.aux','.synctex','.blg','.out','.toc'] and not p.name.endswith('.synctex.gz'))
    payload={str(f):f.read_bytes() for f in files}
    sha=lambda b:hashlib.sha256(b).hexdigest()
    payload['evidence.sha256']=''.join(f'{sha(b)}  {k}\n' for k,b in payload.items()).encode()
    target=Path('/workspace/shared')/('SIViP_Recovery_'+label+'.zip')
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED) as z:
        for name,b in payload.items():z.writestr('sivip_autonomous_recovery/'+name,b)
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None and len(z.namelist())==len(payload)
        for k,b in payload.items():assert z.read('sivip_autonomous_recovery/'+k)==b
    print(target,len(payload),target.stat().st_size,sha(target.read_bytes()))
if __name__=='__main__':pack(sys.argv[1])
