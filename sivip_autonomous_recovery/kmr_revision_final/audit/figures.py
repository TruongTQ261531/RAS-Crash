"""Rebuild the layout from the original drawing script and the two empirical figures from saved arrays."""
import os,sys
from pathlib import Path
os.environ["SOURCE_DATE_EPOCH"]="1770000000"
root=Path(__file__).resolve().parents[1]
os.chdir(root/"work")
sys.path.insert(0,str(root/"work"))
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,pandas as pd
from scipy.signal import butter,sosfiltfilt
mpl.rcParams.update({'font.size':9,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'axes.spines.left':False,'axes.edgecolor':'#9eabb1','axes.labelcolor':'#182d39','text.color':'#182d39','xtick.color':'#354854','ytick.color':'#354854'})
navy,red,teal,grey='#193e5d','#b13c22','#00796b','#e0e7ea'
p=root/'manuscript'
fig,axs=plt.subplots(1,3,figsize=(7.1,1.93),layout='constrained')
for ax,names,title,color in zip(axs,[[8,7,5,12],[9,11,15,10],[15,9,10,11]],['a   Upper, fixed','b   Lower, drawing','c   Lower, reassigned'],[navy,red,teal]):
 ax.set_title(title,loc='left',fontsize=10,color=color,weight='bold')
 ax.set(xlim=(-1.38,1.38),ylim=(-1.3,1.3))
 ax.axis('off')
 ax.plot([-1,1,1,-1,-1],[.86,.86,-.86,-.86,.86],lw=1.6,c=color)
 for x,y,k in zip([-1,1,-1,1],[.86,.86,-.86,-.86],names):
  ax.text(x,y,str(k),ha='center',va='center',color='white',fontsize=9,weight='bold',bbox=dict(boxstyle='circle,pad=.4',fc=color,ec='none'))
 for x,y,k in [(.52,0,'x'),(0,.52,'y')]:
  ax.annotate('',xy=(x,y),xytext=(0,0),arrowprops=dict(arrowstyle='->',lw=1,color=navy))
  ax.text(x*1.15,y*1.15,k,ha='center' if y else 'left',va='center',fontsize=8)
fig.savefig(p/'layouts.pdf');plt.close()
mpl.rcdefaults()
mpl.rcParams.update({'font.size':8.6,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'path.simplify':False})
navy,red,teal='#1B4965','#AD3927','#007568'
out=p
def save(fig,name):
    fig.savefig(out/(name+'.pdf'))
    plt.close(fig)
def table(name,rows):
    (out/(name+'.tex')).write_text(''.join(' & '.join(map(str,r))+r' \\'+'\n' for r in rows))
def pct(n):return f'{100*n:.2f}' if np.isfinite(n) else '--'
def render():
    fig,axes=plt.subplots(2,2,figsize=(7.35,4.25),layout='constrained',sharex='col')
    for j,(k,src) in enumerate([('CB0','Car  /  MRU-P'),('TT0','Turntable  /  MEMSense')]):
        q=np.load('trace_'+k+'_external.npz')
        t=q['t']
        for i,signals in enumerate([('D','dual'),('R','ideal')]):
            ax=axes[i,j]
            ax.axhline(0,color='#7f858b',lw=.55)
            a,b=signals
            # Draw every sample. Keep the full vector paths.
            ax.plot(t,q[a],color=red if i==0 else teal,lw=.65,label=['Drawing','Selected'][i])
            ax.plot(t,q[b],color=navy,lw=.95,ls='--',label=['Cycle prediction','Rate prediction'][i])
            ax.margins(x=.01,y=.30)
            ax.legend(frameon=False,loc='upper center',ncol=2,fontsize=7.4)
            if i==0:ax.set_title(k+'    '+src,weight='bold',color=navy)
            if not j:ax.set_ylabel('Horizontal trace (s⁻²)')
            if i:ax.set_xlabel('Time from DOT 10 start (s)')
    save(fig,'trace_duality')
    c=pd.read_csv('curve.csv')
    v=pd.read_csv('snr.csv')
    fig,axes=plt.subplots(1,3,figsize=(7.4,2.6),layout='constrained')
    for k,col,style in [('B2',red,'x:'),('B3',teal,'^--'),('M1',navy,'o-')]:
        a=c[c.method==k]
        b=v[v.method==k]
        for ax,x,y in zip(axes,[a.coverage*100,range(len(b)),range(len(b))],[a.risk*100,b.top1*100,b.far*100]):
            ax.plot(x,y,style,c=col,lw=1,ms=4,label=k)
        if k!='B2':
            row=a[a.threshold==1.5].iloc[0]
            axes[0].plot(row.coverage*100,row.risk*100,'s',mfc='none',mec='black',ms=7)
    axes[0].set(xlabel='Coverage (%)',ylabel='Conditional error (%)')
    axes[0].set_yscale('symlog',linthresh=.005)
    for ax,y in zip(axes[1:],['Top-1 correct (%)','Wrong per attempt (%)']):
        ax.set_xticks(range(len(b)),['0','≤0.1','≤1','≤10','≤100','>100'],rotation=48,ha='right',fontsize=7)
        ax.set(xlabel='Rotation SNR bin',ylabel=y)
    axes[2].set_yscale('symlog',linthresh=.02)
    for ax,lo in [(axes[0],.01),(axes[2],.1)]:
        ticks=([0,.01,.1,1,10,100] if lo==.01 else [0,.1,1,10,100])
        ax.set_yticks(ticks,[str(t) for t in ticks]);ax.set_ylim(-.09*lo,145)
    for ax in axes:ax.grid(axis='y',alpha=.25)
    fig.legend(*axes[0].get_legend_handles_labels(),loc='outside upper center',frameon=False,ncol=3)
    save(fig,'selective')
render()
