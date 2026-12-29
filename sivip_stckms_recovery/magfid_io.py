import pandas as pd
from pathlib import Path
root=Path("/workspace/scratch/straw")
from preflight import *
from scipy.signal import butter,sosfiltfilt

def read(c,k,stats):
    name=f'{c}_{k}.csv'
    path=root/name
    m=next(a for a in json.loads(Path('manifest.json').read_text()) if a['local']==name)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==m['sha256']
    dot=k!='MRU'
    df=pd.read_csv(path,usecols=[1,2,3,4] if dot else [1,5,6,7,8,9,10])
    cols=['SampleTimeFine [micro_sec]']+[f'Acc_{i} [m_sec_2]' for i in 'XYZ'] if dot else ['Time_Sample [sec]']+[f'Acc_{i} [g]' for i in 'XYZ']+[f'Gyro_{i} [dps]' for i in 'XYZ']
    assert list(df.columns)==cols and np.isfinite(df.values).all()
    t=df.values[:,0]
    step=8333 if dot else .01
    dt=np.diff(t)
    assert np.allclose(dt,step,rtol=0,atol=1e-9)
    stats[name]=dict(header=path.open().readline().strip(),used=cols,n=len(t),first=t[0],last=t[-1],max_step=max(dt),missing_internal=0)
    return t,df.values[:,1:]

def array(c,stats):
    inp=[read(c,i,stats) for i in IDs]
    origin=inp[1][0][0]
    grid=None
    for t,x in inp:
        assert (x[0]==0).all()
        grid=t[1:] if grid is None else np.intersect1d(grid,t[1:])
    assert (np.diff(grid)==8333).all()
    stats['grid']=dict(origin=origin,n=len(grid),dt=.008333)
    return (grid-origin)/1e6,np.stack([x[np.searchsorted(t,grid)] for t,x in inp],axis=1)

def reference(c,t,x,stats):
    u,data=read(c,'MRU',stats)
    def smooth(time,values,fs):
        a=values[time<24]
        return sosfiltfilt(butter(3,12,fs=fs,output='sos'),a-a[(time[time<24]>2)&(time[time<24]<10)].mean(0),axis=0)
    dot=smooth(t,x.mean(1),1/.008333)
    m=smooth(u,data[:,:3]*9.80665,100)
    def align(a,b):
        ix=(t>=a)&(t<b)
        d=dot[ix[:len(dot)]].ravel()
        def corr(l):
            v=np.stack([np.interp(t[ix]+l,u[:len(m)],s) for s in m.T],1).ravel()
            return v@d/np.linalg.norm(v)/np.linalg.norm(d)
        lag=np.arange(-1500,1501)/1000
        scores=np.array([corr(l) for l in lag])
        j=scores.argmax()
        return lag[j],scores[j],scores[j]-scores[abs(lag-lag[j])>.05].max()
    lag,score,gap=align(13,19)
    alt=align(14,17)
    stats['alignment']=dict(MRU_minus_DOT_s=lag,cosine=score,gap50=gap,alternate=alt)
    g=np.deg2rad(data[:,3:])
    bias=g[(u>=2)&(u<10)].mean(0)
    stats['static_bias_rad_s']=bias.tolist()
    return u-lag,g-bias
if __name__=='__main__':
    for c in [2,3]:
        stats={}
        t,x=array(c,stats)
        u,g=reference(c,t,x,stats)
        print(c,stats['grid'],stats['alignment'])
        Path(f'schema{c}.json').write_text(json.dumps(stats,indent=2))
