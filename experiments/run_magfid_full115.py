"""Input to evaluate is a mapping from DOT number to local CSV path."""
import resource,time
import pandas as pd,numpy as np
from scipy.interpolate import interp1d
from src.geometry import layout
from experiments.record import replay
from experiments.lock import check
DOT=[9,10,11,15,5,7,8,12]
def prepare(files):
    arrays=[]
    for i in DOT:
        if i not in files:raise ValueError('missing DOT '+str(i))
        v=pd.read_csv(files[i],usecols=[1,2,3,4]).to_numpy(float)
        if len(v)<3 or not np.isfinite(v).all():raise ValueError('invalid samples '+str(i))
        if i==9:anchor=v[0,0]
        v[:,0]=anchor+(v[:,0]-anchor+2**31)%2**32-2**31
        if np.min(np.diff(v[:,0]))<=0:raise ValueError('nonmonotone DOT '+str(i))
        if np.max(np.diff(v[:,0]))>250000:raise ValueError('timestamp gap >250ms DOT '+str(i))
        arrays.append(v)
    grid=np.arange(max(a[1,0] for a in arrays),min(a[-1,0] for a in arrays)+.1,8333)
    t=(grid-arrays[1][0,0])/1e6
    if not len(t) or t[0]>2:raise ValueError('no common 2-10s rest window')
    if t[-1]<24:raise ValueError('common coverage ends before 24s')
    y=np.stack([interp1d(a[1:,0],a[1:,1:],axis=0,bounds_error=True)(grid) for a in arrays],1)
    return t,y
def evaluate(files,config):
    check()
    begin=time.process_time()
    t,y=prepare(files)
    rest=y[(t>=2)&(t<10)]
    rows=list(replay(rest,y,1/.008333,np.searchsorted(t,10),layout(config),17))
    stats=dict(ms=1000*(time.process_time()-begin),rss_kib=resource.getrusage(0).ru_maxrss,n=len(t))
    return rows,stats
if __name__=='__main__':
    from experiments.inventory import run
    run()
