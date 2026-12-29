from pathlib import Path
from scipy.stats import binomtest
import numpy as np,pandas as pd
import json
root=Path(__file__).resolve().parents[1]
R=root/'results'
M=root/'manuscript'
models=['B2','B2_pre','Gated_B2','M1_pre','M1','Dual','Geometry','Spectral']
labels=['B2','B2 + screens','Gated-B2','M1 pre-veto','M1','Dual','Location LS','Spectral']
def table(name,rows):
    (M/(name+'.tex')).write_text(''.join(' & '.join(map(str,row))+r' \\'+'\n' for row in rows))
def ci(x,n):
    c=binomtest(int(x),int(n)).proportion_ci(method='exact')
    return dict(lower=c.low,upper=c.high)
def stats(q,m):
    yes=q[m]>=0
    ok=q[m]==q.truth
    err=yes&~ok
    ac=yes.sum()
    return dict(method=m,n=len(q),accepted=ac,correct=ok.sum(),wrong=err.sum(),coverage=yes.mean(),
        FAR=err.mean(),risk=err.sum()/ac if ac else np.nan,passed_veto=q.veto.sum(),**ci(err.sum(),len(q)))
def sign(win,lose):
    return binomtest(int(win),int(win+lose)).pvalue if win+lose else 1.
def real():
    a=pd.read_csv(R/'observed.csv')
    b=pd.read_csv(R/'joint.csv')
    assert len(a)==46 and a.key.is_unique and len(b)==112 and not b.duplicated(['key','truth']).any()
    result=[]; rows=[]
    for group,est,target in [('historical',17,18),('MIMU',0,10)]:
        q=a[a.group==group]
        assert len(q)==target
        for design in ['lower','joint']:
            cells=[]
            for m in models:
                if design=='joint':
                    if m not in b:
                        cells.append('--');continue
                    z=b[b.group==group]
                    good=(z[m]==z.truth).groupby(z.key).all()
                    n=good.sum()
                    w=((z[m]!=z.truth)&(z[m]>=0)).groupby(z.key).any().sum()
                else:
                    n=(q[m]==est).sum()
                    w=((q[m]>=0)&(q[m]!=est)).sum()
                result.append(dict(group=group,design=design,method=m,matched=n,discordant=w,n=target,**ci(n,target)))
                cells.append(f'{n}/{target}')
            rows.append(['MAGF' if group=='historical' else 'MIMU',design,*[cells[i] for i in [0,2,4,5,6,7]]])
    pd.DataFrame(result).to_csv(R/'record_intervals.csv',index=False)
    table('records',rows)
    ids=['CH4','D3','CB0','CN0']
    q=a.set_index('key').loc[ids]
    out=pd.read_csv(root/'records/original_margins.csv').set_index('id').loc[ids]
    np.testing.assert_allclose(out.M1_ratio,q.m_ratio,rtol=1e-8)
    table('rescue',[[k,f'{v.face_ratio:.3f}',f'{v.m_ratio:.3f}',f'{out.loc[k,"constant_prediction"]:.3f}',f'{v.fused_ratio:.3f}',v.Dual] for k,v in q.iterrows()])
    print('records',rows,flush=True)
    print(q[['b_ratio','face_ratio','m_ratio','fused_ratio','Gated_B2','M1','Dual','Geometry','Spectral']].to_string())
    return bool((q.Dual==17).all() and (a.query("group=='MIMU'").Dual==0).all() and (b.Dual==b.truth).all())
def rates():
    d=pd.read_csv(R/'rates.csv')
    from consensus import decisions
    picks=decisions()
    d=d.merge(picks.assign(consensus=True),on=['key','layout','init'],how='left',validate='one_to_one')
    runs=pd.read_csv(R/'branches.csv')
    obj=runs.loc[runs.groupby(['key','layout']).objective.idxmin(),['key','layout','init']].reset_index(drop=True)
    pd.testing.assert_frame_equal(picks,obj)
    obj.to_csv(R/'objective_only.csv',index=False)
    rows=[];stats=[]
    for name,cond in [('Original',d.init==1),('Skew',d.selected),('Consensus',d.consensus.eq(True))]:
        q=d[cond].sort_values('key')
        a,b=[q[q.layout==j].set_index('key') for j in (0,17)]
        assert len(q)==12 and a.n.equals(b.n)
        gains=1-b.vector/a.vector
        saved=dict(rule=name,wins=sum(gains>0),p_sign=sign(sum(gains>0),sum(gains<0)),median_gain=gains.median(),
                   **ci(sum(gains>0),len(a)))
        cells=[name]
        for lab,u in [('D',a),('R',b)]:
            saved[lab+'_median']=u.vector.median()
            saved[lab+'_pooled']=np.sqrt(np.average(u.vector**2,weights=u.n))
            saved[lab+'_TT1']=u.loc['TT1','vector']
            saved[lab+'_TT1cos']=u.loc['TT1','cosine']
        for key in ['D_median','R_median','D_pooled','R_pooled','R_TT1','R_TT1cos']:
            cells.append(f'{saved[key]:.3f}')
        rows.append([*cells,f'{saved["wins"]}/6'])
        stats.append(saved)
    table('branches',rows)
    assert (a.vector==d[(d.layout==0)&(d.init==1)].set_index('key').vector.sort_index()).all()
    pairs=pd.DataFrame(dict(drawing=a.vector,registered=b.vector,gain=gains))
    pairs['leave_out_pooled_D']=[np.sqrt(np.average(a.drop(i).vector**2,weights=a.drop(i).n)) for i in a.index]
    pairs['leave_out_pooled_R']=[np.sqrt(np.average(b.drop(i).vector**2,weights=b.drop(i).n)) for i in a.index]
    pairs.to_csv(R/'paired_rates.csv')
    pd.DataFrame(stats).to_csv(R/'rate_summary.csv',index=False)
    print(stats)
def simulations():
    a=pd.read_csv(R/'fresh.csv.gz')
    b=pd.read_csv(R/'stress.csv.gz')
    assert len(a)==16200 and a.groupby('amp').size().eq(3240).all()
    assert len(b)==9072 and b.groupby(['mode','tilt','deg']).size().eq(216).all()
    for q in [a,b]:
        assert ((q.Dual==q.M1)|(q.M1<0)).all()
        for method in ['M1','Gated_B2','Dual']:
            assert q[q.veto==0][method].eq(-1).all()
    total=pd.DataFrame([stats(a,m) for m in models]).set_index('method')
    total.to_csv(R/'fresh_summary.csv')
    print(total.to_string())
    trials=[]
    for group,cols,q in [('fresh',['amp','deg'],a),('stress',['mode','tilt','deg'],b)]:
        rows=[]
        for values,v in q.groupby(cols):
            for m in models:rows.append({**dict(zip(cols,values)),**stats(v,m)})
        pd.DataFrame(rows).to_csv(R/(group+'_slices.csv'),index=False)
    for m,l in zip(models,labels):
        s=total.loc[m]
        trials.append([l,int(s.accepted),int(s.wrong),f'{100*s.coverage:.2f}',f'{100*s.FAR:.4f}',
            f'{100*s.risk:.4f}' if s.accepted else '--',int((a[a.amp==0][m]>=0).sum())])
    table('prospective',trials)
    compare=[]
    for z,u in [('Gated_B2','M1'),('M1','Dual'),('B2_pre','Gated_B2'),('M1_pre','M1')]:
        for metric in ['correct','error','accepted']:
            def mask(k):
                d=a[k]>=0
                return {'correct':a[k]==a.truth,'error':d&(a[k]!=a.truth),'accepted':d}[metric]
            i,j=mask(z),mask(u)
            up=(j&~i).sum();down=(i&~j).sum()
            compare.append(dict(first=z,second=u,metric=metric,first_only=down,second_only=up,p_exact=sign(up,down)))
    pd.DataFrame(compare).to_csv(R/'paired.csv',index=False)
    return bool(total.loc['Dual','wrong']==total.loc['M1','wrong'])
if __name__=='__main__':
    r=real();rates()
    if (R/'stress.csv.gz').exists():
        s=simulations()
        (R/'diagnostic_decision.json').write_text(json.dumps(dict(scope="four sentinel records, nominal board, joint trials and fresh grid only. Excludes pitch stress and independent hardware validation",record_criteria=r,no_new_fresh_error=s,combined=s and r),indent=2))

def guard():
    a=pd.read_csv(R/'guard.csv.gz')
    assert len(a)==2304 and a.groupby(['mode','deg','state']).size().eq(72).all()
    b=pd.read_csv(R/'guard_real.csv')
    t=[]
    for cols in [['state'],['mode','deg','state']]:
        for key,q in a.groupby(cols):
            for m in ['Dual','guarded']:
                t.append({**dict(zip(cols,key if isinstance(key,tuple) else [key])),**stats(q,m)})
    v=pd.DataFrame(t)
    v.to_csv(R/'guard_summary.csv',index=False)
    print(v.iloc[:8,:7].to_string())
    print(b.groupby('group')[['Dual','guarded']].agg(lambda x:(x>=0).sum()))
    print(b[b.key.isin(['CH4','D3','CN0','CB0'])])
    keep=a.guarded>=0
    negative=a.state!='combined'
    print('secondary target',bool((~(keep & negative & a.guarded.ne(a.truth))).all() and (keep & ~negative & a.guarded.eq(a.truth)).any()))
if __name__=='__main__':guard()
