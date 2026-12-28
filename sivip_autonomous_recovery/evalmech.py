from diagnostic import *
from pairing import match,perms
from temporal import integrate,rts
from solver import solve
import time
dt=.008333
def rm(a):return np.sqrt(np.mean(a*a))
def mechanism(key,fc=4):
    t,x,r,s=inputs(key)
    D,c,p=match(x[(t>=13)&(t<19)],r,'lp')
    j=c.argmin()
    registered=D[j]
    ys=[fields(x,rr,s)[0] for rr in [r,registered]]
    u,g=score_data(key)
    w=interp1d(u,g,axis=0,fill_value='extrapolate')(t)
    ix=(t>=26)&(t<t[-1]-2)
    a=np.gradient(low(w,fc),dt,axis=0)[ix]
    b=low(w*w,fc)[ix]
    X,Y=abs(r[0,:2])
    mix=.25*(Y/X*(b[:,0]+b[:,2])+X/Y*(b[:,1]+b[:,2]))
    obs=[low(y,fc)[ix,:3] for y in ys]
    nom,reg=[v[:,2] for v in obs]
    h=a[:,2]
    d=nom-reg
    pred=-.5*h+mix
    results=dict(key=key,j=j,jp=p.argmin(),margin=np.sort(c)[1]/c[j],coverage=c[j]/c[0],
            orig=rm(nom-h),reg=rm(reg-h),gain=1-rm(reg-h)/rm(nom-h),
            rms3_orig=rm(obs[0]-a)*np.sqrt(3),rms3_reg=rm(obs[1]-a)*np.sqrt(3),
            corr=np.corrcoef(d,pred)[0,1],rm_model=rm(d-pred),rm_null=rm(d),gain_model=1-rm(d-pred)/rm(d),
            gain_spin=1-rm(d-pred)/rm(d+.5*h),gain_nom=1-rm(nom-h-pred)/rm(nom-h),
            slope=(h@nom)/(h@h),slope_reg=(h@reg)/(h@h))
    return results

def checkrates(key):
    t,x,r,s=inputs(key)
    u,g=score_data(key)
    D,c,p=match(x[(t>=13)&(t<19)],r,'lp')
    rows=[]
    for tag,rr in [('doc',r),('match',D[c.argmin()])]:
        for robust in [False,True]:
            y,R,res=fields(x,rr,s,robust)
            y=y[t>=24]
            grid=t[t>=24]
            ix=(u>=26)&(u<t[-1]-2)
            def score(v):
                err=interp1d(grid,v,axis=0)(u[ix])-g[ix]
                return rm(err)*np.sqrt(3)
            init=rts(y,R,dt)[1]
            row=dict(key=key,tag=tag,robust=robust,integrate=score(integrate(y,dt)),RTS=score(init))
            if robust:
                o,ok,trace=solve(y,R,dt,init,120)
                row.update(solved=ok,n=len(trace),rate=score(o))
                pd.DataFrame(trace).to_csv(f'logs/dev_st_{key}_{tag}.csv',index=False)
            rows.append(row)
            print(row,flush=True)
    return rows
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    keys=['C0','C1','R0','R1']
    print(pd.DataFrame([mechanism(k) for k in keys]).T,flush=True)
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(checkrates,keys),[])
        pd.DataFrame(rows).to_csv('logs/dev_rates.csv',index=False)
