"""Rebuild the measured cohorts offline, with unchanged numerical code in a disposable directory."""
import hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
import pandas as pd

src=Path(__file__).resolve().parent
def locks():
    for f in ['split','confirm','reserve','face','logs/analysis']:
        subprocess.run(['sha256sum','--quiet','-c',f+'.sha256'],cwd=src,check=True)
    if (src/'evidence.sha256').exists():
        subprocess.run(['sha256sum','--quiet','-c','evidence.sha256'],cwd=src,check=True)

def prepare(out,raw=None):
    # Only replace the absolute storage prefix in transient copies after verifying all locks.
    for p in src.glob('*.py'):
        dest=out/p.name
        code=p.read_text()
        if p.name in ('fetch.py','io_mag.py','phase2_io.py','face_test.py','crosscheck.py','independent.py','magfid_io.py'):
            code=code.replace('/workspace/scratch/', './scratch/')
        dest.write_text(code)
    for p in ['inputs.json','face_inputs.json']:
        shutil.copy(src/p,out/p)
    for d in ['scratch','logs','faces','paper']:
        (out/d).mkdir()
    if raw is None:return
    for d in ['straw','autodata','facestudy']:
        (out/'scratch'/d).symlink_to((raw/d).resolve(strict=True),target_is_directory=True)
    # Precheck inputs to prevent any attempt at downloading.
    n=0
    for k,m in json.loads((src/'inputs.json').read_text()).items():
        for f in m['files']:
            path=raw/('straw/'+str(m['conf']) if m['role']=='legacy' else 'autodata/'+k)
            b=Path(str(path)+'_'+f['id']+'.csv').read_bytes()
            assert len(b)==f['size'] and hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==f['sha']
            n+=1
    j=0
    for k,m in json.loads((src/'face_inputs.json').read_text()).items():
        expected=json.loads((src/f'logs/slice_{k}.json').read_text())
        for f in m['files']:
            b=(raw/'facestudy'/f['sha']).read_bytes()
            assert len(b)==230000 and hashlib.sha256(b).hexdigest()==expected[f['sha']]
            j+=1
    print('verified',n,'complete files and',j,'slices')
    assert (n,j)==(198,48)
def run(out,*args):
    print('running', *args,flush=True)
    subprocess.run([sys.executable,'-B',*args],check=True,cwd=out)
def run_all(raw):
    locks()
    with tempfile.TemporaryDirectory(prefix='magfid-replay-') as td:
        out=Path(td)
        prepare(out,raw)
        for m,roles,mod,agg in [('io_mag',['dev','confirm'],'hypothesis','evaluate'),('phase2_io',['reserve'],'replication','evaluate_replication')]:
            for role in roles:
                keys=[k for k,v in json.loads((src/'inputs.json').read_text()).items() if v['role']==role or (role=='dev' and v['role']=='legacy')]
                run(out,m+'.py',*keys)
                # Invoke the locked evaluate() functions, after checking original hashes in locks().
                run(out,'-c',f'from {mod} import evaluate\nfrom concurrent.futures import ProcessPoolExecutor\nwith ProcessPoolExecutor(4) as pool: list(pool.map(evaluate, {keys!r}, [{role!r}]*{len(keys)}))')
            run(out,agg+'.py')
        run(out,'face_test.py')
        run(out,'independent.py','--raw')
        run(out,'crosscheck.py','--raw')
        count=0
        for d in ['results','tables','replication_tables','faces']:
            for p in sorted((out/d).rglob('*.csv')):
                expected=src/p.relative_to(out)
                pd.testing.assert_frame_equal(pd.read_csv(p),pd.read_csv(expected),atol=1e-10,rtol=0)
                count+=1
        assert count==78,count
        for f in ['tables/verdict.json','replication_tables/verdict.json','faces/decision.json']:
            assert json.loads((src/f).read_text())==json.loads((out/f).read_text())
        for f in (out/'results').glob('*/*/*.json'):
            x,y=[json.loads(p.read_text()) for p in (f,src/f.relative_to(out))]
            assert x['converged']==y['converged'] and x['trace'][-1]['i']==y['trace'][-1]['i']
        print('PASS',count,'CSV tables, 3 verdicts and all convergence flags and update counts')
if __name__=='__main__':
    assert __debug__
    os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    run_all(Path(sys.argv[1]).resolve(strict=True))
