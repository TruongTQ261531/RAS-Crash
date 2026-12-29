"""Exact replay for a post hoc sign diagnostic. No post hoc sign changes."""
from downstream import *


def replay(item):
    key,lag,root=item
    with np.load(root/(key+'.npz')) as a:
        t,x=a['t'],a['x']
    rest=(t>=2)&(t<10)
    label=int(pd.read_csv('gate_records.csv').set_index('key').loc[key,'label'])
    w,ok,h=estimate(x-x[rest].mean(0),rest,label)
    assert ok
    with np.load(root/(key+'_ref.npz')) as a:
        u,g=a['u'],a['g']
    g-=g[(u>=2)&(u<10)].mean(0)
    mask=(t+lag>=u[0])&(t+lag<=u[-1])
    y=filt(interp1d(u,g,axis=0,bounds_error=True)(t[mask]+lag),1/DT)
    z=filt(w[mask],1/DT)
    scores=pd.read_csv('rate_records.csv').query("method=='registered' and key==@key")
    np.testing.assert_allclose(np.sqrt(np.mean((y-z)**2,axis=0)),scores[AXES[:3]].values[0],atol=1e-12,rtol=0)
    p,q=z[:,2],y[:,2]
    return dict(key=key,z_cosine=p@q/np.linalg.norm(p)/np.linalg.norm(q),
                z_rmse=np.sqrt(np.mean((p-q)**2)),magnitude_rmse=np.sqrt(np.mean((abs(p)-abs(q))**2)))

if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/workspace/scratch/kmr/signal')
    sync=pd.read_csv('sync.csv').query("configuration=='MC1' and synced")
    with ProcessPoolExecutor(3) as pool:
        out=pd.DataFrame(pool.map(replay,[(row.key,row.lag,root) for row in sync.itertuples()]))
    out.to_csv('sign.csv',index=False)
    print(out.to_string(index=False))
