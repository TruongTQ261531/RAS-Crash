"""Post hoc cross-instrument triangulation on exposed recordings. No cutoff selection."""
from pathlib import Path
import sys, json, numpy as np, pandas as pd
from scipy.signal import butter, sosfiltfilt

def measure(k,m,root):
    f='dev' if m['role']=='legacy' else m['role']
    raw=np.load(root/('autocacheB' if f=='reserve' else 'autocache')/(k+'.npz'))
    t=raw['t']
    ix=(t>=26)&(t<t[-1]-2)
    x=raw['x']-raw['x'][(t>=2)&(t<10)].mean(0)
    x=sosfiltfilt(butter(4,4,fs=1/.008333,output='sos'),x,axis=0)[ix]
    a,b=(.232,.332) if m['conf']==2 else (.218,.314)
    def skew(seq):
        nw,ne,sw,se=x[:,seq].transpose(1,0,2)
        return ((ne+se-nw-sw)[:,1]/a-(nw+ne-sw-se)[:,0]/b)/4
    u,d,r=[skew(v) for v in ([6,5,4,7],[0,2,3,1],[3,0,1,2])]
    z=np.load(f'results/{f}/{k}/wave.npz')
    for j,v in [('figure',d),('registered',r)]:
        np.testing.assert_allclose((u+v)/2,z[j],rtol=0,atol=1e-10)
    h=z['mrualpha']
    q=z['centr']*2
    def rms(v):return np.mean(v*v)**.5
    def slope(v):return np.cov(v,h)[0,1]/np.var(h,ddof=1)
    return dict(key=k,phase=f,upper=slope(u),lower=slope(d),registered=slope(r),gain=1-rms(r-h)/rms(d-h),
                coherent=1-rms(u-r)/rms(u-d),quadratic=1-rms(d-q)/rms(d),corr_q=np.corrcoef(q,d)[0,1])
if __name__=='__main__':
    out=pd.DataFrame([measure(k,m,Path(sys.argv[1])) for k,m in json.load(open('inputs.json')).items()])
    if '--write' in sys.argv:
        out.to_csv('tables/cross_instrument.csv',index=False)
        with open('paper/crossref.tex','w') as f:
            for r in out[out.phase=='reserve'].sort_values('key').itertuples():
                f.write(f'{r.key} & {r.upper:.3f} & {r.lower:.3f} & {r.registered:.3f} & {r.gain:.3f} & {r.coherent:.3f} & {r.quadratic:.3f} & {r.corr_q:.3f} '+chr(92)*2+chr(10))
    pd.testing.assert_frame_equal(out,pd.read_csv('tables/cross_instrument.csv'),atol=1e-10,rtol=0)
    print(out.to_string(index=False))
    print(out.groupby('phase').median(numeric_only=True))
