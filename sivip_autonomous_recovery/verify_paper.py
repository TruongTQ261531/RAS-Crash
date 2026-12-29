"""Audit the printed cells and numerical macros without using either renderer."""
from pathlib import Path
import re, json
from statistics import median
import numpy as np
import pandas as pd

def read(path):
    return pd.read_csv(path if path.endswith('.gz') else path+'.csv', float_precision='round_trip')

def table(name):
    return [[v.strip() for v in line.rstrip('\\').split('&')] for line in Path('paper/'+name+'.tex').read_text().splitlines()]

def rounded(printed, raw):
    digits=len(printed.partition('.')[2])
    assert abs(float(printed)-raw)<=.5*10**(-digits)+1e-12,(printed,raw)

def validate():
    combined='\n'.join(Path('paper/'+k+'.tex').read_text() for k in ['article','supplement'])
    printed=dict(re.findall(r'\\newcommand\{\\val([a-zA-Z]+)\}\{([-.0-9]+)\}', Path('paper/numbers.tex').read_text()))
    used=set(re.findall(r'\\val([a-zA-Z]+)',combined))
    values={}
    checked=set()
    def cells(name,data):
        rows=table(name)
        for row,ref in zip(rows,data,strict=True):
            for txt,number in zip(row,ref,strict=True):
                if isinstance(number,str):
                    assert txt==number,(name,txt,number)
                else:
                    rounded(txt,number)
        checked.add(name)
    a=read('replication_tables/primary')
    h=read('tables/primary')
    for name,data in [('allconfirm',h),('allreserve',a)]:
        cells(name,[(r.key,'C'+str(r.conf),r.scenario,r.lag,r.chosen,r.margin,r.orig,r.reg,r.corr,r.gain_model,r.gain_spin) for r in data.itertuples()])
    cells('real',[(r.key,r.scenario,r.orig,r.reg,100*(1-r.reg/r.orig),100*r.gain_model) for r in a.itertuples()])
    f=read('faces/results')
    cells('face',[(r.key,r.scenario,r.c,r.upper,r.lower,r.registered,r.bottom_error,r.reg_error,100*r.agreement) for r in f.itertuples()])
    sec=read('faces/secondary')
    cells('stress',[[*key,*[median(group[c]) for c in ['gain','abs_gain','agreement','upper','lower','registered']]] for key,group in sec.groupby(['hz','subset','shift'])])
    ext=read('tables/cross_instrument').query("phase=='reserve'").sort_values('key')
    cells('crossref',[(r.key,r.upper,r.lower,r.registered,r.gain,r.coherent,r.quadratic,r.corr_q) for r in ext.itertuples()])
    rad=read('tables/measurement_checks').set_index('key')
    cells('radius',[(k,r.duration,r.rmse_D,r.rmse_R,r.signed_radius,100*r.ratio) for k,r in rad.loc[['CB0','CB1','CB2','RB0','RB1','RB2','F1','F2','F3','F4','F5','F6']].iterrows()])
    rates=read('tables/rates').query("phase=='reserve'")
    rates['norm']=np.sqrt(rates.x**2+rates.y**2+rates.z**2)
    methods=rates.pivot(index='key',columns=['method','layout'],values='norm')
    rm={j:median(methods[j]) for j in methods}
    names=sorted(set(rates.method))
    cells('rate',[(m.replace('_','-'),rm[m,'figure'],rm[m,'registered']) for m in names])
    from itertools import permutations
    B=np.array([[-1,1],[1,-1],[1,1],[-1,-1]])
    transfers=[]
    for i,order in enumerate(permutations(range(4))):
        a0,b,c,d=np.linalg.lstsq(B,B[list(order)],rcond=None)[0].T.round().ravel()
        design=np.vstack([B,B])
        error=np.vstack([B[list(order)],B])
        q=np.linalg.qr(design)[0]
        K=error.T@(np.eye(8)-q@q.T)@error
        transfers.append([i,''.join(map(str,order)),a0,b,c,d,(a0+d)/2,(a0-d)/2,-c/2,b/2,K[0,0],K[1,0],K[1,1],np.linalg.matrix_rank([[a0,b],[c,d]])])
    cells('permutations',transfers)
    for name,value in zip(['Plus','Minus','Null','Mixed'],[1,-1,0,.5]):
        values[name]=sum(t[6]==value or (value==.5 and t[6]==-.5) for t in transfers)
    d=read('upgrade/trials.csv.gz')
    z=read('upgrade/guard_trials.csv.gz')
    def counts(data,col='label'):
        acc=data[col].ge(0)
        wrong=acc & ((data[col]!=data.truth)|data.amp.eq(0))
        return int(acc.sum()),int(wrong.sum())
    sim=[]
    for amp,g in d.groupby('amp'):
        acc,err=counts(g)
        sim.append([amp,len(g),acc,err,100*acc/len(g),100*err/acc,100*err/len(g),*counts(z[z.amp==amp])])
    cells('amplitude',sim)
    for prefix,x,col in [('Sim',d,'label'),('Base',z,'original'),('Guard',z,'label')]:
        n=len(x)
        acc,err=counts(x,col)
        values.update({prefix+k:v for k,v in dict(N=n,Accepted=acc,Wrong=err,Acc=100*(acc-err)/acc,
                        Coverage=100*acc/n,Risk=100*err/acc,Far=100*err/n).items()})
    values.update(Translations=counts(d[d.amp==0])[0],NullTrials=len(d[d.amp==0]),
                  NullBase=counts(z[z.amp==0],'original')[0],NullGuard=counts(z[z.amp==0])[0])
    for row in read('upgrade/simulation').query("axis=='tau'").itertuples():
        acc=(d.windows>=2)&(d.margin>=row.value)&(d['corr']>=.8)&(d.agreement>=.2)
        mistakes=acc&((d.best!=d.truth)|(d.amp==0))
        np.testing.assert_allclose([acc.mean(),mistakes.sum()/acc.sum()],[row.coverage,row.risk],rtol=0,atol=1e-14)
    board=read('upgrade/mimu/scores')
    summary=[]
    for i,g in board.groupby('experiment'):
        valid=g.label.eq(g.truth)
        summary.append((i,g.windows.min(),max(.15,4*g.noise.iloc[0]),g.margin.min(),g['corr'].min(),g.agreement.min(),int(valid[g.truth==0].sum()),int(valid[g.truth!=0].sum())))
    cells('mimu',summary)
    for tag,g in [('Nominal',board[board.truth==0]),('Injected',board[board.truth>0])]:
        values[tag]=sum(g.label==g.truth)
        values[tag+'Total']=len(g)
        values[tag+'Abstain']=sum(g.label<0)
    power=read('upgrade/power')
    cells('power',[(r.key,100*r.low_fraction,r.tensor_ratio,r.condition*1e-6,r.st_slow,r.st_mid,r.st_high,r.ridge_slow,r.ridge_mid,r.ridge_high) for r in power.itertuples()])
    for r in power.itertuples():
        with np.load('upgrade/rate/'+r.key+'.npz') as data:
            ratio=np.sqrt(np.sum((data['observed']-data['tensor'])**2)/np.sum(data['tensor']**2))
            assert abs(ratio-r.tensor_ratio)<1e-12
        assert abs(r.condition-json.load(open('results/reserve/'+r.key+'/registered.json'))['trace'][0]['condition_GN_1'])<1e-7
    noise=read('upgrade/budget')
    budgets=[]
    for k,group in noise.groupby('key',sort=False):
        row=[k,rad.loc[k,'signed_radius']]
        for r in group.sort_values('hz').itertuples():
            lag=max(r.minus,r.plus)
            width=np.sqrt(r.variance)+lag
            row.extend([1e4*r.variance,lag,width])
            if r.hz==4:ratio=row[1]/width
        budgets.append(row+[ratio])
        if k in ('CB1','F2'):
            tag='Car' if k=='CB1' else 'Face'
            values[tag+'Factor']=ratio
            values[tag+'Radius']=row[1]
    cells('budget',budgets)
    sync=read('upgrade/sync').set_index('key')
    ci=read('replication_tables/intervals').set_index('metric').loc['gain']
    gains=1-a.reg/a.orig
    loo=[median(gains.drop(index=i)) for i in gains.index]
    values.update(Lag=sync.loc['RH4','lag'],Removed=rad.loc['CH5','uncovered'],Orig=100*rad.loc['CH5','gain'],
                  Inside=100*rad.loc['CH5','inside_gain'],Clocks=sync.passed.sum(),LooMin=100*min(loo),
                  LooMax=100*max(loo),BootMin=100*ci.lo,BootMax=100*ci.hi,ExternalGain=100*median(gains),
                  Absolute=median(a.orig-a.reg),Quadratic=100*median(1-a.error/a.half_only),
                  Robust=100*median(1-a.irls_reg/a.irls_orig),Planar=100*median(1-a.planar_reg/a.planar_orig),
                  FirstHits=h.B2.sum(),FirstMargin=h.B1.sum(),SecondHits=a.B2.sum(),
                  Chosen=a.chosen.iloc[0],Ratio=a.margin.iloc[0],Peak=read('upgrade/cb0').peak.max(),
                  CrossGain=100*median(ext.quadratic),WeakCross=100*ext.set_index('key').loc['RB1','quadratic'],
                  WeakAgree=100*ext.set_index('key').loc['CB2','coherent'],FaceGain=100*median(1-f.reg_error/f.bottom_error),
                  FaceMin=100*f.gain.min(),FaceAbsolute=median(f.bottom_error-f.reg_error),
                  Agreement=100*median(f.agreement),WeakFace=100*f.agreement.iloc[2],Slope=f.upper.iloc[2],
                  UpperError=f.top_error.iloc[2],UpperOnly=100*median(sec[sec.subset=='upper'].gain),
                  ShiftMin=100*min(median(sec[sec['shift']==s].gain) for s in (-1,1)),
                  Energy=100*median(power.low_fraction),Mismatch=median(power.tensor_ratio),
                  Condition=median(power.condition)*1e-6,Improved=sum(rm[m,'registered']<rm[m,'figure'] for m in names),
                  Ridge=rm['ridge','registered'],RobustST=rm['ST','registered'],Smoother=rm['RTS','registered'],
                  Wins=sum(methods['ridge','registered']<methods['ST','registered']))
    for prefix,source in [('Face',f),('External',ext)]:
        for col in ['upper','lower','registered']:
            values[prefix+col.capitalize()]=median(source[col])
    counts_fit=[json.load(open(p))['trace'][-1]['i'] for p in Path('results').glob('*/*/*.json') if p.stem in ('registered','figure')]
    values.update(Fits=len(counts_fit),MinFits=min(counts_fit),MaxFits=max(counts_fit),
                  CarSteps=len(read('logs/newtonC0'))-1,RobotSteps=len(read('logs/newtonR0'))-1)
    assert used<=set(printed)==set(values), (used-set(printed),set(printed)^set(values))
    for key in printed:
        try:rounded(printed[key],values[key])
        except AssertionError as e:raise ValueError(key) from e
    assert set(re.findall(r'\\readtable\{(\w+)\.tex\}',combined))==checked
    print(f'PASS independent audit of {len(checked)} numerical tables, {len(printed)} macros and margin curve.')

if __name__=='__main__':
    validate()
