from pathlib import Path
import pandas as pd,numpy as np
from src.selectors import METHODS,UNG
def label(m):return {'B3_g':'B3-g','M1_aniso':'M1-A','Dual_P2':'Dual-P2'}.get(m,m.replace('_ung','-U'))
def pval(x):return f'{x:.3g}' if x<.001 else f'{x:.4f}'
def table(name,caption,header,rows):
    def line(v):return ' & '.join(map(str,v))+r' \\'
    assert all(len(row)==len(header) for row in rows)
    pad={'fair':9,'strata':7,'rates':6,'pitch':6,'overall':6,'flow':6,'margins':6}.get(name,4)
    headers=[line(header)]
    if name=='rates':
        headers=[r' & & \multicolumn{2}{c}{Vector RMSE ($\mathrm{rad\,s^{-1}}$)} & \multicolumn{2}{c}{Vertical cosine} & \\',
                 r'\cmidrule(lr){3-4}\cmidrule(lr){5-6}',
                 line(['ID','Samples','$+$','$-$','$+$','$-$','Choice'])]
    return '\n'.join([r'\begin{table}[htbp]',r'\caption{'+caption+r'}\label{tab:'+name+'}',
         r'\centering\small\setlength{\tabcolsep}{'+str(pad)+r'pt}\renewcommand{\arraystretch}{1.09}',
         r'\begin{tabular}{@{}l'+'r'*(len(header)-1)+r'@{}}\toprule',*headers,r'\midrule',*map(line,rows),
         r'\bottomrule\end{tabular}',r'\end{table}',''])
def read(k):return pd.read_csv('results/'+k+'.csv')
def generate():
    s=read('sim_summary').set_index(['grid','group','method'])
    r=read('real_summary').set_index(['search','stratum','method'])
    def sim(grid,m,group='all'):
        a=s.loc[grid,group,m]
        return f'{int(a.correct)}/{int(a.wrong)}'
    def count(source,m,search='lower',ci=False):
        a=r.loc[search,source,m]
        return f'{int(a.k)}/{int(a.n)}'+(rf'\enspace [{100*a.lo:.2f}, {100*a.hi:.2f}]' if ci else '')
    out={}
    def put(name,*args,supp=False):
        out[Path('supplement' if supp else 'manuscript',name+'.tex')]=table(name,*args)
    put('fair',r'Correct/wrong releases. Other trials abstain. Outside denotes the tilt subset above $2^\circ$. Fisher compares false releases with M1 on the standard grid. U omits decision gates.',
        ['Rule','Standard','Joint','Tilt','Outside',r'$p$'],
        [[label(m),sim('standard',m),sim('joint',m),sim('tilt',m),sim('tilt',m,'outside'),pval(s.loc['standard','all',m].fisher_M1_wrong) if m in METHODS else '--'] for m in METHODS+UNG])
    rows=[]
    for deg in [1.,2.,2.5,3.,4.,5.]:
        group='cont_pitch_'+str(deg)
        rows.append([f'{deg:g}',*[sim('tilt',m,group) for m in METHODS[4:]],pval(s.loc['tilt',group,'Dual'].fisher_Dual_P2_wrong)])
    put('pitch',r'Continuous pitch, 480 attempts per angle. Correct/wrong releases and two-sided Fisher comparison of Dual and Dual-P2 errors.',
        ['Degrees','M1','M1-A','Dual','Dual-P2',r'$p$'],rows)
    c=read('consort')
    rows=[]
    for (p,k),g in c.groupby(['platform','config']):
        rows.append([p,k,len(g),sum(g.reason=='missing DOT 12'),sum(g.reason.str.startswith('no common')),sum(g.reason=='included')])
    put('flow','Recording flow by platform. Missing refers to DOT 12. Rest requires shared clock coverage.',
        ['Source','Setup','Listed','Missing','Rest failed','Used'],rows)
    put('overall','Complete recording matches. L requires all 24 lower challenges, J all four joint rotations. Raw correspondence has the same counts as L.',
        ['Rule','Ground L','Ground J','Table L','Table J','PCB L','PCB J'],
        [[label(m)]+[count(src,m,search) for src in ('ground','Turntable','PCB') for search in ('lower','joint')] for m in METHODS])
    h=read('historical')
    assert len(h)==432 and not h.duplicated(['key','truth']).any() and h.key.nunique()==18
    assert all(set(g.truth)==set(range(24)) for _,g in h.groupby('key'))
    assert (h.label==h.truth).sum()==360 and h[h.label==-1].key.value_counts().to_dict()==dict(CB1=24,RH4=24,RB1=24)
    rows=[[f'Prior B3 ({len(h)} trials)',f'{sum(h.label==h.truth)}/{len(h)}','--']]
    for src in ['historical','prior','additional','Car','Robot','C1','C2','C3','ground','Turntable','PCB']:
        rows.append(['Robot (C2--C3, 0/27 C1)' if src=='Robot' else src]+[count(src,'Dual_P2',search,True) for search in ['lower','joint']])
    put('strata',r'Historical trial check followed by Dual-P2 recording matches and exact 95\% intervals (percent). The first three recording strata overlap the subsequent breakdowns.',
        ['Stratum',r'Lower [95\% CI]',r'Joint [95\% CI]'],rows)
    rows=[]
    for src in ['ground','Turntable','PCB']:
        rows.append([src]+[f'{r.loc[search,src,m].median_ratio:.3f}' for search in ['lower','joint'] for m in ['M1','M1_aniso']])
    put('margins','Median second-to-first cost ratios, including abstentions.',
        ['Source','M1 L','M1-A L','M1 J','M1-A J'],rows)
    d=read('rates')
    rows=[]
    for k,g in d[d.layout==17].groupby('key'):
        p=g[g.init==1].iloc[0];n=g[g.init==-1].iloc[0]
        rows.append([k,p.n,f'{p.vector:.4f}',f'{n.vector:.4f}',f'{p.cosine:.3f}',f'{n.cosine:.3f}','+' if p.selected else '$-$'])
    put('rates',r'Registered branch replay. Signs indicate the initialization used for each fit. Choice identifies the selected initialization.',
        ['ID','Samples','$+$','$-$','$+$','$-$','Choice'],rows)
    rows=[]
    for a in read('gaps').itertuples():
        rows.append([a.design,*['--' if pd.isna(x) else f'{x:.8f}' for x in [a.e0,a.e1,a.e2]],a.zeros,f'{a.gap:.2f}',f'{a.cond:.2f}'])
    put('spectra',r'Positive design eigenvalues ($\mathrm{m^2}$), nullity, relative gap in percent and support condition. The square is a single four-point board face.',
        ['Design',r'$l_1$',r'$l_2$',r'$l_3$','Zeros','Gap','Cond.'],rows,supp=True)
    methods=['GLocLS','GSpec','M1','M1_aniso','Dual','Dual_P2']
    rows=[[mode,str(i)]+[sim('jitter',m,key+'_'+str(float(i))) for m in methods] for mode,key in [('Level','level_trans'),('Turn','car_turn')] for i in [0,2,5,10]]
    put('ble','Delay spread in milliseconds. Correct/wrong releases per 600 attempts.',['Motion','ms']+list(map(label,methods)),rows,supp=True)
    rows=[[grid,f'{x:.2f}']+[sim(grid,m,'weak_turn_'+str(float(x))) for m in methods] for grid,levels in [('independent',[0,.08,.18]),('coherent',[0,.05,.10,.15,.20])] for x in levels]
    put('flex',r'Top-plate forcing. Correct/wrong releases per 1,200 attempts. Amplitude in $\mathrm{m\,s^{-2}}$.',['Mode','RMS']+list(map(label,methods)),rows,supp=True)
    rows=[]
    for amp in [0,.003,.04,.2,.8]:
        rows.append([str(amp)]+[sim('standard',m,'multi_'+str(float(amp))) for m in METHODS])
    put('amplitude',r'Nominal rate scale ($\mathrm{rad\,s^{-1}}$) and correct/wrong releases per 3,240 attempts. A denotes M1-A and P2 denotes Dual-P2.',
        ['Scale','GB2','Loc','Spec','B3-g','M1','A','Dual','P2'],rows,supp=True)
    return out
if __name__=='__main__':
    for p,t in generate().items():p.write_text(t)
