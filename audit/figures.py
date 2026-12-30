import numpy as np,pandas as pd,matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from audit.tables import label,read
mpl.rcParams.update({'font.size':9,'axes.spines.right':False,'axes.spines.top':False,'pdf.fonttype':42,'axes.titlelocation':'left','axes.titleweight':'bold'})
def save(fig,name):
    fig.savefig('manuscript/figures/'+name+'.pdf',metadata={'CreationDate':None,'ModDate':None})
    plt.close(fig)
def plot():
    s=read('sim_summary')
    fig,axs=plt.subplots(1,2,figsize=(6.3,2.65),layout='constrained')
    for k,c,mark,style in zip(['M1','Dual','Dual_P2'],['#466594','#9c320b','#00372e'],'os^',['--','-',':']):
        g=s[(s.method==k)&(s.group.str.startswith('cont_pitch_'))]
        x=g.group.str.split('_').str[-1].astype(float)
        for ax,col in zip(axs,['accepted','wrong']):
            ax.plot(x,g[col],color=c,marker=mark,label=label(k),ms=4.5,lw=1.6,ls=style)
            ax.set_xticks([1,2,3,4,5]);ax.set_ylim(-1,35)
    for ax,title in zip(axs,['a   Released','b   Wrong']):
        ax.set(title=title,xlabel='Mount error (degrees)',ylabel='Count per 480 trials')
        ax.grid(axis='y',alpha=.25)
    fig.legend(*axs[0].get_legend_handles_labels(),frameon=False,ncol=3,loc='outside lower center')
    save(fig,'pitch')
    d=read('board')
    fig,axs=plt.subplots(1,2,figsize=(6.3,2.35),layout='constrained')
    for ax,search,title in zip(axs,['lower','joint'],['a   Lower face','b   Joint rotations']):
        g=d[d.search==search].groupby('key').first()
        for i,row in g.iterrows():
            ax.plot([0,1],[row.M1_ratio,row.M1_aniso_ratio],color='#104e63',alpha=.75,marker='o',ms=3,lw=1)
        ax.set_xticks([0,1],['M1','M1-A']);ax.set_xlim(-.2,1.2)
        ax.axhline(1.5,ls='--',lw=1.25,color='#202020')
        ax.set(title=title,ylabel='Runner-up / best cost')
        ax.grid(axis='y',alpha=.25)
    save(fig,'board')
if __name__=='__main__':plot()
