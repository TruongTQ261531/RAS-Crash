from probe import *
from solver import solve
from temporal import blocks
import json,pandas as pd,hashlib
from concurrent.futures import ProcessPoolExecutor
out=ROOT/'results'
def mismatch(w,y):
    integral=np.vstack([np.zeros(3),np.cumsum(y[:-1,:3]*DT,axis=0)])
    d=w-integral
    return np.mean([np.mean(np.sum((d[h:]-d[:-h])**2,axis=1)) for h in [60,240,960]])
def choose(loss,ok):
    if not any(ok):raise ArithmeticError('no converged branch')
    return int(not ok[0] or (ok[1] and loss[1]+1e-12<loss[0]))
def run(task):
    k,j=task
    np.random.seed(47+int(k[2:]))
    t,y,R,f,w=prepare(k,j)
    rows=[]
    arrays={'t':t,'rts':w,'forward':f,'skew':y[:,:3]}
    for a,sign in enumerate((1,-1)):
        u,ok,h=solve(y,R,DT,sign*w,limit=240)
        arrays[str(a)]=u
        rows.append(dict(key=k,layout=j,init=sign,converged=bool(ok),steps=h[-1]['i'],scaled=h[-1]['scaled'],
            f0=h[0]['f'],objective=h[-1]['f'],score=mismatch(u,y),initial_score=mismatch(sign*w,y),
            mirror_score=mismatch(-u,y),mirror_objective=blocks(y,R,DT,-u,False,False)))
    win=choose([r['score'] for r in rows],[r['converged'] for r in rows])
    for a,row in enumerate(rows):row['selected']=a==win
    fn=out/f'{k}_{j}.npz'
    np.savez_compressed(fn,**arrays)
    print(k,j,win,[(r['converged'],round(r['score'],6)) for r in rows],flush=True)
    return rows,fn.name,hashlib.sha256(fn.read_bytes()).hexdigest()
if __name__=='__main__':
    sync=pd.read_csv(ROOT/'records/sync.csv').query("configuration=='MC1' and synced")
    assert len(sync)==6
    with ProcessPoolExecutor(3) as pool:
        jobs=list(pool.map(run,[(k,j) for k in sync.key for j in (0,17)]))
    p=out/'branches.csv'
    pd.DataFrame([r for rows,_,_ in jobs for r in rows]).to_csv(p,index=False)
    (out/'branch_lock.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest(),**{n:h for _,n,h in jobs}},indent=2))
