"""Offline result validation. Write outputs only to a disposable directory."""
import json, tempfile, shutil, sys, os, subprocess
from pathlib import Path
from importlib.util import find_spec
if find_spec('pytest') is None:
    sys.exit(f"Missing pytest. Run {sys.executable} -m pip install -r requirements.txt")
import pandas as pd, numpy as np
from replay import prepare,src,run

def check():
    assert __debug__
    full,small=[json.load(open(k)) for k in ('inputs.json','face_inputs.json')]
    blobs=[f['sha'] for data in [full,small] for m in data.values() for f in m['files']]
    assert len(set(blobs))==len(blobs)==246
    assert sum(f['size'] for m in full.values() if m['role']!='legacy' for f in m['files'])==572416364
    T=pd.read_csv('tables/rates.csv')
    assert len(T)==352 and not T.duplicated(['key','layout','method']).any()
    np.testing.assert_allclose(T.rmse**2,T.x**2+T.y**2+T.z**2,rtol=1e-12,atol=1e-12)
    for k,m in full.items():
        d=src/'results'/('dev' if m['role']=='legacy' else m['role'])/k
        for variant in ['registered','figure']:
            q=json.load(open(d/(variant+'.json')))
            z=q['trace']
            assert q['converged'] and z[-1]['i']==len(z)-1<=120
            assert z[-1]['scaled']<1e-5 and z[-1]['condition_H_1']>0
            assert all(i['f']>j['f'] for i,j in zip(z,z[1:]))
    for k in ['C0','R0']:
        assert pd.read_csv('logs/newton'+k+'.csv').iloc[-1].scaled<1e-5
    for k,v in [('tables',[False,True,False,True]),('replication_tables',[True,False,True,True])]:
        z=json.load(open(k+'/verdict.json'))
        assert not z['empirical_B'] and [z['gates'][a] for a in ('sync','B1','B2','B3')]==v
        p=pd.read_csv(k+'/primary.csv')
        for a in pd.read_csv(k+'/intervals.csv').itertuples():
            assert abs(p[a.metric].median()-a.median)<1e-12
    f=pd.read_csv('faces/results.csv')
    v=json.load(open('faces/decision.json'))
    assert v['passed'] and v['records']==f.matched.sum()==6 and len(f)==6
    for a,b in [('gain','gain'),('absolute','abs_gain'),('agreement','agreement')]:
        assert abs(v[a]-f[b].median())<1e-12
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)
        prepare(out)
        os.environ['MPLCONFIGDIR']=str(out/'mpl')
        for d in ['faces','results','replication_tables','tables']:
            shutil.copytree(src/d,out/d,dirs_exist_ok=True)
        for p in (src/'logs').glob('*schema_*.json'):shutil.copy(p,out/'logs')
        (out/'upgrade/mimu').mkdir(parents=True)
        for file in [*src.glob('upgrade/*.csv'),src/'upgrade/mimu/scores.csv',*src.glob('logs/newton*.csv')]:
            shutil.copy(file,out/file.relative_to(src))
        run(out,'-m','pytest','-p','no:cacheprovider','-q','test_audit.py','test_science.py')
        for cmd in ['evaluate.py','evaluate_replication.py','displays.py']:
            run(out,cmd)
        for name in ('tables','replication_tables'):
            assert json.load(open(out/name/'verdict.json'))==json.load(open(src/name/'verdict.json'))
            for a in ('primary','all_metrics','intervals','sensitivity','platform'):
                pd.testing.assert_frame_equal(pd.read_csv(out/name/(a+'.csv')),pd.read_csv(src/name/(a+'.csv')),rtol=0,atol=1e-12)
        pd.testing.assert_frame_equal(pd.read_csv(out/'tables/rates.csv'),T,atol=1e-12,rtol=0)
        for p in (out/'paper').glob('*.tex'):assert p.read_bytes()==(src/'paper'/p.name).read_bytes()
        assert {f.name for f in (out/'paper').glob('*.tex')} == {f.name for f in (src/'paper').glob('*.tex')} - {'article.tex','supplement.tex','report_vn.tex'}
        for figure in ['layouts','traces','response','coverage']:
            assert (out/'paper'/f'{figure}.pdf').stat().st_size>1000
            assert (out/'paper'/f'{figure}.pdf').read_bytes()==(src/'paper'/f'{figure}.pdf').read_bytes(),figure
    print('PASS. 246 distinct source blobs, 44 converged fits, 352 rate rows, three decisions, all generated TeX inputs byte-identical and four plots rebuilt.')
if __name__=='__main__':check()
