"""New common-support audit only. Earlier synchronization results stay frozen."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.signal import butter, sosfiltfilt, sosfreqz, welch
from scipy.interpolate import interp1d

DT=.008333

def common(t,u,v,lag):
    if np.any(np.diff(t)<=0) or np.any(np.diff(u)<=0):
        raise ValueError('unordered clock')
    j=(t+lag>=u[0])&(t+lag<=u[-1])
    if not j.any():raise ValueError('disjoint clocks')
    return j,interp1d(u,v,axis=0,bounds_error=True)(t[j]+lag)

def synchronize(t,a,u,m):
    def prep(time,val,hz):
        base=val[(time>=2)&(time<10)].mean(0)
        return sosfiltfilt(butter(3,12,fs=hz,output='sos'),val-base,axis=0)
    x=prep(t,a,1/np.median(np.diff(t)))
    y=prep(u,m,1/np.median(np.diff(u)))
    keep=(t>=12)&(t<20)
    grid=t[keep]
    target=x[keep].ravel()
    if len(grid)<10 or np.linalg.norm(target)<1e-8:
        raise ValueError('no excitation')
    if grid[0]-10<u[0] or grid[-1]+10>u[-1]:
        raise ValueError('incomplete search support')
    target/=np.linalg.norm(target)
    def similarity(ms):
        times=grid+ms/1000
        b=np.stack([np.interp(times,u,c) for c in y.T],axis=1).ravel()
        return float(b@target/max(1e-14,np.linalg.norm(b)))
    coarse=np.arange(-10000,10001,10)
    scores=np.array(list(map(similarity,coarse)))
    def refine(k):
        return max((similarity(j),j) for j in range(max(-10000,k-10),min(10000,k+10)+1))
    best,where=refine(coarse[scores.argmax()])
    other=coarse[np.where(abs(coarse-where)>50,scores,-np.inf).argmax()]
    second=max(similarity(j) for j in range(max(-10000,other-10),min(10000,other+10)+1) if abs(j-where)>50)
    ratio=best/max(second,1e-12)
    return dict(lag=where*.001,score=best,second=second,ratio=ratio,passed=best>=.5 and ratio>=1.05)

def spectrum(noise):
    return welch(noise,fs=1/DT,window='hann',nperseg=240,noverlap=120,nfft=2048,detrend='constant')

def variance(freq,density,fc):
    _,b=sosfreqz(butter(4,fc,fs=1/DT,output='sos'),worN=freq,fs=1/DT)
    return np.trapezoid(density*abs(b)**4*(np.sin(2*np.pi*freq*DT)/DT)**2,freq)

def derivative(z,fc):
    return np.gradient(sosfiltfilt(butter(4,fc,fs=1/DT,output='sos'),z),DT)

def budget(k,ref,j,f,p,fc,radius):
    h=derivative(ref,fc)
    if j[0] or j[-1]:raise ValueError('shift exceeds support')
    rms=lambda x: np.sqrt(np.mean(x*x))
    left,right=[rms((h-np.roll(h,s))[j]) for s in (1,-1)]
    var=variance(f,p,fc)
    envelope=np.sqrt(var)+max(left,right)
    return dict(key=k,hz=fc,radius4=radius,variance=var,sd=np.sqrt(var),minus=left,
                plus=right,envelope=envelope,ratio=radius/envelope,inside=radius<=envelope)

def analyse():
    align=[]
    output=[]
    static=[]
    radii=pd.read_csv('tables/measurement_checks.csv').set_index('key').signed_radius
    for path in sorted(Path('upgrade/time').glob('*.npz')):
        k=path.stem
        with np.load(path) as a:
            t=a['t0']+DT*np.arange(int(a['count']))
            u=a['u']
            s=synchronize(t[:len(a['a'])],a['a'],u[:len(a['m'])],a['m'])
            static.append(spectrum(a['rest'])[1])
            if not s['passed']:
                align.append(dict(key=k,**s))
                continue
            mask,ref=common(t,u,a['g'],s['lag'])
            old=(t>=26)&(t<t[-1]-2)
            align.append(dict(key=k,**s,removed=sum(old&~mask),start=t[mask][0],end=t[mask][-1]))
            if k[1]=='B':
                # Interpolate the native stationary interval to the analysis rate.
                _,v=common(np.arange(2,10,DT),u,a['g'],0)
                f,p=spectrum(v)
                for fc in (2,4,6):
                    output.append(budget(k,ref,old[mask],f,p,fc,radii[k]))
    for path in sorted(Path('faces').glob('F*.npz')):
        with np.load(path) as a:
            g=np.deg2rad(np.median(a['gyro_z'],axis=1))
            j=np.zeros(len(g),bool)
            j[120:-120]=True
            for fc in (2,4,6):
                output.append(budget(path.stem,g,j,f,np.median(static,0),fc,radii[path.stem]))
    return pd.DataFrame(align),pd.DataFrame(output)

if __name__=='__main__':
    a,b=analyse()
    a.to_csv('upgrade/sync.csv',index=False)
    b.to_csv('upgrade/budget.csv',index=False)
    print(a[['key','lag','score','ratio','passed','removed']].to_string(index=False))
    print(b[b.hz==4].to_string(index=False))
