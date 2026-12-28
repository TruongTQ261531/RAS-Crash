from fetch import meta,path,get
from preflight import *
from scipy.signal import butter,sosfiltfilt
from scipy.interpolate import interp1d
import pandas as pd
private=Path('/workspace/scratch/autocacheB')
private.mkdir(mode=0o700,exist_ok=True)
def clean(key):
    row=meta[key]
    receipt={}
    for f in row['files']:
        k=f['id']
        p=path(key,k)
        assert p.exists() and get((key,f))
        dot=k!='MRU'
        cols=['SampleTimeFine [micro_sec]']+[f'Acc_{i} [m_sec_2]' for i in 'XYZ'] if dot else ['Time_Sample [sec]']+[f'Acc_{i} [g]' for i in 'XYZ']+[f'Gyro_{i} [dps]' for i in 'XYZ']
        a=pd.read_csv(p,usecols=cols)[cols].to_numpy(float)
        assert np.isfinite(a).all()
        if dot:
            if k=="9":first=a[0,0]
            a[:,0]=first+(a[:,0]-first+2**31)%2**32-2**31
        d=np.diff(a[:,0])
        assert (d>0).all()
        receipt[k]=dict(n=len(a),min_step=d.min(),max_step=d.max(),start=a[0,0])
        if dot:
            assert np.all(a[0,1:]==0)
            if k=='9':dot_rows=[]
            dot_rows.append(a[1:])
        else:u=a[:,0];m=a[:,1:4]*9.80665;g=np.deg2rad(a[:,4:])
    origin=receipt['10']['start']
    start=max(a[0,0] for a in dot_rows)
    end=min(a[-1,0] for a in dot_rows)
    assert all(np.max(np.diff(a[:,0]))<2.5*8333 for a in dot_rows)
    grid=np.arange(start,end+0.1,8333)
    t=(grid-origin)/1e6
    x=np.stack([interp1d(a[:,0],a[:,1:],axis=0)(grid) for a in dot_rows],axis=1)
    def sm(q,v,hz):
        return sosfiltfilt(butter(3,12,fs=hz,output='sos'),v[q<24]-v[(q>=2)&(q<10)].mean(0),axis=0)
    d=sm(t,x.mean(1),1/.008333)
    s=sm(u,m,100)
    def peak(i,j):
        idx=(t>=i)&(t<j)
        v=d[idx[:len(d)]].ravel()
        lags=np.arange(-4000,4001)/1000
        def corr(l):
            b=np.stack([np.interp(t[idx]+l,u[:len(s)],col) for col in s.T],axis=1).ravel()
            return b@v/np.linalg.norm(b)/np.linalg.norm(v)
        r=np.array([corr(l) for l in lags])
        k=r.argmax()
        return lags[k],r[k],r[k]-r[abs(lags-lags[k])>.05].max()
    lag,score,gap=peak(12,20)
    alt=peak(13,19)
    bias=g[(u>=2)&(u<10)].mean(0)
    np.savez(private/(key+'.npz'),t=t,x=x)
    np.savez(private/(key+'_score.npz'),u=u-lag,g=g-bias,lag=lag,alt=alt[0])
    receipt.update(lag=lag,score=score,gap=gap,alternate=alt,used=len(t))
    Path(f'logs/v2schema_{key}.json').write_text(json.dumps(receipt,indent=1))
    print(key,lag,round(score,3),round(gap,3),alt,len(t),flush=True)
def inputs(key):
    d=np.load(private/(key+'.npz'))
    t,x=d['t'],d['x']
    s=(t>=2)&(t<10)
    return t,x-x[s].mean(0),geometry(meta[key]['conf']),s
def score_data(key):
    d=np.load(private/(key+'_score.npz'))
    return d['u'],d['g']
if __name__=='__main__':
    import concurrent.futures
    with concurrent.futures.ProcessPoolExecutor(3) as pool:
        list(pool.map(clean,sys.argv[1:]))
