from pathlib import Path
import numpy as np, pandas as pd,json
from scipy.spatial.transform import Rotation
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
A=Path(__file__).resolve().parent
params=json.loads((A/'LOCK.json').read_text())
def contrast(x):
    mean=x.mean(1)
    return np.linalg.norm(x-mean[:,None,:],axis=(1,2)),np.linalg.norm(mean,axis=1)
def sweep():
    rng=np.random.default_rng(params['sweep_seed'])
    N=params['trials_per_cell']
    sigma=params['sigma']
    tau=float(np.quantile(contrast(rng.normal(scale=sigma,size=(100000,8,3)))[0],.999))
    rows=[]
    for f in params['norm']:
        for deg in params['truth_deg']:
            for mode in ('isotropic','bimodal'):
                if mode=='isotropic':
                    a=rng.standard_normal((N,8,3))
                else:
                    a=rng.standard_normal((N,1,3))
                    a[:,:,0]=0
                    a=a*np.array([1,-1]*4)[None,:,None]
                axes=a/np.linalg.norm(a,axis=2,keepdims=True)
                y=Rotation.from_rotvec(axes.reshape(-1,3)*np.deg2rad(deg)).apply([f,0.,0.]).reshape(N,8,3)
                r,m=contrast(y)
                q,p=contrast(y+rng.normal(scale=sigma,size=y.shape))
                for cap in params['caps_deg']:
                    k=np.sqrt(8)*np.tan(np.deg2rad(cap))
                    noiseless=int(np.sum(r-k*m>1e-12))
                    if deg<=cap:assert not noiseless
                    if mode=='bimodal':
                        np.testing.assert_allclose(r,np.sqrt(8)*np.sin(np.deg2rad(deg))*f,atol=1e-14,rtol=0)
                        assert noiseless==N*(deg>cap)
                    rows.append(dict(mode=mode,force=f,deg=deg,cap=cap,trials=N,sigma=sigma,tau=tau,
                                     noiseless=noiseless,noisy_slope=int(sum(q>k*p)),noisy_with_tau=int(sum(q>tau+k*p))))
    return pd.DataFrame(rows)
def thresholds():
    r=np.deg2rad(2)
    chord=2*np.sin(r/2)
    k=np.sqrt(8)*np.tan(r)
    gravity=9.80665
    examples=dict(chord=chord,chord8=np.sqrt(8)*chord,sine=np.sin(r),kappa=k,
                  gravity_per_sensor=gravity*chord,gravity_frobenius=np.sqrt(8)*chord*gravity)
    for h,f in [('raw_orthogonal',np.hypot(gravity,1.5)),('centered',1.5)]:
        examples[h]=dict(chord_times_norm=chord*f,margin=.1501/(chord*f),veto_without_tau=k*f)
    a=[]
    for f in (1.5,3.,5.):
        for radius in (.184,np.hypot(.116,.166)):
            for cap in params['caps_deg']:
                threshold=f*np.tan(np.deg2rad(cap))/radius
                a.append(dict(dynamic_norm=f,radius=radius,cap_deg=cap,min_abs_alpha=threshold,min_abs_omega=np.sqrt(threshold)))
    return examples,pd.DataFrame(a)
def main():
    d=sweep()
    d.to_csv(A/'EQ3_SENSITIVITY_TABLE.csv',index=False)
    examples,t=thresholds()
    (A/'gravity.json').write_text(json.dumps(examples,indent=2))
    t.to_csv(A/'minimum_excitation.csv',index=False)
    mpl.rcParams.update({'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'font.size':9})
    fig,axes=plt.subplots(2,2,figsize=(7.1,5.0),sharex=True,sharey=True,layout='constrained')
    for ax,((mode,f),q) in zip(axes.flat,d.groupby(['mode','force'])):
        for (g,s),color,sty in zip(q.groupby('cap'),['#0072B2','#D55E00','#009E73'],['o-','s--','^:']):
            ax.plot(s.deg,100*s.noisy_with_tau/s.trials,sty,c=color,lw=1.4,ms=4,label=f'{g:g}° cap')
        ax.set_title(f'{mode.capitalize()}, {f:g} m/s²')
        ax.grid(alpha=.2)
    for ax in axes[:,0]:ax.set_ylabel('Exceedance (%)')
    for ax in axes[-1]:ax.set_xlabel('Mounting error (degrees)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=3,frameon=False)
    fig.savefig(A/'EQ3_SENSITIVITY.pdf',metadata={'CreationDate':None})
    plt.close(fig)
    print(d.query('mode=="bimodal" and cap==2 and deg>=2').to_string(index=False))
if __name__=='__main__': main()
