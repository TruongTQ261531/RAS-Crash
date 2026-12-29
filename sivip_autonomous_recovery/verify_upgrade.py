"""Independent calculations for the extension. No file writes."""
from pathlib import Path
from itertools import permutations
import numpy as np
import pandas as pd
from scipy.signal import butter, filtfilt, welch
from scipy.fft import rfft, rfftfreq
import json, re, hashlib
from bibliography import render
from sim_identifiability import outputs,table
from translation_screen import aggregate
from support_clock import analyse
from ig_cfd import Diagnostic,layout

def frame(a,p):
    pd.testing.assert_frame_equal(a,pd.read_csv(p,dtype={'order':str}),rtol=2e-10,atol=1e-11)

def check_trials():
    frame(table(),'upgrade/s4.csv')
    d=pd.read_csv('upgrade/trials.csv.gz')
    z=pd.read_csv('upgrade/guard_trials.csv.gz')
    for x in (d,z):
        k=['ratio','sigma','deg','mm','amp','rep','truth']
        assert len(x)==64800 and not x.duplicated(k).any()
        assert list(x[k].nunique())==[5,3,3,3,5,4,24]
    assert np.array_equal(d.label,np.where((d.windows>1)&(d.margin>=1.2)&(d['corr']>=.8)&(d.agreement>=.2),d.best,-1))
    assert np.array_equal(z.label,np.where(z.excluded_translation,z.original,-1))
    frame(outputs(d),'upgrade/simulation.csv')
    frame(aggregate(z),'upgrade/guard.csv')
    for x,col in [(d,'label'),(z,'original'),(z,'label')]:
        accepted=x[col]!=-1
        bad=accepted&((x.amp==0)|(x[col]!=x.truth))
        print('accepted, wrong, translation decisions',int(accepted.sum()),int(bad.sum()),int(accepted[x.amp==0].sum()))
    a=np.load('upgrade/cb0_shake.npz')
    t,v=a['t'],a['x']
    b=Diagnostic(layout(.109,.157,.161),1/.008333)
    frame(pd.DataFrame([dict(start=i,end=j,**b(v[(t>=2)&(t<10)],v[(t>=i)&(t<j)]))
                        for i,j in [(13,19),(12,20)]]),'upgrade/cb0.csv')

def check_mimu():
    # Orthogonal bases, BA-form filtering and direct edge differences.
    order=list(permutations(range(4)))
    df=pd.read_csv('upgrade/mimu/scores.csv')
    assert len(df)==240 and not df.duplicated(['experiment','truth']).any()
    b,a=butter(4,8/62.5)
    side=.0189
    def contrast(x,nw,ne,sw,se):
        p,q,u,v=(x[:,i] for i in [nw,ne,sw,se])
        return ((q+v-p-u)[:,1]-(p+q-u-v)[:,0])/(4*side)
    for i in range(1,11):
        source=np.load(f'upgrade/mimu/exp_{i}.npz')
        r=source['r']
        raw=source['motion']
        rest=source['rest']
        n=len(raw)//62
        x=filtfilt(b,a,raw[:62*n]-rest.mean(0),axis=0)
        u=contrast(x,6,5,4,7)
        noise=contrast(filtfilt(b,a,rest-rest.mean(0),axis=0),6,5,4,7)[15:-16].std()
        good=u.reshape(n,62).std(axis=1)>max(.15,4*noise)
        assert good.sum()>=2
        x=x[np.repeat(good,62)]
        u=u[np.repeat(good,62)]
        covariance=np.einsum('tik,tjk->ij',x,x)
        costs=[]
        for p in order:
            coords=r.copy()
            coords[:4]=r[list(p)]
            Q=np.linalg.qr(np.column_stack([np.ones(8),coords]))[0]
            costs.append(np.trace(covariance)-np.trace(Q.T@covariance@Q))
        # Relabeling permutes the cost list bijectively.
        ratio=sorted(costs)[1]/min(costs)
        best=np.array(order[np.argmin(costs)])
        y=contrast(x,*np.argsort(best)[[0,2,3,1]])
        corr=np.corrcoef(u,y)[0,1]
        for row in df[df.experiment==i].itertuples():
            p=list(order[row.truth])
            j=order.index(tuple(best[p]))
            base=contrast(x,p[0],p[2],p[3],p[1]) if j else np.zeros_like(u)
            gain=1-np.linalg.norm(u-y)/np.linalg.norm(u-base)
            np.testing.assert_allclose([row.windows,row.best,row.corr,row.agreement,row.margin,row.noise],
                                       [sum(good),j,corr,gain,ratio,noise],rtol=1e-8,atol=1e-9)
            assert row.label==(j if ratio>=1.2 and corr>=.8 and gain>=.2 else -1)
    print('MIMU independent QR and opposite-edge calculation verified all 240 assignments')

def check_spectra():
    align,budget=analyse()
    frame(align,'upgrade/sync.csv')
    frame(budget,'upgrade/budget.csv')
    dt=.008333
    def spectral(x):return welch(x,fs=1/dt,nperseg=240,nfft=2048)
    from scipy.signal import freqz
    for row in budget.itertuples():
        if row.key.startswith('F'):
            psd=[spectral(np.load(p)['rest'])[1] for p in Path('upgrade/time').glob('*.npz')]
            density=np.median(psd,0)
        else:
            a=np.load('upgrade/time/'+row.key+'.npz')
            density=spectral(np.interp(np.arange(2,10,dt),a['u'],a['g']))[1]
        freq=np.arange(1025)*2*np.pi/2048
        h=freqz(*butter(4,row.hz*2*dt),worN=freq)[1]
        v=np.sum(density*np.abs(h**2*(np.exp(1j*freq)-np.exp(-1j*freq))/(2*dt))**2)/(2048*dt)
        assert abs(v-row.variance)<1e-12
    for row in pd.read_csv('upgrade/power.csv').itertuples():
        q=np.load('upgrade/rate/'+row.key+'.npz')
        for name in ('st','ridge','h'):
            err=q[name]-(q['h'] if name!='h' else 0)
            f=rfftfreq(len(err),float(q['dt']))
            e=np.sum(abs(rfft(err,axis=0))**2,axis=1)*2/len(err)**2
            e[0]/=2
            if len(err)%2==0:e[-1]/=2
            if name=='h':
                assert abs(e[f<=4].sum()/e.sum()-row.low_fraction)<1e-12
            else:
                for band,idx in [('slow',f<.1),('mid',(f>=.1)&(f<=4)),('high',f>4)]:
                    assert abs(np.sqrt(e[idx].sum())-getattr(row,name+'_'+band))<1e-12
    print('22 clock checks, 36 noise budgets and six one-sided rate spectral checks verified')

def check_paper():
    assert render()==Path('paper/sources.bib').read_text()
    bib=json.load(open('upgrade/doi.json'))
    keys=set(k for v in re.findall(r'\\cite\{([^}]+)\}',Path('paper/article.tex').read_text()) for k in v.split(','))
    assert set(bib)==keys and 25<=len(keys)<=35
    print(len(keys),'DOI records with citation coverage')

if __name__=='__main__':
    check_trials()
    check_mimu()
    check_spectra()
    check_paper()
