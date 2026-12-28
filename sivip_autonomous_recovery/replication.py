"""Record-level analysis. No registration or prediction function takes the reference."""
from phase2_io import *
from spatial import fields,design,C
from pairing import match,perms
from diagnostic import low
from solver import solve
from temporal import integrate,rts
from ml import spatial_ml
import time
DT=.008333
P=17
NAMES=['figure','registered']
def rms(x):return float(np.mean(x*x)**.5)
def vector(x):return float(np.mean((x*x).sum(1))**.5)
def filt(x,f):
    return sosfiltfilt(butter(4,f,fs=1/DT,output='sos'),x,axis=0)
def registration(t,x,r):
    m=(t>=13)&(t<19)
    D,c,p=match(x[m],r,'lp')
    raw=match(x[m],r)[1]
    c0=match(x[(t>=2)&(t<10)],r,'lp')[1]
    j=int(c.argmin())
    info=dict(chosen=j,raw=int(raw.argmin()),pair=int(p.argmin()),static=int(c0.argmin()),
              margin=float(np.sort(c)[1]/c[j]),ratio=float(c[j]/c[0]))
    return D,info,dict(affine=c,pair=p,raw=raw,static=c0)

def velocity(t,x,s,r,runST=True):
    use=(t>=24)
    y,R,res=fields(x,r,s)
    sigma=np.std(res[s])*np.sqrt(2)
    y=y[use]
    z,S,_=fields(x,r,s,True)
    z=z[use]
    out={'Int':integrate(y,DT)}
    out['EKF'],out['RTS']=rts(y,R,DT)
    out['IRLS_RTS']=rts(z,S,DT)[1]
    audit={}
    if runST:
        out['ST'],ok,trace=solve(z,S,DT,out['IRLS_RTS'],120)
        audit.update(converged=ok,trace=trace)
    for name,pair in [('Skog',False),('SMIMU',True)]:
        out[name],audit[name]=spatial_ml(x[use],r,y,DT,sigma,pair)
    # Strong simple offline baseline, identical x, geometry and static centering.
    # Leaky integration as inverse derivative with ridge, mirrored boundary.
    from scipy.fft import rfft,irfft,rfftfreq
    q=np.r_[y[:,:3],-y[::-1,:3]]
    om=2*np.pi*rfftfreq(len(q),DT)
    out['ridge']=irfft(rfft(q,axis=0)*(-1j*om[:,None])/(om[:,None]**2+(2*np.pi*.05)**2),axis=0)[:len(y)]
    assert all(np.isfinite(v).all() for v in out.values())
    return out,audit

def signals(t,x,r,s):
    D,info,scores=registration(t,x,r)
    variants=[]
    for j in (0,P):
        R=D[j]
        y,_,e=fields(x,R,s)
        v,_,_=fields(x,R,s,True)
        # Horizontal tangential regression; appropriate for planar rotation
        tangent=(x[:,:,1]@R[:,0]-x[:,:,0]@R[:,1])/np.sum(R[:,:2]**2)
        variants.append(dict(alpha=y[:,:3],irls=v[:,2],planar=tangent,nonrigid=rms(filt(e,4)[t>=26])))
    return D,info,scores,variants

def compare(t,r,variants,u,g,hz,offset,case):
    ix=(t>=26)&(t<t[-1]-2)
    # Constant continuation used only outside reference support, beyond scored edges.
    w=np.stack([np.interp(t+offset,u,v) for v in g.T],1)
    a=np.gradient(filt(w,hz),DT,axis=0)[ix]
    h=a[:,2]
    b=filt(w*w,hz)[ix]
    X,Y=abs(r[0,:2])
    centr=.25*(Y/X*(b[:,0]+b[:,2])+X/Y*(b[:,1]+b[:,2]))
    obs=[filt(v['alpha'],hz)[ix] for v in variants]
    n,z=[v[:,2] for v in obs]
    diff=n-z
    pred=-.5*h+centr
    out=dict(case=case,hz=hz,n=ix.sum(),orig=rms(n-h),reg=rms(z-h),
             orig3=vector(obs[0]-a),reg3=vector(obs[1]-a),
             corr=np.corrcoef(diff,pred)[0,1],error=rms(diff-pred),null=rms(diff),
             half_only=rms(diff+.5*h),spin_rms=rms(centr),gain_model=1-rms(diff-pred)/rms(diff),
             gain_spin=1-rms(diff-pred)/rms(diff+.5*h),slope=h@n/(h@h),slope_reg=h@z/(h@h),
             mean_difference=diff.mean(),mean_pred=pred.mean(),norm_alpha=rms(h))
    for label in ['irls','planar']:
        for j,col in enumerate(['orig','reg']):
            out[label+'_'+col]=rms(filt(variants[j][label],hz)[ix]-h)
    out.update(gain=1-out['reg']/out['orig'],absolute=out['orig']-out['reg'])
    return out,dict(t=t[ix],mrualpha=h,figure=n,registered=z,predicted=pred,centr=centr)
def evaluate(key,phase):
    out=Path('results')/phase/key
    out.mkdir(parents=True,exist_ok=True)
    t,x,r,s=inputs(key)
    D,info,scores,variants=signals(t,x,r,s)
    u,g=score_data(key)
    meta0=json.load(open(f'logs/v2schema_{key}.json'))
    info.update(key=key,scenario=meta[key]['scenario'],conf=meta[key]['conf'],platform=key[0],
                sync=meta0['score'],lag=meta0['lag'],ambiguity_gap=meta0['gap'],
                figure_res=variants[0]['nonrigid'],registered_res=variants[1]['nonrigid'])
    pd.DataFrame(scores).to_csv(out/'assignments.csv',index_label='permutation')
    rows=[]
    for hz,d,case in [(4,0,'primary'),(2,0,'low'),(6,0,'high'),(4,-.005,'minus5ms'),(4,.005,'plus5ms'),(4,meta0['alternate'][0]-meta0['lag'],'alt')]:
        record,trace=compare(t,r,variants,u,g,hz,d,case)
        rows.append(dict(**info,**record))
        if case=='primary':np.savez_compressed(out/'wave.npz',**trace)
    pd.DataFrame(rows).to_csv(out/'mechanism.csv',index=False)
    # Repeat-rate experiments; primary mechanism does not depend on these solvers.
    rates=[]
    for name,j in zip(NAMES,[0,P]):
        start=time.process_time()
        estimates,audit=velocity(t,x,s,D[j])
        audit['cpu']=time.process_time()-start
        (out/(name+'.json')).write_text(json.dumps(audit,indent=1))
        grid=t[t>=24]
        mask=(u>=26)&(u<t[-1]-2)
        for label,v in estimates.items():
            est=interp1d(grid,v,axis=0)(u[mask])
            err=est-g[mask]
            rev=(abs(g[mask,2])>.2)
            rates.append(dict(key=key,layout=name,method=label,rmse=vector(err),
                       x=rms(err[:,0]),y=rms(err[:,1]),z=rms(err[:,2]),
                       sign_error=np.mean((est[rev,2]*g[mask,2][rev])<0) if rev.any() else None,
                       identifiable=rev.sum(),converged=audit['converged'] if label=='ST' else None))
    pd.DataFrame(rates).to_csv(out/'rates.csv',index=False)
    print('done',key,flush=True)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    phase=sys.argv[1]
    keys=[k for k,d in meta.items() if d['role']==phase or (phase=='dev' and d['role']=='legacy')]
    if phase!='dev':
        import subprocess
        subprocess.run(['sha256sum','--quiet','-c',phase+'.sha256'],check=True)
    with ProcessPoolExecutor(4) as pool:list(pool.map(evaluate,keys,[phase]*len(keys)))
