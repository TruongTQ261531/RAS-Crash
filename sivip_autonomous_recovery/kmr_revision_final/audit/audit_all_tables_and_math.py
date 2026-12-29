"""Independent reconstruction. Reference fragments in work/paper are read-only."""
from pathlib import Path
import hashlib,json,sys,os
from fractions import Fraction
import pandas as pd,numpy as np
A=Path(__file__).resolve().parent
ROOT=A.parent; W=ROOT/'work'
sys.path[:0]=[str(A),str(W),str(ROOT/'.deps')]
from gated_evidence import simulation_rows,measured
from math_check import symbolic,B,P,algebra
os.chdir(W)
def read(name):return pd.read_csv(name+'.csv')
def tex(rows):
    return ''.join(' & '.join(map(str,row))+r' \\'+'\n' for row in rows)
def check(t,name,rows,save=True):
    s=tex(rows)
    before=(W/'paper'/(name+'.tex')).read_text()
    assert s==before,(name,[(u,v) for u,v in zip(s.splitlines(),before.splitlines()) if u!=v][:2])
    if save:t[name]=s
def pct(x):return f'{100*x:.2f}'
def decisions(t):
    d=read('decisions'); f=read('full'); sy=read('sync')
    assert len(f)==4*(36+34) and not f.duplicated(['key','method','source']).any()
    assert not d.duplicated(['key','method']).any()
    assert set(sy[~sy.synced].key)=={'TT4','TT5'}
    assert set(f.query("source=='external'").key)==set(sy[sy.synced].key)
    h=f.merge(d,on=['key','method'],validate='many_to_one')
    assert len(h)==len(f) and (h.label_x==h.label_y).all()
    assert f[f.label<0].selected.isna().all() and f[f.label>=0].selected.notna().all()
    for src,q in f.groupby('source'):
        assert q.groupby('key').n.nunique().eq(1).all()
        for col in ['upper','drawing','disagreement','positive_D']:assert q.groupby('key')[col].nunique().eq(1).all()
    np.testing.assert_allclose(f.gain,1-f.selected/f.drawing,atol=1e-12,rtol=0)
    np.testing.assert_allclose(f.inter_gain,1-f.after/f.disagreement,atol=1e-12,rtol=0)
    groups={'Dev':['D1','D2','D3','D4'],'First':['CH','RH'],'Repeat':['CB','RB'],'MC1':['TT'],'Car C1':['CN'],'Robot C1*':['RN'],'MIMU':['MM']}
    aliases=dict(zip(read('development_ids').source_key,read('development_ids').paper_id))
    def key(k):return next(g for g,p in groups.items() if aliases.get(k,k).startswith(tuple(p)))
    d['cohort']=d.key.map(key);f['cohort']=f.key.map(key)
    methods=['B1','B2','B3','M1']
    check(t,'challenge',[(r.method,r.label,f'{r.ratio:.4f}') for r in d[(d.key=='CB0')&d.method.isin(methods)].sort_values('method').itertuples()])
    counts=[];upper=[]
    for (g,n) in zip(groups,[4,12,6,8,2,4,10]):
        q=d[d.cohort==g]
        entries=[]
        for m in methods:
            z=q.loc[q.method==m,'label']
            a=[int((z==i).sum()) for i in (0,17,1,-1)]
            if g=='MIMU' and m=='B1':assert not len(z)
            else:assert sum(a)==len(z)==n
            entries.append('/'.join(map(str,a)) if len(z) else '--')
        counts.append((g,n,*entries))
        if g=='MIMU':continue
        a=[]
        for m in ['upper_B3','upper_M1_base0','upper_M1_base17']:
            z=q.loc[q.method==m,'label']
            assert len(z)==n
            a.append(f'{(z==0).sum()}/{(z>0).sum()}/{(z<0).sum()}')
        upper.append((g,*a))
    check(t,'labels',counts);check(t,'negative',upper)
    rows=[]
    for (g,src),q in f[f.method=='M1'].groupby(['cohort','source']):
        a=q[q.label>=0]
        both=((a.selected<a.drawing)&(a.after<a.disagreement)).sum()
        rows.append((g,src,len(q),len(a),both,*[f'{np.median(a[col]):.4f}' for col in ['upper','drawing','selected']],
                     *[pct(np.median(a[col])) for col in ['gain','inter_gain','positive_D','positive_R']]))
    check(t,'benefits',rows)
    detailed=[]
    for k in read('support').key:
        s=d[d.key==k].set_index('method')
        a=f[(f.key==k)&(f.method=='M1')&(f.label>=0)].set_index('source')
        detailed.append((aliases.get(k,k),*[max(-1,int(s.label[m])) if s.label[m]>=0 else 'A' for m in methods],
          *[f'{s.ratio[m]:.2f}' for m in ('B3','M1')],*[pct(a.loc[src,col]) if src in a.index else '--' for src,col in [('external','gain'),('upper','gain'),('upper','inter_gain')]]))
    check(t,'byrecord',detailed)
    for r in f[(f.method=='M1')&f.key.isin(['CB0','TT0'])].itertuples():
        b=np.load('trace_'+r.key+'_'+r.source+'.npz')
        assert len(b['t'])==r.n
        for tag in ['D','R']:
            np.testing.assert_allclose([(b[tag]>0).mean(),np.mean((b[tag]-b['ideal'])**2)**.5],
                [getattr(r,'positive_'+tag),getattr(r,'err_'+tag)],rtol=0,atol=1e-12)
    return d

def stress(t,d):
    a=read('direct'); other=read('stress')
    j=a.merge(other,on=['key','group','method','truth'],validate='one_to_one')
    assert len(a)==len(other)==len(j)==2856 and (j.label_x==j.label_y).all()
    assert (j.top_x==j.top_y).all() and j[(j.method=='B2')&(j.group=='joint')].tie.all()
    rows=[];rejected={}
    for (src,g),q in j.groupby(['source','group']):
        n=18 if src=='MAGF' else 10
        ids=set(range(24)) if g=='lower' else {0,7,17,22}
        expected=d[d.cohort.isin(['First','Repeat'] if src=='MAGF' else ['MIMU'])]
        assert set(q.key)==set(expected.key)
        cells=[]
        for m in ['B1','B2','B3','M1']:
            z=q[q.method==m]
            if m=='B1' and src=='MIMU':
                assert z.empty
                cells.append('--');continue
            assert len(z)==n*len(ids)
            assert all(set(s.truth)==ids for _,s in z.groupby('key'))
            cells.append(f'{(z.label_x==z.truth).sum()}/{len(z)}')
            if m in ['B3','M1'] and src=='MAGF':
                bad=set(z.loc[z.label_x<0,'key'])
                assert (z.label_x<0).sum()==len(bad)*len(ids)
                assert (z.label_x.eq(z.truth)|z.label_x.lt(0)).all()
                rejected[g+m]=sorted(bad)
                if g=='lower':assert bad==set(expected[(expected.method==m)&(expected.label<0)].key)
        rows.append((src,g,*cells))
    assert rejected=={'jointB3':['CB1','RB1','RH4'],'lowerB3':['CB1','RB1','RH4'],'lowerM1':['CH4'],'jointM1':[]}
    check(t,'injections',rows)
    return rejected

def simulation(t):
    m=simulation_rows()
    assert measured()=={'MAGF':72,'MIMU':40}
    edges=[-1,0,.1,1,10,100,np.inf]
    m['bin']=pd.cut(m.snr,edges,labels=['zero','0-.1','.1-1','1-10','10-100','>100'])
    s=[];overall=[];mc={};raw=[];abl=[]
    def tally(q):
        ok=q.label>=0;err=(q.amp==0)|(q.truth!=q.label)
        return int(ok.sum()),int((ok&err).sum()),int(((q.top==q.truth)&(q.amp!=0)).sum())
    for name,q in m.groupby('method'):
        n=len(q);assert n==16200 and q.groupby('amp').size().eq(3240).all()
        assert q.groupby(['amp','deg','noise_a','mm','aspect']).truth.nunique().eq(24).all()
        accepted,wrong,top=tally(q)
        pure=tally(q[q.amp==0])[1]
        high=q[q.snr>1]
        coverage=accepted/n;far=wrong/n;risk=wrong/accepted
        mc[name]=dict(accepted=accepted,wrong=wrong,translations=pure,accepted_gt1=tally(high)[0],wrong_gt1=tally(high)[1],gt1=len(high),risk=risk,far=far)
        for what,num,den in [('FAR',wrong,n),('risk',wrong,accepted),('translation',pure,3240),('coverage',accepted,n),('top1',top,n)]:
            z=Fraction(num,den)*100
            raw.append([name,what,num,den,str(z),f'{float(z):.4g}',f'{float(z):.4f}'])
        if name!='M1-base':
            overall.append([name,n,accepted,wrong,pct(top/n),pct(coverage),f'{100*far:.4f}',f'{100*risk:.4f}'])
            sub=[]
            for b,v in q.groupby('bin',observed=True):
                ac,w,tp=tally(v);l=len(v)
                sub.append((name,b,l,ac,w,pct(tp/l),pct(ac/l),f'{100*w/l:.4f}'))
            assert [sum(r[i] for r in sub) for i in [2,3,4]]==[n,accepted,wrong]
            s.extend(sub)
        if name.startswith('M1'):
            assert tally(high)[1]==0
            abl.insert(0,('M1 without veto' if name=='M1-base' else 'M1 with veto',accepted,wrong,pct(coverage),f'{100*risk:.4f}',f'{pure}/3240'))
    assert mc['B2']['wrong']==6502 and [mc['M1-base'][i] for i in ('wrong','accepted','translations')]==[5,7854,2]
    check(t,'monte',overall);check(t,'snr',s);check(t,'ablation',abl)
    pd.DataFrame(raw,columns=['method','metric','numerator','denominator','exact_percent','four_significant_digits','four_decimals']).to_csv(A/'EXACT_RATES.csv',index=False)
    return mc
def more(t,d):
    b=pd.read_csv(A/'TABLE7_RAW_J1_J2_DIAGNOSTIC.csv').set_index('id')
    g=pd.read_csv(A/'TABLE7_all_permutations.csv')
    assert b.cohort18.sum()==18 and len(b)==36 and g.groupby('id').permutation.nunique().eq(24).all()
    aliases=dict(zip(read('development_ids').paper_id,read('development_ids').source_key))
    for name,r in b.iterrows():
        z=g[g.id==name]
        for rule in ['B3','M1']:
            a=np.sort(z[rule].values)
            o=d[(d.key==aliases.get(name,name))&(d.method==rule)].iloc[0]
            np.testing.assert_allclose(a[:2],[r[rule+'_J1'],r[rule+'_J2']],rtol=0,atol=1e-14)
            np.testing.assert_allclose(a[1]/a[0],o.ratio,rtol=1e-9)
            np.testing.assert_allclose((a[1]-a[0])/r[rule+'_noise_variance'],r[rule+'_margin'],rtol=1e-9)
            assert o.label==r[rule+'_decision']
        np.testing.assert_allclose(r.constant_prediction,1+(r.B3_ratio-1)/(1+r.relative_offset),rtol=1e-10)
        np.testing.assert_allclose(z.offset,z.M1-z.B3,atol=1e-14)
    t['offsets']=tex([[k,*[f'{1000*r[c]:.3f}' for c in ('B3_J1','B3_J2','M1_J1','M1_J2')],
        *[f'{r[c]:.3f}' for c in ('B3_ratio','M1_ratio','constant_prediction')],
        *[f'{r[c]:.1f}' for c in ('B3_margin','M1_margin')]] for k,r in b.loc[['CH4','D3','CB0','CN0']].iterrows()])
    a=read('rate_records')
    pd.testing.assert_frame_equal(a,pd.read_csv(A/'replay/rates.csv'),atol=1e-12,rtol=0)
    support=pd.read_csv(A/'MC1_support.csv')
    assert len(support)==8 and (support.span_x!=support.span_y).all() and (support.min_upper_alpha_z<0).all() and (support.max_upper_alpha_z>0).all()
    base=support[support.synced].set_index('key').sort_index()
    trace=json.load(open('rate_traces.json'))
    z=[]
    for method in ('drawing','registered'):
        q=a[a.method==method].set_index('key').sort_index()
        assert len(q)==6 and (q.n==base.n).all() and q.converged.all() and (q.scaled<1e-5).all()
        for k,row in q.iterrows():
            h=trace[k+'_'+method]
            assert len(h)==row.iterations+1 and h[-1]['scaled']<1e-5
            assert all(u['f']+1e-9>=v['f'] for u,v in zip(h,h[1:]))
        np.testing.assert_allclose(q.vector,np.linalg.norm(q[['x','y','z']],axis=1),atol=1e-12,rtol=0)
        z.append(q)
    sign=read('sign').set_index('key').sort_index()
    np.testing.assert_allclose(sign.z_rmse,z[1].z,atol=1e-12,rtol=0)
    assert list(sign[sign.z_cosine<0].index)==['TT1']
    rows=[]
    for k in ['x','y','z','vector']:
        before,after=[u[k].to_numpy() for u in z]
        rows.append(['$'+k+'$' if k!='vector' else 'Vector',f'{np.median(before):.4f}',f'{np.median(after):.4f}',pct(np.median(1-after/before)),f'{sum(after<before)}/6'])
    check(t,'rates',rows)
    return dict(constant_records=int(((b.c_max-b.c_min)<1e-12).sum()),pooled_rate=[float(np.sqrt(np.sum(q.n*q.vector**2)/q.n.sum())) for q in z])

def supplement(t):
    sy=symbolic()
    rows=[]
    for i,p in enumerate(P):
        a,b,c,d=(B[list(p)].T@B//4).ravel()
        group='non-dihedral' if sy[i]['group']!='0' else 'identity' if a+d==2 else 'half' if a+d==-2 else 'reflection' if a*d-b*c<0 else 'quarter'
        rows.append([i,''.join(map(str,p)),group,a,b,c,d,f'{(a+d)/2:g}',b,-c,b,c])
    check(t,'duality',rows)
    measurements=pd.read_csv(A/'measurement_checks.csv')
    rows=[]
    for phase in ['reserve','faces']:
        v=measurements[measurements.phase==phase].sort_values('key')
        assert len(v)==6
        np.testing.assert_allclose(1-v.rmse_R/v.rmse_D,v.gain,atol=1e-12,rtol=0)
        rows.extend([[b.key,f'{b.duration:.2f}',f'{b.rmse_D:.4f}',f'{b.rmse_R:.4f}',f'{b.signed_radius:.4f}',f'{100*b.ratio:.1f}'] for b in v.itertuples()])
    check(t,'radius',rows)
    v=pd.read_csv(A/'secondary.csv')
    assert len(v)==42 and v.groupby(['hz','subset','shift']).key.nunique().eq(6).all()
    g=v.groupby(['hz','subset','shift'])[['gain','abs_gain','agreement','upper','lower','registered']].median()
    check(t,'stress',[[*idx,*[f'{v:.3f}' for v in row]] for idx,row in g.iterrows()])
    b=pd.read_csv(A/'EQ3_SENSITIVITY_TABLE.csv')
    assert len(b)==108 and b.trials.eq(4096).all() and (b[b.deg<=b.cap].noiseless==0).all()
    q=b[(b['mode']=='bimodal')&(b.deg==2.1)&(b.cap==2)]
    assert len(q)==2 and (q.noiseless==4096).all() and (q.noisy_with_tau==0).all()
    t['sensitivity']=tex([[f'{ang:.1f}',*[int(b[(b['mode']==mode)&(b.force==3)&(b.cap==cap)&(b.deg==ang)].noisy_with_tau.item()) for mode in ['isotropic','bimodal'] for cap in [2,2.5,3]]] for ang in [2.,2.1,2.5,3.,4.,5.]])

def main(write=True):
    t={}
    d=decisions(t)
    rec=dict(rejections=stress(t,d),sim=simulation(t),**more(t,d))
    supplement(t)
    rec.update(math=json.load(open(A/'math.json')),audit='PASS',table_sha256={k:hashlib.sha256(v.encode()).hexdigest() for k,v in t.items()})
    assert rec['math']['algebra']['qr_error']<=1e-14
    if write:
        for k,v in t.items():
            folder='supplement' if k in ['sensitivity','radius','stress','ablation','snr','duality','byrecord','negative'] else 'manuscript'
            (ROOT/folder/(k+'.tex')).write_text(v)
        (A/'tables_assert_receipt.json').write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n')
    return t,rec
if __name__=='__main__':
    t,r=main()
    print('PASS',r['sim'],r['constant_records'],r['pooled_rate'])
