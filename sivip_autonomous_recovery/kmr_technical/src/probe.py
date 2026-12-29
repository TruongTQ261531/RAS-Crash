from pathlib import Path
import numpy as np
from kmr_select import P, geometry
from spatial import fields
from temporal import rts
from scipy.ndimage import gaussian_filter1d
ROOT=Path(__file__).resolve().parents[1]
CACHE=Path('/workspace/scratch/kmr/signal')
DT=.008333
def prepare(key,j):
    with np.load(CACHE/(key+'.npz')) as a:t,x=a['t'],a['x']
    m=(t>=2)&(t<10)
    r=geometry(1)
    r[:4]=r[P[j]]
    y,R,_=fields(x-x[m].mean(0),r,m,True)
    f,w=rts(y,R,DT)
    return t,y,R,f,w
if __name__=="__main__":
    t,y,R,f,w=prepare('TT1',17)
    z=np.sqrt(np.maximum(0,-gaussian_filter1d(y[:,3:5].mean(1),40)))
    for i in range(0,len(t)-360,360):
        m=slice(i,i+360)
        print(*(round(float(a),3) for a in [t[i],y[m,2].sum()*DT,z[m].mean(),f[m,2].mean(),w[m,2].mean()]))
