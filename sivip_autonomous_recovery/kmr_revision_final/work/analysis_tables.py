import pandas as pd
import numpy as np
from displays import table
from pathlib import Path


def components():
    d=pd.read_csv('decomposition.csv')
    cells=[]
    for (key,method),b in d.groupby(['key','method']):
        assert len(b)==24 and b['index'].nunique()==24
        assert np.allclose(b.c0,b.E.min())
        assert np.allclose(b.J,b.E+b.W)
        p,q=b.sort_values('J').iloc[:2].itertuples(index=False)
        assert p.index==17 and abs(p.E-p.c0)<1e-12
        assert abs(q.without_floor-(q.J-p.c0)/(p.J-p.c0))<1e-10
        cells.append([key,method,p.n,p.index,q.index,*[f'{1000*v:.3f}' for v in (p.E,p.W,q.E,q.W)],f'{q.ratio:.3f}',f'{q.without_floor:.3f}'])
    table('components',cells)


import json


def revised():
    info=json.load(open('decision.json'))
    s=info['sim']['M1']
    base=info['sim']['M1-base']
    assert s['passed'] and not base['passed']
    motion=pd.read_csv('motion.csv')
    n=int(motion.query("amp==0 and method=='M1'").n.item())
    assert n==3240
    table('ablation',[(label,b['accept'],b['wrong'],f"{100*b['coverage']:.2f}",f"{100*b['risk']:.4f}",f"{b['translations']}/{n}")
                      for label,b in [('M1 without veto',base),('M1 with veto',s)]])
    a=pd.read_csv('rate_records.csv')
    assert len(a)==12 and a.converged.all() and (a.scaled<1e-5).all()
    traces=json.load(open('rate_traces.json'))
    assert len(traces)==12
    for r in a.itertuples():
        hist=traces[r.key+'_'+r.method]
        assert len(hist)==r.iterations+1 and r.iterations<=240
        assert all(h['f']>=k['f']-1e-9 for h,k in zip(hist,hist[1:]))
        np.testing.assert_allclose(r.vector,np.linalg.norm([r.x,r.y,r.z]),atol=1e-12,rtol=0)
    b=a[a.method=='drawing'].set_index('key').sort_index()
    g=a[a.method=='registered'].set_index('key').sort_index()
    assert (b.n==g.n).all()
    pairs=pd.read_csv('full.csv').query("method=='M1' and source=='external' and key.str.startswith('TT')",engine='python').set_index('key')
    assert (pairs.n.sort_index()==b.n).all()
    cells=[]
    rows=[]
    for dim in ('x','y','z','vector'):
        delta=1-g[dim]/b[dim]
        row=dict(axis=dim,drawing_median=b[dim].median(),registered_median=g[dim].median(),
                 gain=delta.median(),improved=int((delta>0).sum()),n=len(b),
                 drawing_pooled=np.sqrt(np.average(b[dim]**2,weights=b.n)),
                 registered_pooled=np.sqrt(np.average(g[dim]**2,weights=g.n)))
        cells.append(row)
        rows.append((dim.capitalize() if dim=='vector' else '$'+dim+'$',f"{row['drawing_median']:.4f}",f"{row['registered_median']:.4f}",f"{100*row['gain']:.2f}",f"{row['improved']}/{len(b)}"))
    table('rates',rows)
    pd.DataFrame(cells).to_csv('rate_summary.csv',index=False)
    v=cells[-1]
    assert g.vector.idxmax()=='TT1' and (g.vector>b.vector).sum()==1
    num=dict(Accepted=s['accept'],Translations=n,Lost=base['correct']-s['correct'],High=f"{100*s['high']:.0f}",
             JointA=info['joint_correct']['MAGF'],JointB=info['joint_correct']['MIMU'],
             DrawBad=f"{b.loc['TT1','vector']:.3f}",RegBad=f"{g.loc['TT1','vector']:.3f}",
             DrawPool=f"{v['drawing_pooled']:.3f}",RegPool=f"{v['registered_pooled']:.3f}",
             RateGain=f"{100*v['gain']:.2f}",Nconv=len(a))
    sign=pd.read_csv('sign.csv').set_index('key').sort_index()
    np.testing.assert_allclose(sign.z_rmse,g.z,atol=1e-12,rtol=0)
    num['Sign']=f"{sign.loc['TT1','z_cosine']:.3f}"
    num['AbsZ']=f"{sign.loc['TT1','magnitude_rmse']:.3f}"
    Path('paper/revised.tex').write_text(''.join(r'\newcommand{\val'+k+'}{'+str(value)+'}\n' for k,value in num.items()))


if __name__=='__main__':
    components()
    revised()
