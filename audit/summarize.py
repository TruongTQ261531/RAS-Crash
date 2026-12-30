from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import beta,fisher_exact,binomtest
from src.selectors import METHODS,UNG
from experiments.spectral_gap import diagnostic
sizes=dict(standard=16200,joint=2400,tilt=8640,jitter=4800,independent=3600,coherent=6000)
def ratio(a,b):return a/b if b else np.nan
def cp(k,n):
    return (beta.ppf(.025,k,n-k+1) if k else 0.,beta.ppf(.975,k+1,n-k) if k<n else 1.)
def contrast(a,b):
    x,y=int(a.sum()),int(b.sum())
    d,e=int((a&~b).sum()),int((~a&b).sum())
    return fisher_exact([[x,len(a)-x],[y,len(b)-y]]).pvalue,binomtest(d,d+e).pvalue if d+e else 1.
def subsets(d):
    yield 'all',d
    if d.grid.iloc[0]=='tilt':
        yield 'outside',d[d.deg>2]
        for mode,g in d.groupby('mode'):
            yield mode,g
            for deg,s in g.groupby('deg'):yield mode+'_'+str(float(deg)),s
    else:
        for (mode,x),g in d.groupby(['mode','level']):yield mode+'_'+str(float(x)),g
def simulation():
    rows=[]
    for grid,n in sizes.items():
        d=pd.read_csv('results/'+grid+'.csv.gz')
        assert len(d)==n and not d.duplicated(['mode','level','deg','rep']).any()
        for group,g in subsets(d):
            for method in METHODS+UNG:
                match=g[method]==g.truth
                wrong=(g[method]>=0)&~match
                a=int((g[method]>=0).sum());w=int(wrong.sum())
                row=dict(grid=grid,group=group,method=method,n=len(g),correct=a-w,accepted=a,wrong=w,coverage=a/len(g),risk=ratio(w,a),far=w/len(g))
                for ref in ['M1','Dual_P2']:
                    for name,flag,baseline in [('wrong',wrong,(g[ref]>=0)&(g[ref]!=g.truth)),('match',match,g[ref]==g.truth)]:
                        pf,pm=contrast(flag,baseline)
                        row['fisher_'+ref+'_'+name]=pf;row['paired_'+ref+'_'+name]=pm
                rows.append(row)
    return pd.DataFrame(rows)
def strata(d):
    yield 'all',d
    for k,g in d.groupby('platform'):yield k,g
    ground=d[d.platform.isin(['Car','Robot'])]
    yield 'ground',ground
    for k,g in ground.groupby('config'):yield k,g
    for (k,c),g in ground.groupby(['platform','config']):yield k+' '+c,g
    for k,g in ground.groupby('exposed'):yield 'prior' if k else 'additional',g
    yield 'development',ground[ground.key.isin(['C0','R0','C1','R1'])]
    yield 'historical',ground[ground.key.str.match('^[CR][HB]')]
def real():
    cons=pd.read_csv('results/consort.csv')
    assert cons.platform.value_counts().to_dict()==dict(Car=47,Robot=68,Turntable=26)
    assert cons.key.is_unique
    d=pd.concat([pd.read_csv('results/'+key+'.csv') for key in ('mag','board')])
    assert set(d[d.platform!='PCB'].key)==set(cons[cons.reason=='included'].key)
    assert d[d.platform=='PCB'].key.nunique()==10
    rows=[]
    for search,s in d.groupby('search'):
        count={'raw':1,'lower':24,'joint':4}[search]
        assert (s.groupby('key').size()==count).all() and not s.duplicated(['key','truth']).any()
        assert s.key.nunique()==d.key.nunique()
        for name,g in strata(s):
            if name=='all' or not len(g):continue
            for method in METHODS:
                ok=g[method]==g.truth
                good=int(ok.groupby(g.key).all().sum())
                accepted=int((g[method]>=0).groupby(g.key).all().sum())
                n=g.key.nunique()
                lo,hi=cp(good,n)
                rows.append(dict(search=search,stratum=name,method=method,k=good,n=n,lo=lo,hi=hi,accepted=accepted,
                                 wrong=accepted-good,median_ratio=g[method+'_ratio'].median() if method+'_ratio' in g else np.nan))
    return pd.DataFrame(rows)
def derive():
    return {'sim_summary':simulation(),'real_summary':real(),'gaps':diagnostic()}
if __name__=='__main__':
    for name,df in derive().items():df.to_csv('results/'+name+'.csv',index=False)
