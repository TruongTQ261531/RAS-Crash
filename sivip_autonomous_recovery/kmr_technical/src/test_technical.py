import hashlib,json
import numpy as np,pandas as pd
import pytest
from kmr_select import run,filt,geometry,P,TURN
from methods import compare,rank
from leakage import supported
from report import R,ci
from branch import choose,mismatch
from probe import DT
from sim import fresh,stress
from consensus import decisions

def test_fixed_sources():
    for ledger in ['rate','simulation','guard']:
        for line in (R.parent/'records'/(ledger+'.sha256')).read_text().splitlines():
            h,p=line.split()
            assert hashlib.sha256((R.parent/p).read_bytes()).hexdigest()==h

@pytest.mark.parametrize('idx',range(5))
def test_original_rules(idx):
    rng=np.random.default_rng(idx)
    rest=rng.normal(0,.015,(80,8,3))
    x=filt(rng.normal(0,.4,(160,8,3)),40)
    r=geometry(2)
    for design in ['joint','lower']:
        m=run(rest,x,r,40,design)
        a=compare(rest,x,r,40,design)
        assert a['B2']==m['B2']['label'] and a['M1_pre']==m['M1']['label']
        assert a['veto']==supported(x,m['M1']['tau'],40)[0]
        for k,n in [('M1','m_ratio'),('B2','b_ratio'),('B3','face_ratio')]:
            np.testing.assert_allclose(m[k]['ratio'],a[n],atol=1e-10,rtol=1e-9)
        if design=='joint':assert a['Gated_B2']==-1

def test_fresh_ledger():
    d=pd.read_csv(R/'fresh.csv.gz')
    assert len(d)==16200 and d.groupby(['aspect','deg','mm','noise','amp']).perm.nunique().eq(24).all()
    assert not d.duplicated(['aspect','deg','mm','noise','amp','perm']).any()
    for i in range(5):
        a=next(fresh(i))
        np.testing.assert_allclose(d.iloc[i*3240][list(a)].astype(float),list(a.values()),rtol=1e-8,atol=1e-12)
    b=pd.read_csv(R/'stress.csv.gz')
    assert len(b)==9072 and not b.duplicated(['mode','tilt','deg','sd','mm','perm']).any()
    for i in [0,8,17,25,41]:
        for k,v in next(stress(i)).items():
            y=b.iloc[216*i][k]
            if isinstance(v,str):assert v==y
            else:np.testing.assert_allclose(v,y,rtol=1e-8,atol=1e-12)
    assert ((b.tilt=='rolling')==(b.truth>=0)).all()
    for q in [d,b]:
        assert (q[q.veto==0][['Gated_B2','M1','Dual']]==-1).all().all()
        assert (q[q.M1>=0].M1==q[q.M1>=0].Dual).all()
        assert q.query('Dual>=0 and M1<0').fused_ratio.ge(1.5).all()
        assert q.Gated_B2.equals(q.B2_pre.where(q.veto==1,-1))

def test_upper_anchor_and_static():
    rng=np.random.default_rng(5); r=geometry(1)
    rest=rng.normal(0,1e-6,(80,8,3))
    blank=np.zeros((160,8,3))
    a=compare(rest,blank,r,40)
    for m in ['Gated_B2','M1','Dual','Spectral','Geometry']:assert a[m]==-1
    for p in [0,17,13]:
        D=r.copy();D[:4]=r[P[p]]
        X=D@rng.normal(size=(160,3,3))
        a=compare(rest,X,r,40)
        assert a['Geometry']==a['Spectral']==p

def test_no_pseudo_replication():
    z=pd.read_csv(R/'record_intervals.csv')
    assert z.loc[z.group=='MIMU','n'].eq(10).all()
    assert z.loc[z.group=='historical','n'].eq(18).all()
    assert abs(ci(10,10)['lower']-.025**.1)<1e-10
    q=pd.read_csv(R/'observed.csv').set_index('key')
    assert set(q.index[q.M1!=q.Dual])=={'D3','CN0','CH4'}
    assert (q.loc[['CH4','D3','CB0','CN0'],'Dual']==17).all()
    t=pd.read_csv(R/'joint.csv')
    assert len(t)==112 and t.groupby('key').truth.nunique().eq(4).all()
    assert t.Gated_B2.eq(-1).all() and t.Dual.eq(t.truth).all()

def test_signed_increments():
    a=np.arange(2000)[:,None]*np.array([[0.,0.,DT]])
    y=np.tile([0.,0.,1.],(2000,1))
    assert mismatch(a,y)<1e-20<mismatch(-a,y)
    assert choose([1,0],[True,False])==0 and choose([1.,1.],[True,True])==0
    with pytest.raises(ArithmeticError):choose([1,0],[False,False])

def test_frozen_trajectories():
    for name,digest in json.load(open(R/'branch_lock.json')).items():
        assert hashlib.sha256((R/name).read_bytes()).hexdigest()==digest
    d=pd.read_csv(R/'branches.csv')
    assert len(d)==24 and d.converged.all() and d.scaled.lt(1e-5).all()
    for (k,j),q in d.groupby(['key','layout']):
        with np.load(R/f'{k}_{j}.npz') as u:
            scores=[mismatch(u[str(i)],u['skew']) for i in [0,1]]
            np.testing.assert_allclose(q.score,scores,rtol=0,atol=1e-12)
            assert choose(scores,[True,True])==np.argmax(q.selected.to_numpy())
    s=pd.read_csv(R/'filter_audit.csv')
    np.testing.assert_allclose(s.forward,s['skew']+s.innovation+s.cross,rtol=0,atol=1e-11)
    pd.testing.assert_frame_equal(decisions(),pd.read_csv(R/'consensus.csv'))
    a=pd.read_csv(R/'paired_rates.csv')
    assert len(a)==6 and a.gain.gt(0).all()
    z=pd.read_csv(R/'rates.csv')
    for row in z.itertuples():
        assert np.isclose(row.vector,np.linalg.norm([row.x,row.y,row.z]),atol=1e-12,rtol=0)

def test_secondary_safeguard():
    from safety import trial
    a=pd.read_csv(R/'guard.csv.gz')
    assert len(a)==2304 and not a.duplicated(['mode','deg','state','sd','perm']).any()
    q=a[(a['mode']=='random')&(a.deg==2)&(a.state=='pitch')]
    pd.testing.assert_frame_equal(q.reset_index(drop=True),trial(('random',2.,'pitch')),check_dtype=False)
    for v in (a,pd.read_csv(R/'guard_real.csv')):
        assert v.allow.equals(v.yaw>v.mount+4*v.rest_rms)
        assert v.guarded.equals(v.Dual.where(v.allow,-1))
    assert a.query("state!='combined'").guarded.eq(-1).all()
    assert (a.guarded==a.truth).sum()==576
    assert ((a.Dual>=0)&(a.Dual!=a.truth)).sum()==31

def test_rate_agreement_and_consensus():
    raw=pd.read_csv(R/'rates.csv')
    prev=pd.read_csv(R.parent/'records/rate_records.csv').set_index(['key','method'])
    for row in raw[raw.init==1].itertuples():
        orig=prev.loc[row.key,'drawing' if row.layout==0 else 'registered']
        assert row.n==orig.n
        np.testing.assert_allclose(row.vector,orig.vector,rtol=0,atol=1e-12)
    assert decisions().query("init == -1")[['key','layout']].values.tolist()==[['TT1',17]]
    d=pd.read_csv(R/'paired_rates.csv')
    assert (d.leave_out_pooled_D>d.leave_out_pooled_R).all()
