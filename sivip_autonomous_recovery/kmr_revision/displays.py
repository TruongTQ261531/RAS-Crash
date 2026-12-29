from pathlib import Path
import os
os.environ['SOURCE_DATE_EPOCH']='1770000000'
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd,numpy as np
from kmr_select import P,geometry
from summarize import cohort
mpl.rcParams.update({'font.size':8.6,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'path.simplify':False})
navy,red,teal='#1B4965','#AD3927','#007568'
out=Path('paper')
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
    groups=['Dev','First','Repeat','MC1','Car C1','Robot C1*','MIMU']
    d=pd.read_csv('decisions.csv')
    d['cohort']=d.key.map(cohort)
    f=pd.read_csv('full.csv')
    m=pd.read_csv('metrics.csv')
    stats=pd.read_csv('monte_summary.csv')
    table('monte',[(r.method,r.n,r.accept,r.wrong,pct(r.top1),pct(r.coverage),f'{r.far*100:.4f}',f'{r.risk*100:.4f}') for r in stats.itertuples() if r.method!='M1-base'])
    b=d[d.key=='CB0'].set_index('method')
    table('challenge',[(k,int(b.loc[k,'label']),f"{b.loc[k,'ratio']:.4f}") for k in ['B1','B2','B3','M1']])
    table('labels',[(k,len(d[(d.cohort==k)&(d.method=='M1')]),*[('/'.join(str((q.label==i).sum()) for i in [0,17,1,-1]) if len(q) else '--') for name in ['B1','B2','B3','M1'] for q in [d[(d.cohort==k)&(d.method==name)]]]) for k in groups])
    table('benefits',[(r.cohort,r.source,r.available,r.accepted,r.both,f'{r.upper:.4f}',f'{r.drawing:.4f}',f'{r.selected:.4f}',pct(r.gain),pct(r.inter_gain),pct(r.positive_D),pct(r.positive_R)) for r in m[m.method=='M1'].itertuples()])
    s=pd.read_csv('stress_summary.csv')
    table('injections',[(source,group,*[f'{a.correct.iloc[0]}/{a.n.iloc[0]}' if len(a) else '--' for k in ['B1','B2','B3','M1'] for a in [q[q.method==k]]]) for (source,group),q in s.groupby(['source','group'])])
    table('negative',[(c,*[f'{(a.label==0).sum()}/{(a.label>0).sum()}/{(a.label<0).sum()}' for name in ['upper_B3','upper_M1_base0','upper_M1_base17'] for a in [d[(d.cohort==c)&(d.method==name)]]]) for c in groups[:-1]])
    table('snr',[(r.method,r.bin,r.n,r.accept,r.wrong,pct(r.top1),pct(r.coverage),f'{r.far*100:.4f}') for r in v.itertuples() if r.method!='M1-base'])
    B=geometry(1)[:4,:2]
    B=np.sign(B).astype(int)
    rows=[]
    for j,p in enumerate(P):
        a,b,c,e=(B[p].T@B//4).ravel()
        family='identity' if j==0 else 'half' if j==7 else 'quarter' if j in [17,22] else 'reflection' if abs(a*e-b*c)==1 else 'non-dihedral'
        rows.append((j,''.join(map(str,p)),family,a,b,c,e,f'{(a+e)/2:g}',b,-c,b,c))
    table('duality',rows)
    alias=dict(zip(['C0','R0','C1','R1'],['D1','D2','D3','D4']))
    pd.DataFrame(alias.items(), columns=['source_key','paper_id']).to_csv('development_ids.csv',index=False)
    def detailed():
        for k in pd.read_csv('support.csv').key:
            choices=d[d.key==k].set_index('method')
            a=f[(f.key==k)&(f.method=='M1')].set_index('source')
            def metric(t,col):
                return pct(a.loc[t,col]) if t in a.index else '--'
            yield (alias.get(k,k),*[int(choices.loc[j,'label']) if choices.loc[j,'label']>=0 else 'A' for j in ['B1','B2','B3','M1']],
                   f"{choices.loc['B3','ratio']:.2f}",f"{choices.loc['M1','ratio']:.2f}",metric('external','gain'),metric('upper','gain'),metric('upper','inter_gain'))
    table('byrecord',detailed())
    num={}
    for k in ['MC1','First','Repeat','Car C1','Robot C1*']:
        a=m[(m.cohort==k)&(m.method=='M1')&(m.source=='external')].iloc[0]
        if k=='MC1':
            num.update(ExtGain=pct(a.gain),ExtAgree=pct(a.inter_gain),Before=pct(a.positive_D),After=pct(a.positive_R),SyncN=int(a.available))
    q=stats.set_index('method').loc['M1']
    num.update(Cover=pct(q.coverage),Wrong=int(q.wrong),Trials=int(q.n),Risk=f'{100*q.risk:.4f}',Rate=f'{100*q.far:.4f}')
    for k,label in [('CB0','Car'),('TT0','Table')]:
        r=f.query("key==@k and method=='M1' and source=='external'").iloc[0]
        num[label+'Positive']=pct(r.positive_R)
        num[label+'Sec']=f'{r.seconds:.1f}'
    (out/'numbers.tex').write_text(''.join(r'\newcommand{\val'+k+'}{'+str(v)+'}\n' for k,v in num.items()))
if __name__=='__main__':render()
