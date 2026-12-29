from pathlib import Path
import pandas as pd,numpy as np,json
def cohort(k):
    return next((v for a,v in [('CH','First'),('RH','First'),('CB','Repeat'),('RB','Repeat'),('TT','MC1'),('CN','Car C1'),('RN','Robot C1*'),('MM','MIMU')] if k.startswith(a)),'Dev')
def stats(a):
    ok=(a.label>=0)
    null=a.amp.eq(0) if 'amp' in a else np.zeros(len(a),dtype=bool)
    bad=ok&((a.label!=a.truth)|null)
    return dict(n=len(a),correct=int((ok&~bad).sum()),accept=int(ok.sum()),wrong=int(bad.sum()),coverage=ok.mean(),
        risk=bad.sum()/ok.sum() if ok.any() else np.nan,far=bad.mean(),top1=((a.top==a.truth)&~null).mean())
def aggregate(d,cols):
    return pd.DataFrame([{**dict(zip(cols,k)),**stats(a)} for k,a in d.groupby(cols,observed=True)])
def main():
    d=pd.read_csv('decisions.csv')
    d['cohort']=d.key.map(cohort)
    d['truth']=np.where(d.key.str.startswith('MM')|d.method.str.startswith('upper'),0,17)
    v=d[~d.key.str.startswith(('CN','RN','TT'))|d.method.str.startswith('upper')]
    aggregate(v,['cohort','method']).rename(columns={'far':'discordance_per_attempt'}).to_csv('conditional.csv',index=False)
    aggregate(pd.read_csv('stress.csv'),['source','group','method']).to_csv('stress_summary.csv',index=False)
    from gated_evidence import simulation_rows, measured
    m=simulation_rows()
    m['bin']=pd.cut(m.snr,[-1,0,.1,1,10,100,np.inf],labels=['zero','0-.1','.1-1','1-10','10-100','>100'])
    aggregate(m,['method','bin']).to_csv('snr.csv',index=False)
    aggregate(m,['method','amp']).to_csv('motion.csv',index=False)
    aggregate(m,['method']).to_csv('monte_summary.csv',index=False)
    curves=[]
    for threshold in [1,1.2,1.5,2,3,5,10,20]:
        for method,a in m.groupby('method'):
            gate=(a.excited==True) if method!='B2' else True
            if method=='M1': gate=gate&(a.supported_n>=40)
            label=a.top.where(gate&(a.ratio>=threshold),-1)
            curves.append(dict(method=method,threshold=threshold,**stats(a.assign(label=label))))
    pd.DataFrame(curves).to_csv('curve.csv',index=False)
    f=pd.read_csv('full.csv')
    f['cohort']=f.key.map(cohort)
    rows=[]
    for (c,src,method),a in f.groupby(['cohort','source','method']):
        paired=a[a.label>=0]
        rows.append(dict(cohort=c,source=src,method=method,available=len(a),accepted=len(paired),
                    both=((paired.gain>0)&(paired.inter_gain>0)).sum(),
                    **paired[['upper','drawing','selected','gain','inter_gain','positive_D','positive_R','err_D','err_R','err_cycle17']].median().to_dict()))
    pd.DataFrame(rows).to_csv('metrics.csv',index=False)
    outcome=dict(joint_correct=measured(),primary='M1',ablation='M1-base',simulation_reuse=True,prospective_hardware_replication=False)
    for c in ['First','Repeat','MC1','C1','MIMU']:
        keys=d.cohort.str.contains(' C1') if c=='C1' else d.cohort==c
        a=d[keys&d.method.eq('M1')]
        b=d[keys&d.method.eq('B3')]
        sel=a[a.label>=0]
        pair=f[(f.key.isin(sel.key))&(f.source=='external')&(f.method=='M1')&(f.gain>0)&(f.inter_gain>0)]
        usable=pair[~pair.key.str.startswith('RN')]
        stats_c=dict(n=len(a),accepted=len(sel),both_positive_exploratory=len(pair),both_positive_primary=len(usable),
                     conflict=len(sel)-int(sel.label.value_counts().max()) if len(sel) else 0)
        if c in ['MC1','C1']:
            stats_c['benefit_pass']=bool(len(sel)>=.75*len(a) and len(usable)>=.75*len(a) and stats_c['conflict']<=1)
            if c=='C1': stats_c['identity_pass']=bool((a.label==0).all() and (b.label==0).all())
        if c in ['First','Repeat']:
            for method in ['B1','B2','B3','M1']:
                stats_c[method+'_match17']=int((d[keys&d.method.eq(method)].label==17).sum())
        outcome[c]=stats_c
    outcome['sim']={}
    for method in ['B3','M1','M1-base']:
        t=m[m.method==method]
        z=stats(t)
        z.update(translations=int((t[t.amp==0].label>=0).sum()),high=stats(t[t.amp==.8])['coverage'])
        z['passed']=bool(z['risk']<=.01 and z['far']<=.01 and not z['translations'] and z['high']>=.5)
        outcome['sim'][method]=z
    outcome['CB0']=d[d.key.eq('CB0')].set_index('method')[['ratio','top','label']].to_dict('index')
    outcome['not_synced']=pd.read_csv('sync.csv').query('not synced').key.tolist()
    outcome['retrospective_all_match']=all(outcome[c]['M1_match17']==outcome[c]['n'] for c in ['First','Repeat'])
    outcome['mimu_stress_pass']={}
    for method in ('B3','M1'):
        a=pd.read_csv('stress_summary.csv').query("source=='MIMU' and method==@method")
        outcome['mimu_stress_pass'][method]=bool((a.correct>=.90*a.n).all() and (a.wrong==0).all())
    Path('decision.json').write_text(json.dumps(outcome,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
