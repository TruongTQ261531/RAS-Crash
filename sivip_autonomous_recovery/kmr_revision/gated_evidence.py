"""Audit all saved gate decisions and construct the versioned trial table."""
import pandas as pd
import numpy as np


def simulation_rows():
    d=pd.read_csv('mc.csv.gz',float_precision='round_trip')
    g=pd.read_csv('gate_trials.csv.gz',float_precision='round_trip')
    orig=d.query("method=='M1'").reset_index(drop=True)
    assert len(g)==len(orig)==16200
    pd.testing.assert_frame_equal(orig.drop(columns=['method','status','label']),
        g.drop(columns=['method','status','label','supported_n']),check_dtype=False,atol=1e-13,rtol=1e-11)
    assert (g.supported_n<=orig.n).all()
    assert (g.label==orig.label.where(g.supported_n>=40,-1)).all()
    assert (g.amp==0).sum()==3240 and (g[g.amp==0].label<0).all()
    assert (g[g.label>=0].label==g[g.label>=0].truth).all()
    d.loc[d.method=='M1','method']='M1-base'
    g['method']='M1'
    return pd.concat([d,g],ignore_index=True)


def measured():
    saved=pd.read_csv('decisions.csv').query("method=='M1'").set_index('key').sort_index()
    r=pd.read_csv('gate_records.csv').set_index('key').sort_index()
    assert len(saved)==len(r)==46
    assert (r.original==saved.label).all()
    assert (r.label==r.original.where(r.passed_rows>=np.where(r.index.str.startswith('MM'),62,120),-1)).all()
    assert (r.original==r.label).all()
    j=pd.read_csv('gate_joint.csv')
    assert (j.label==j.truth).all() and not j.duplicated(['key','truth']).any()
    assert (j.groupby('key').size()==4).all()
    assert set(j.truth)=={0,7,17,22}
    count=j.groupby('source').size().to_dict()
    assert count=={'MAGF':72,'MIMU':40}
    return count
