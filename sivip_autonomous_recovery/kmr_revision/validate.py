"""Offline audits of independent formulae and the signed decisions."""
from pathlib import Path
import json,sys
import numpy as np,pandas as pd
from kmr_select import P
def verify():
    d=pd.read_csv('decisions.csv')
    assert not d.duplicated(['key','method']).any()
    hist=pd.concat([pd.read_csv('../'+k+'/primary.csv') for k in ['tables','replication_tables']])
    b=hist.merge(d.query("method=='B1'"),on='key',validate='one_to_one')
    assert len(b)==18 and (b.label==b.chosen).all()
    np.testing.assert_allclose(b.ratio_y,b.margin,rtol=1e-9)
    for df in [d,pd.read_csv('mc.csv.gz')]:
        sub=df[~df.method.isin(['B1','B2'])]
        keep=(sub.ratio>=1.5)&(sub.power>16*sub.noise)&(sub.excited==True)
        assert np.array_equal(sub.label,np.where(keep,sub.top,-1))
    m=pd.read_csv('mc.csv.gz')
    assert len(m)==48600 and not m.duplicated(['method','aspect','noise_a','deg','mm','amp','truth']).any()
    assert m.groupby(['aspect','noise_a','deg','mm','amp','truth']).size().eq(3).all()
    from gated_evidence import simulation_rows, measured
    measured()
    m=simulation_rows()
    for r in pd.read_csv('monte_summary.csv').itertuples():
        g=m[m.method==r.method]
        acc=g.label.ge(0)
        bad=((g.amp==0)|(g.truth!=g.label))&acc
        assert bad.sum()==r.wrong and acc.sum()==r.accept
        np.testing.assert_allclose([bad.mean(),bad.sum()/acc.sum()],[r.far,r.risk],atol=1e-13,rtol=0)
    u=pd.read_csv('direct.csv')
    e=pd.read_csv('stress.csv')
    q=u.merge(e,on=['group','method','key','truth'],validate='one_to_one')
    assert len(q)==2856 and (q.label_x==q.label_y).all() and (q.top_x==q.top_y).all()
    np.testing.assert_allclose(q.ratio_x,q.ratio_y,rtol=1e-7,atol=1e-10)
    assert (q[(q.group=='joint')&(q.method=='B2')].tie).all()
    f=pd.read_csv('full.csv')
    assert len(f.query("source=='upper'"))==144
    assert set(f.query("source=='external'").key)==set(pd.read_csv('sync.csv').query('synced').key)
    w=f[f.label>=0]
    np.testing.assert_allclose(1-w.selected/w.drawing,w.gain,atol=1e-12,rtol=0)
    np.testing.assert_allclose(1-w.after/w.disagreement,w.inter_gain,atol=1e-12,rtol=0)
    assert f[f.label<0].selected.isna().all()
    for r in f.query("method=='M1' and key in ['CB0','TT0']").itertuples():
        t=np.load(f'trace_{r.key}_{r.source}.npz')
        assert len(t['t'])==r.n and np.all(np.diff(t['t'])>0)
        for key in ['D','R']:
            err=np.sqrt(np.mean((t[key]-t['ideal'])**2))
            np.testing.assert_allclose([err,(t[key]>0).mean()],[getattr(r,'err_'+key),getattr(r,'positive_'+key)],rtol=0,atol=1e-12)
    assert pd.read_csv('clock_exception.csv')['pass'].all()
    assert not json.load(open('../CHECKPOINT_FINAL.json'))['first']['empirical_B']
    assert not json.load(open('../CHECKPOINT_FINAL.json'))['replication']['empirical_B']
    print('PASS historical B1, 16200 MC draws, 2856 direct stress decisions, common-domain metrics, figure arrays')
def independent(root):
    # Direct affine regressions and eigenvalue clipping in place of analytic distances.
    from scipy.signal import butter,sosfiltfilt
    from kmr_select import geometry
    d=pd.read_csv('decisions.csv')
    for row in pd.read_csv('support.csv').itertuples():
        a=np.load(root/(row.key+'.npz'))
        t,x=a['t'],a['x']
        r=geometry(1 if row.conf=='MC1' else row.conf)
        rest=x[(t>=2)&(t<10)]
        sos=butter(4,4,fs=1/.008333,output='sos')
        y=sosfiltfilt(sos,x-rest.mean(0),axis=0)[t>=10]
        noise=sosfiltfilt(sos,rest-rest.mean(0),axis=0)[30:-30]
        for b in d[(d.key==row.key)&d.method.isin(['M1','B3'])].itertuples():
            n=4 if b.method=='B3' else 8
            k=2 if n==4 else 3
            strength=lambda v:np.sqrt(np.sum(np.var(v[:,:n],axis=1),axis=1)*n)
            v=y[strength(y)>np.percentile(strength(noise),99.9),:n]
            assert len(v)==b.n
            prices=[]
            for p in P:
                coords=r[:n,:k].copy()
                coords[:4]=r[p,:k]
                design=np.column_stack((np.ones(n),coords))
                q,h=np.linalg.qr(design)
                vec=q.T@v
                err=np.sum((v-q@vec)**2)
                G=(np.linalg.inv(h)@vec)[:,1:,:k]
                w=np.linalg.eigvalsh((G+G.transpose(0,2,1))/2)
                if n==4:pen=np.sum(np.clip(w,0,None)**2)
                else:
                    target=np.minimum(0,w[:,:2].mean(1))
                    pen=np.sum((w[:,:2]-target[:,None])**2)+np.sum(w[:,2]**2)
                prices.append((err+n*np.min(coords[0]**2)*pen)/len(v))
            assert np.argmin(prices)==b.top
            np.testing.assert_allclose(sorted(prices)[1]/min(prices),b.ratio,rtol=1e-9)
        print(row.key,'QR confirmed',flush=True)
if __name__=='__main__':
    verify()
    if len(sys.argv)>1:independent(Path(sys.argv[1]))
