"""Replay the original generator with a hook that adds only the locked veto."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
import monte, real
from kmr_select import run, P, TURN
from leakage import guarded
from summarize import stats


def with_veto(rest,x,r,fs):
    res=run(rest,x,r,fs)
    res['G']=guarded(res['M1'],x,fs)
    return res


def simulation(ratio):
    monte.run=with_veto
    return monte.trial(ratio)


def original_matches(df):
    prior=pd.read_csv('mc.csv.gz',float_precision='round_trip')
    keys=['aspect','noise_a','deg','mm','amp','truth','method']
    original=df[df.method!='G'].reset_index(drop=True)
    assert not prior.duplicated(keys).any() and len(prior)==48600
    pd.testing.assert_frame_equal(original[prior.columns],prior,check_dtype=False,rtol=1e-11,atol=1e-13)


def record(key):
    rest,x,r,fs,shake=real.load(key)
    row=run(rest,x,r,fs)['M1']
    result=guarded(row,x,fs)
    saved=dict(key=key,original=row['label'],label=result['label'],n=row['n'],passed_rows=result['supported_n'])
    stress=[]
    if key.startswith(('CH','RH','CB','RB','MM')):
        order=np.r_[np.argsort(P[0 if key.startswith('MM') else 17]),4:8]
        q=np.argmin(((r[4:,None,:2]-r[None,:4,:2])**2).sum(2),axis=1)
        for j in TURN:
            idx=order[np.r_[P[j],4+np.argsort(q)[P[j][q]]]]
            a=x[:,idx]
            h=run(rest[:,idx],a,r,fs,'joint')['M1']
            g=guarded(h,a,fs)
            assert g['supported_n']==result['supported_n']
            stress.append(dict(key=key,source='MIMU' if key.startswith('MM') else 'MAGF',
                          truth=j,original=h['label'],label=g['label'],passed_rows=g['supported_n']))
    return saved,stress


if __name__=='__main__':
    if len(sys.argv)>1:real.CACHE=Path(sys.argv[1])
    d=pd.read_csv('decisions.csv').query("method=='M1'")
    with ProcessPoolExecutor(4) as pool:
        out=list(pool.map(record,d.key))
        saved=pd.DataFrame([u for u,_ in out])
        assert (saved.set_index('key').original.sort_index()==d.set_index('key').label.sort_index()).all()
        joint=pd.DataFrame([v for _,rows in out for v in rows])
        assert len(joint)==112 and (joint.original==joint.truth).all()
        joint.to_csv('gate_joint.csv',index=False)
        saved.to_csv('gate_records.csv',index=False)
        print(saved[saved.label!=saved.original],joint.groupby('source').label.agg(['size',lambda s:(s>=0).sum()]),flush=True)
        data=pd.concat(pool.map(simulation,[.5,.75,1,1.5,2]),ignore_index=True)
    original_matches(data)
    print('PASS all 48600 original rows')
    g=data[data.method=='G'].copy()
    assert len(g)==16200
    g.to_csv('gate_trials.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    for amp,q in [('all',g),*g.groupby('amp')]:
        print(amp,stats(q))
