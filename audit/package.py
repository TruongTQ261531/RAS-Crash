"""Make the two submission archives and the data-free research deposit."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os, re, zipfile, subprocess, hashlib, sys, shutil, json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.lock import check,sha
from audit.layouts import stage

OUT=Path('release_packages')
RESEARCH='gyrofree_array_registration_zenodo.zip'
DOCS=('main','supplement')

def compile_tex(d, pages):
    env=dict(os.environ,SOURCE_DATE_EPOCH='1767225600',TZ='UTC')
    for doc in DOCS:
        commands=[['pdflatex','-halt-on-error','-interaction=nonstopmode',doc+'.tex']]
        todo=commands+([['bibtex','main']] if doc=='main' else [])+commands*3
        for cmd in todo:
            result=subprocess.run(cmd,env=env,cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            if result.returncode:
                raise RuntimeError(result.stdout[-1500:].decode(errors='replace'))
        log=(d/(doc+'.log')).read_text(errors='replace')
        errors=re.findall(r'^!.*|.*(?:Fatal error|undefined|multiply defined|Rerun to get|LaTeX Warning|Package \S+ Warning).*',log,re.M)
        over=[float(v) for v in re.findall(r'Overfull \\[hv]box \(([\d.]+)pt',log)]
        assert not errors and all(x<=1.5 for x in over), (errors,over)
        if doc=='main':
            assert 'Warning--' not in (d/'main.blg').read_text()
        info=subprocess.check_output(['pdfinfo',d/(doc+'.pdf')],text=True)
        count=int(re.search(r'Pages:\s+(\d+)',info)[1])
        assert count in ([pages] if doc=='main' else ([4] if pages==10 else [4,5])), (doc,count)
        print(pages,doc,count,'pages, 0 errors, 0 unresolved, overfull boxes',over,flush=True)

def bundle(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(path,'w') as z:
        for filename,b in sorted(data.items()):
            x=zipfile.ZipInfo(filename,(2026,1,1,0,0,0))
            x.external_attr=0o100644<<16
            z.writestr(x,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and sorted(z.namelist())==sorted(data)
        assert all(z.read(name)==b for name,b in data.items())
    print(path,len(data),sha(path))

def latex(pages):
    folder=OUT/f'{pages}_page'
    with TemporaryDirectory() as tmp:
        d=Path(tmp)
        stage(d,pages)
        data={str(p.relative_to(d)):p.read_bytes() for p in d.rglob('*') if p.is_file()}
        compile_tex(d,pages)
        bundle(folder/f'SIViP_Submission_{pages}p_LaTeX.zip',data)
        for doc in DOCS:
            f=doc+'.pdf'
            shutil.copyfile(d/f,folder/f)
            if pages==10:
                shutil.copyfile(d/f,Path('manuscript' if doc=='main' else doc,f))

def research_files():
    approved=json.loads(Path('manifests/POLISH_653B15F_SHA256.json').read_text())
    files={k for k in approved if Path(k).is_file()}
    files.update(['manifests/BASE_566B11D_SHA256.json','manifests/POLISH_653B15F_SHA256.json','manifests/POLISH_CHECKOUT_SHA256.json',
                  'audit/ARXIV_CROSSWALK_RESOLVED.md','audit/PUBLISHED_PAIRS.json',
                  'audit/layouts.py','audit/final_release_gate.py','audit/RELEASE_CHECKS.md'])
    files={k for k in files if k not in ('HANDOVER_VI.md','HUMAN_SIGN_OFF.md','ANTIGRAVITY_HANDOVER_VI.md',
                                        'audit/handover.py','audit/forensic_tex_check.py','audit/PHASE0_FORENSIC_FINDINGS.md')}
    for k in files:
        p=Path(k)
        assert not p.is_symlink() and p.is_file() and '..' not in p.parts and not p.is_absolute()
        if p.suffix in ('.csv','.gz'):
            assert sha(k)==approved[k], k
    return {k:Path(k).read_bytes() for k in sorted(files)}

def research():
    data=research_files()
    data['SHA256SUMS']=''.join(hashlib.sha256(v).hexdigest()+'  '+k+'\n' for k,v in data.items()).encode()
    bundle(OUT/'zenodo'/RESEARCH,data)

if __name__=='__main__':
    check()
    check('SIM_LOCK')
    latex(10)
    latex(8)
    if '--latex-only' not in sys.argv:
        research()
