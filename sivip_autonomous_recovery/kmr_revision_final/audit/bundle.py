"""Collect the private review bundle. No external PDFs, raw streams or execution caches."""
from pathlib import Path
from hashlib import sha256
import zipfile,os,sys
root=Path(__file__).resolve().parent.parent
os.chdir(root)
manifest=Path('manifests/OUTPUT_SHA256.txt')
def include(p):
    if p==manifest or p.is_symlink() or not p.is_file():return False
    if any(x.startswith('.') or x in ('__pycache__','cache') for x in p.parts):return False
    if p.suffix in ['.zip','.pyc','.jpg'] or p.name.endswith('.zip.sha256'):return False
    if p.parts[0]=='work':return True
    if p.parts[0]=='audit' and p.name in ('edit.py','sup_edit.py'):return False
    return p.suffix not in ('.aux','.out','.blg') and not p.name.endswith('.compile.log')
def digest(p):return sha256(p.read_bytes()).hexdigest()
def build(name,paths):
    out=Path(name+'.zip')
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in paths:
            info=zipfile.ZipInfo('kmr_revision_final/'+str(p),(2026,1,1,0,0,0))
            info.external_attr=(0o100755 if p.suffix=='.sh' else 0o100644)<<16
            z.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        for p in paths:assert sha256(z.read('kmr_revision_final/'+str(p))).hexdigest()==digest(p)
    Path(str(out)+'.sha256').write_text(digest(out)+'  '+str(out)+'\n')
    print(out,len(paths),out.stat().st_size,digest(out))
if __name__=='__main__':
    files=sorted(p for p in Path('.').rglob('*') if include(p))
    manifest.write_text(''.join(digest(p)+'  '+str(p)+'\n' for p in files))
    print('Items hashed',len(files))
    if '--manifest' not in sys.argv:
        build('KMR_Final_Audit',files+[manifest])
        build('KMR_Final_LaTeX',[p for p in files if (p.parts[0] in ('manuscript','supplement') and p.suffix in ('.tex','.bib','.pdf','.bst','.cls')) or str(p) in ('build.sh','audit/HUMAN_CHECKLIST.md')])
