from io_mag import *
from solver import *
from spatial import fields
import time
def run(key):
    t,x,r,s=inputs(key)
    old=np.load('../sivip_stckms_recovery/results/pred%d.npz'%meta[key]['conf'])
    y,R,_=fields(x,r,s,True)
    y=y[t>=24]
    w=old['ST-NoEnd']
    dt=np.median(np.diff(t))
    start=time.perf_counter()
    fit,ok,h=solve(y,R,dt,w,limit=160)
    pd.DataFrame(h).to_csv('logs/newton'+key+'.csv',index=False)
    np.save(private/('newton'+key+'.npy'),fit)
    print(key,ok,h[0],h[-1],time.perf_counter()-start,flush=True)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,['C0','R0']))
