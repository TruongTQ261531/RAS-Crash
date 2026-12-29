import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from report import R,M
from kmr_select import filt
from probe import DT
mpl.rcParams.update({'pdf.fonttype':42,'font.size':9,'axes.spines.top':False,'axes.spines.right':False})
blue,orange,green,gray='#176493','#bf4810','#087557','#515660'
def plot():
    s=pd.read_csv(R/'stress_slices.csv')
    fig,ax=plt.subplots(1,3,figsize=(7.25,2.45),layout='constrained')
    marks=['o-','s--','^:','D-.']
    for style,(mode,tilt),color in zip(marks,[('random','level'),('random','held'),('paired','level'),('paired','held')],[gray,green,blue,orange]):
        q=s[(s.method=='Dual')&(s['mode']==mode)&(s.tilt==tilt)]
        ax[0].plot(q.deg,100*q.passed_veto/q.n,style,c=color,ms=3,lw=1.3,label=mode+' '+tilt)
        ax[1].plot(q.deg,100*q.FAR,style,c=color,ms=3,lw=1.3)
    for i,lab in enumerate(['Veto support (%)','Dual false accepts (%)']):
        ax[i].set(xlabel='Mount error (degrees)',ylabel=lab,xticks=[1,2,3,4,5])
        ax[i].set_ylim(bottom=-.04*max(1,ax[i].get_ylim()[1]))
        ax[i].axvline(2,color='0.68',lw=.6)
    fig.legend(*ax[0].get_legend_handles_labels(),loc='outside upper center',frameon=False,ncol=4,fontsize=8)
    q=np.load(R/'TT1_17.npz')
    for key,color,label in [('0',orange,'RTS start'),('1',blue,'Opposite start')]:
        ax[2].plot(q['t'],filt(q[key],1/DT)[:,2],c=color,lw=1.15,label=label)
    pts=pd.read_csv(R/'TT1_mechanism.csv')
    ax[2].scatter(pts.stop,pts.reference_end,c='black',marker='x',s=16,label='Reference',zorder=4)
    ax[2].set(xlabel='TT1 time (s)',ylabel='Vertical rate (rad/s)',xlim=(45,162),ylim=(-1.22,2.40))
    ax[2].legend(loc='upper left',fontsize=7,frameon=False)
    for i in ax:i.grid(alpha=.17)
    fig.savefig(M/'stress_branch.pdf',metadata={'CreationDate':None})
    plt.close(fig)
    fig,ax=plt.subplots(2,3,figsize=(10,5.8),layout='constrained',sharex=True)
    for j,tilt in enumerate(['level','held','rolling']):
        for i,mode in enumerate(['random','paired']):
            u=s[(s['mode']==mode)&(s.tilt==tilt)]
            p=ax[i,j]
            for method,c,l in zip(['Gated_B2','M1','Dual'],[gray,orange,blue],marks):
                z=u[u.method==method]
                p.plot(z.deg,z.FAR*100,l,c=c,label=method.replace('_','-'),ms=4)
            p.set_title(mode.capitalize()+' / '+('continuous pitch' if tilt=='rolling' else tilt))
            p.axvline(2,c='0.6',lw=.8);p.grid(alpha=.18)
            if i:p.set_xlabel('Mount error (degrees)')
            if j==0:p.set_ylabel('Wrong per attempt (%)')
            if p.get_ylim()[1]<1:p.set_ylim(-.1,1)
    fig.legend(*ax[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=3,frameon=False)
    fig.savefig(R/'degradation.pdf',metadata={'CreationDate':None})
if __name__=='__main__':plot()
