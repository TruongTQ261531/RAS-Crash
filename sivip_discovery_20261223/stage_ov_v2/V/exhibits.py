"""Recreate all quantitative manuscript exhibits from labelled data."""
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd,numpy as np
from pathlib import Path
mpl.rcParams.update({'font.size':8,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'axes.labelcolor':'#273c50','text.color':'#182f46','axes.titleweight':'bold','axes.titlesize':8.5,'axes.linewidth':.55,'lines.linewidth':1.25})
navy='#12476e';rust='#bd4914';teal='#028575'
def save(fig,key):
 fig.savefig('V/'+key+'.pdf',metadata={'CreationDate':None,'ModDate':None},bbox_inches='tight',pad_inches=.03)
 plt.close(fig)
def table(name,rows):
 Path('V/'+name+'.tex').write_text(''.join(' & '.join(row)+r' \\'+'\n' for row in rows))
def make():
 z=pd.read_csv('T/primary.csv').set_index(['record','axis','method'])
 groups=[('Regional','wz'),('Skyway','wz'),('Regional','ay'),('Skyway','ay')]
 methods='B0 B2 B4 B5 B6 MMCC AB GCL RCL B7 Change Markov TB2 TB6 Rule Risk Selective'.split()
 for metric in ['fault','rmse','outside']:
  table(metric,[[key]+[format(z.loc[r,a,key][metric],'.5f' if a=='wz' else '.4f') for r,a in groups] for key in methods])
 d=pd.read_csv('T/detection.csv').set_index(['record','axis'])
 table('attribution',[[r[0]+' '+a]+[format(d.loc[r,a][k],'.3f') for k in ('precision','recall','F1','attribution','conditional')] for r,a in groups])
 gates=pd.read_csv('T/gates.csv')
 table('checks',[[label,str(int(n.PASS)),str(int(n.FAIL))] for label,n in zip(['Attribution','Selection','Preservation','Deferral','Transfer','Increment'],gates.itertuples())])
 ph=pd.read_csv('P/IDENTIFIABILITY_PHASE_DIAGRAMS/map.csv')
 fig,axes=plt.subplots(2,3,figsize=(6.9,3.15),sharex=True,sharey=True,layout='constrained')
 for j,(key,label) in enumerate(zip('correct wrong ambiguous restored harm prudent'.split(),['Correct attribution','Wrong attribution','Unassigned','Within two scales','Harmful change','Prudent retention'])):
  ax=axes.flat[j];m=ph.pivot_table(index='duration',columns='size',values=key)
  im=ax.imshow(m,origin='lower',cmap='cividis',vmin=0,vmax=1,aspect='auto')
  ax.set_xticks(range(len(m.columns)),m.columns);ax.set_yticks(range(len(m.index)),(1000*m.index).astype(int));ax.set_title(label)
  if j%3==0:ax.set_ylabel('Length (ms)')
 fig.supxlabel('Step amplitude / primary noise scale',fontsize=8)
 fig.colorbar(im,ax=axes.ravel().tolist(),label='Mean fraction')
 save(fig,'phase')
 t=pd.read_csv('U/trace_points.csv')
 fig,axes=plt.subplots(2,2,figsize=(6.9,3.05),sharex=True,gridspec_kw={'height_ratios':[3,1]})
 for j,(k,data) in enumerate(t.groupby('group')):
  x=data.g;ax=axes[0,j]
  ax.set_title(['Skyway','Regional'][j]+' • first yaw step')
  ax.fill_between(x,0,1,where=data.sus,transform=ax.get_xaxis_transform(),color='#e2ebf0')
  for name,lab,col,style in [('p','Primary',rust,'-'),('q','Secondary','#888888',':'),('ref','Target','black','-'),('B2','B2',teal,'--'),('Selective','Selective',navy,'-.')]:
   ax.plot(x,data[name],style,color=col,label=lab,lw=1.05 if name!='Selective' else 1.6)
  b=axes[1,j];b.plot(x,data.confidence,color=navy);b.fill_between(x,0,1,where=data.accept,color=teal,alpha=.28)
  b.axhline(.35,color='k',lw=.6,ls='--');b.set_ylim(-.04,1.04);b.set_xlabel('Time (s)')
  if j==0:ax.set_ylabel('Yaw (rad/s)');b.set_ylabel('Score')
 fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',frameon=False,ncol=5)
 fig.subplots_adjust(top=.78,wspace=.27,hspace=.15)
 save(fig,'waveforms')
 cur=pd.read_csv('T/risk_curve.csv')
 fig,axs=plt.subplots(1,2,figsize=(3.48,1.95),layout='constrained')
 for ax,a,unit in zip(axs,['wz','ay'],['rad/s','m/s²']):
  for name,col,m in [('Regional',navy,'o'),('Skyway',rust,'s')]:
   h=cur[(cur.axis==a)&(cur.record==name)]
   ax.plot(h.coverage*100,h.selective,marker=m,color=col,ms=3,label=name)
   p=h[h.cut==.35];ax.scatter(p.coverage*100,p.selective,s=40,facecolors='none',edgecolors='black',zorder=5)
  ax.set_title('RMSE ('+unit+')');ax.set_xlabel('Offered (%)');ax.grid(alpha=.15)
 axs[1].legend(fontsize=6,frameon=False,loc='best')
 save(fig,'coverage')
 fig,ax=plt.subplots(figsize=(3.4,1.65),layout='constrained')
 r=pd.read_csv('U/conditional.csv').groupby('axis')[['intervals','miss','harm']].sum()
 for j,k in enumerate(r.columns):
  v=r[k].to_numpy();ax.barh(np.arange(2)+.23*(1-j),v,height=.2,color=[navy,teal,rust][j],label=['Guard','Outside','Harm'][j])
  for i,n in enumerate(v):ax.text(n+20,i+.23*(1-j),str(n),va='center',fontsize=7)
 ax.set_yticks([0,1],['Lateral','Yaw']);ax.set_xlim(0,1650);ax.set_xlabel('Grid samples across all cases');ax.legend(ncol=3,frameon=False,fontsize=7,loc='lower center',bbox_to_anchor=(.45,1))
 save(fig,'failure')
if __name__=='__main__':make()
