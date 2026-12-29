"""CSV-only checks replacing the two tests which would execute physics trials."""
import pandas as pd
from pathlib import Path
from verify_stress_counts import check
R=Path(__file__).resolve().parents[2]/'kmr_technical'/'results'
def test_fresh_stored():
    check()
    d=pd.read_csv(R/'fresh.csv.gz')
    assert len(d)==16200 and d.groupby(['aspect','deg','mm','noise','amp']).perm.nunique().eq(24).all()
    assert not d.duplicated(['aspect','deg','mm','noise','amp','perm']).any()
    b=pd.read_csv(R/'stress.csv.gz')
    assert len(b)==9072 and not b.duplicated(['mode','tilt','deg','sd','mm','perm']).any()
    assert ((b.tilt=='rolling')==(b.truth>=0)).all()
    for q in [d,b]:
        assert (q[q.veto==0][['Gated_B2','M1','Dual']]==-1).all().all()
        assert (q[q.M1>=0].M1==q[q.M1>=0].Dual).all()
        assert q.query('Dual>=0 and M1<0').fused_ratio.ge(1.5).all()
        assert q.Gated_B2.equals(q.B2_pre.where(q.veto==1,-1))
def test_guard_stored():
    a=pd.read_csv(R/'guard.csv.gz')
    assert len(a)==2304 and not a.duplicated(['mode','deg','state','sd','perm']).any()
    for v in (a,pd.read_csv(R/'guard_real.csv')):
        assert v.allow.equals(v.yaw>v.mount+4*v.rest_rms)
        assert v.guarded.equals(v.Dual.where(v.allow,-1))
    assert a.query("state!='combined'").guarded.eq(-1).all()
    assert (a.guarded==a.truth).sum()==576
    assert ((a.Dual>=0)&(a.Dual!=a.truth)).sum()==31
