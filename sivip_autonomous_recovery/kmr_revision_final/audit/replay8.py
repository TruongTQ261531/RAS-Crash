"""Execute from work/. Recompute time alignment and all rate fits on identical streams."""
import sys
sys.path.insert(0,'.')
from downstream import *
from evaluate_full import align
if __name__=='__main__':
    root=Path('/workspace/scratch/kmr/signal')
    tasks=[]
    details=[]
    for row in pd.read_csv('sync.csv').query("configuration=='MC1'").itertuples():
        key=row.key
        label=int(pd.read_csv('gate_records.csv').set_index('key').loc[key,'label'])
        with np.load(root/(key+'.npz')) as a,np.load(root/(key+'_ref.npz')) as b:
            t,x=a['t'],a['x']
            q=align(t,x,b['u'],b['m'])
            assert q['synced']==row.synced
            np.testing.assert_allclose([q[k] for k in ['lag','peak','gap']],[row.lag,row.peak,row.gap],rtol=0,atol=1e-12)
            h=np.gradient(filt(b['upper'].mean(1),1/DT)[:,2],DT)
            assert h.min()<0<h.max()
            mask=(t+row.lag>=b['u'][0])&(t+row.lag<=b['u'][-1])
            details.append(dict(key=key,**q,start=t[mask][0],end=t[mask][-1],n=mask.sum(),span_x=geometry(1)[:,0].ptp() if hasattr(t,'ptp') else np.ptp(geometry(1)[:,0]),span_y=np.ptp(geometry(1)[:,1]),min_upper_alpha_z=h.min(),max_upper_alpha_z=h.max()))
            if row.synced:tasks.append((root,key,q['lag'],label))
    pd.DataFrame(details).to_csv('../audit/MC1_support.csv',index=False)
    with ProcessPoolExecutor(3) as pool:
        out=list(pool.map(record,tasks))
    a=pd.DataFrame([row for rows,_ in out for row in rows])
    a.to_csv('../audit/replay/rates.csv',index=False)
    pd.testing.assert_frame_equal(a,pd.read_csv('rate_records.csv'),atol=1e-12,rtol=0)
    print('PASS identical across 12 solves')
