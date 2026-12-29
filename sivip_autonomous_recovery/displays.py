from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,pandas as pd
from scipy.signal import butter,sosfiltfilt
from faces import project
mpl.rcParams.update({'font.size':9,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'axes.spines.left':False,'axes.edgecolor':'#9eabb1','axes.labelcolor':'#182d39','text.color':'#182d39','xtick.color':'#354854','ytick.color':'#354854'})
navy,red,teal,grey='#193e5d','#b13c22','#00796b','#e0e7ea'
p=Path('paper')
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
f=pd.read_csv('faces/results.csv')
g=pd.read_csv('faces/secondary.csv')
a=pd.read_csv('replication_tables/primary.csv')
fig,axs=plt.subplots(1,2,figsize=(7.1,2.7),layout='constrained')
for ax in axs:ax.grid(axis='x',color=grey);ax.set_axisbelow(True);ax.set_yticks(range(6),f.key);ax.set_ylim(5.6,-1.38);ax.tick_params(axis='y',length=0)
for k,lab,dy,col,m in [('upper','Upper',-.2,navy,'o'),('lower','Drawing',0,red,'x'),('registered','Reassigned',.2,teal,'D')]:
 axs[0].scatter(f[k],np.arange(6)+dy,label=lab,c=col,marker=m,s=25)
axs[0].set(xlim=(-.16,1.41),xlabel='Signed slope relative to rate derivative')
axs[0].legend(loc='upper center',frameon=False,ncol=3,fontsize=7.6,handletextpad=.15,columnspacing=.85)
axs[0].set_title('a   Response by face',loc='left',weight='bold',fontsize=10)
ax=axs[1]
for y,u,v in zip(range(6),f.bottom_error,f.reg_error):
 ax.plot([u,v],[y,y],lw=1.8,c='#9aaebb')
ax.scatter(f.bottom_error,range(6),label='Drawing',c=red,marker='x')
ax.scatter(f.reg_error,range(6),label='Reassigned',c=teal,marker='D',s=21)
ax.set_xscale('log');ax.set(xlim=(.01,1),xlabel='Lower-face RMSE (rad/s², log scale)')
ax.legend(loc='upper center',frameon=False,ncol=2,fontsize=8)
ax.set_title('b   Acceleration error',loc='left',weight='bold',fontsize=10)
fig.savefig(p/'response.pdf');plt.close()
fig,axs=plt.subplots(3,2,figsize=(7.1,4.30),layout='constrained',sharex=True)
for ax,k in zip(axs.T.flat,f.key):
 d=np.load('faces/'+k+'.npz')
 w=np.deg2rad(np.median(d['gyro_z'],axis=1))
 h=np.gradient(sosfiltfilt(butter(4,4,fs=1/.008333,output='sos'),w),.008333)
 v=np.column_stack([h,project(d['acc'],f.set_index('key').loc[k,'c'])[:,1:]])[120:-120]
 v-=v.mean(0)
 ax.grid(axis='y',color=grey);ax.set_axisbelow(True)
 ax.set_title(k,loc='left',weight='bold',fontsize=8,pad=1)
 for z,col,label,lw,ls in zip(v.T,[navy,red,teal],['Rate derivative','Lower, drawing','Lower, reassigned'],[1.7,1.1,1],['-',':',(0,(3,1.5))]):
  ax.plot(np.arange(len(z))*.008333,z,lw=lw,color=col,label=label,ls=ls)
 ax.set_xlim(-.05,12.2)
fig.legend(*axs[0,0].get_legend_handles_labels(),ncol=3,loc='outside upper center',frameon=False)
fig.supxlabel('Time within scored window (s)',fontsize=9)
fig.supylabel('Centered angular acceleration (rad/s²)',fontsize=9)
fig.savefig(p/'traces.pdf');plt.close()
def rows(n,seq):
 (p/(n+'.tex')).write_text('\n'.join(' & '.join(str(s) for s in r)+r' \\' for r in seq)+'\n')
rows('real',[(r.key,r.scenario,f'{r.orig:.3f}',f'{r.reg:.3f}',f'{100*r.gain:.1f}',f'{r.gain_model*100:.1f}') for r in a.itertuples()])
rows('face',[(r.key,r.scenario,str(r.c),f'{r.upper:.3f}',f'{r.lower:.3f}',f'{r.registered:.3f}',f'{r.bottom_error:.3f}',f'{r.reg_error:.3f}',f'{100*r.agreement:.1f}') for r in f.itertuples()])
allrates=pd.concat([pd.read_csv(k).assign(phase=k.parts[1]) for k in sorted(Path('results').glob('*/*/rates.csv'))])
allrates.to_csv('tables/rates.csv',index=False)
z=allrates[allrates.phase=='reserve'].pivot_table(index='method',columns='layout',values='rmse',aggfunc='median')
rows('rate',[(k.replace('_','-'),f'{q.figure:.4f}',f'{q.registered:.4f}') for k,q in z.iterrows()])
for phase,path in [('confirm','tables'),('reserve','replication_tables')]:
 v=pd.read_csv(path+'/primary.csv')
 rows('all'+phase,[(r.key,'C'+str(r.conf),r.scenario,f'{r.lag:.3f}',r.chosen,f'{r.margin:.2f}',f'{r.orig:.3f}',f'{r.reg:.3f}',f'{r.corr:.3f}',f'{r.gain_model:.3f}',f'{r.gain_spin:.3f}') for r in v.itertuples()])
v=g.groupby(['hz','subset','shift'])[['gain','abs_gain','agreement','upper','lower','registered']].median()
rows('stress',[(k[0],k[1],k[2],*[f'{w:.3f}' for w in q]) for k,q in v.iterrows()])

from paper_metrics import generate
generate(rows,plt)
