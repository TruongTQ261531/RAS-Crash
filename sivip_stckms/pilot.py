import time,resource
import pandas as pd
from preflight import *
from magfid_io import array,reference
from spatial import calibrate,fields
from temporal import integrate,rts,batch
from ml import spatial_ml

def estimate(t,x,r):
    start=time.perf_counter()
    dt=float(np.median(np.diff(t)))
    assert np.allclose(np.diff(t),dt)
    static=(t>=2)&(t<10)
    use=t>=24
    results={}
    costs={}
    def measure(name,fn,*args):
        z=time.perf_counter(),time.process_time()
        value=fn(*args)
        costs[name]=dict(wall_s=time.perf_counter()-z[0],cpu_s=time.process_time()-z[1],
                         cumulative_peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
        return value
    a,diag=measure("calibration",calibrate,t,x,r)
    y,R,res=measure('LS',fields,a,r,static)
    rms=lambda v: np.sqrt(np.mean(v*v,axis=0))
    diag.update(resid_by_DOT=rms(np.linalg.norm(res[use],axis=2)).tolist(),
                nullspace_rms=np.sqrt(np.mean(res[use]**2)),tensor_rms=rms(y[use,3:]).tolist(),
                static_tensor_rms=rms(y[static,3:]).tolist(),joint_cov=R.tolist(),
                max_abs_cross_corr=abs(np.corrcoef(y[static].T)[:3,3:]).max())
    sigma=np.std(res[static])*np.sqrt(2)
    y=y[use]
    results['GF-Int']=measure('GF-Int',integrate,y,dt)
    for name,pair in [('Skog-ML',False),('SMIMU-gated',True)]:
        results[name],diag[name]=measure(name,spatial_ml,a[use],r,y,dt,sigma,pair)
    results['NAA-EKF'],results['GF-RTS']=measure('EKF+RTS',rts,y,R,dt)
    results['GF-RTS-Full']=measure('RTS-Full',rts,y,R,dt,True)[1]
    v,S,_=measure('IRLS',fields,a,r,static,True)
    v=v[use]
    no_rot,_=calibrate(t,x,r,False)
    raw,Q,_=fields(no_rot,r,static,True)
    for name,obs,V,end in [('ST-NoEnd',v,S,False),('ST-Full',v,S,True),
                ('ST-noRotation',raw[use],Q,False),('ST-noIRLS',y,R,False)]:
        results[name],diag[name]=measure(name,batch,obs,V,dt,end)
    results['ST-noBatch']=measure('ST-noBatch',rts,v,S,dt)[1]
    results['ST-noTensor']=measure('ST-noTensor',integrate,v,dt)
    assert all(np.isfinite(o).all() for o in results.values())
    diag.update(costs=costs,total_wall=time.perf_counter()-start)
    return t[use],results,diag

def score(c,t,out,u,g,stats):
    assert stats['alignment']['MRU_minus_DOT_s']=={2:.681,3:.381}[c]
    lag=stats['alignment']['MRU_minus_DOT_s']
    rows=[]
    for label,offset in [('nominal',0),('alt',stats['alignment']['alternate'][0]-lag),
                          ('minus5ms',-.005),('plus5ms',.005),('early',0),('late',0)]:
        b=0.
        if label in ['early','late']:
            a=2 if label=='early' else 6
            b=g[(u+lag>=a)&(u+lag<a+4)].mean(0)
        # identical reference indices under all time shifts
        ix=(u>=26)&(u<t[-1]-2)
        y=g[ix]-b
        norm=np.linalg.norm(y,axis=1)
        bins={'all':np.ones(len(y),bool)}
        if label=='nominal':bins.update(static=norm<.02,weak=(norm>=.02)&(norm<.2),strong=norm>=.2)
        for name,est in out.items():
            e=np.stack([np.interp(u[ix]-offset,t,col) for col in est.T],1)-y
            for key,m in bins.items():
                q=np.sqrt(np.mean(e[m]**2,0)) if m.any() else np.full(3,np.nan)
                rows.append(dict(conf=c,ref=label,method=name,region=key,n=int(m.sum()),x=q[0],y=q[1],z=q[2],vector=np.linalg.norm(q)))
    return rows

def run():
    folder=Path('results')
    folder.mkdir()
    rows=[]
    for c in [2,3]:
        stats={}
        t,x=array(c,stats)
        grid,out,diag=estimate(t,x,geometry(c))
        # No reference is passed to estimate.
        u,g=reference(c,t,x,stats)
        assert stats==json.loads(Path(f'schema{c}.json').read_text()) or json.loads(json.dumps(stats))==json.loads(Path(f'schema{c}.json').read_text())
        (folder/f'diagnostics{c}.json').write_text(json.dumps(diag,indent=2))
        np.savez_compressed(folder/f'pred{c}.npz',t=grid,**out,reference_time=u,reference=g)
        rows.extend(score(c,grid,out,u,g,stats))
    df=pd.DataFrame(rows)
    df['comparator']=np.where(df.method.str.endswith('Full'),'GF-RTS-Full','GF-RTS')
    base=df.set_index(['conf','ref','region','method']).vector
    df['gain_abs']=[base[c,s,k,b]-v for c,s,k,b,v in zip(df.conf,df.ref,df.region,df.comparator,df.vector)]
    df['gain_pct']=100*df.gain_abs/(df.vector+df.gain_abs)
    df.to_csv(folder/'metrics.csv',index=False)
    print(df[(df.ref=='nominal')&(df.region=='all')].to_string(index=False))
if __name__=='__main__':run()
