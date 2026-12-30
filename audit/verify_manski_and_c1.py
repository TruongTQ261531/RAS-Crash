"""Descriptive contrasts and partial identification from the frozen recording scores."""
from pathlib import Path
from math import comb
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pandas as pd,numpy as np
from scipy.stats import binomtest,fisher_exact
from src.geometry import layout

def fisher(x,n,y,m):
    return float(fisher_exact([[x,n-x],[y,m-y]],alternative='two-sided').pvalue)
def ci(x,n):
    return list(binomtest(x,n).proportion_ci(.95,method='exact'))
def verify():
    log=pd.read_csv('results/consort.csv').query("platform!='Turntable'")
    a=pd.read_csv('results/mag.csv').query("search=='raw' and platform!='Turntable'")
    assert len(log)==115 and len(a)==79 and a.key.is_unique and log.key.is_unique
    assert set(a.key)==set(log[log.reason=='included'].key)
    assert (log.reason=='missing DOT 12').sum()==9
    mask=(log.platform=='Robot') & (log.config=='C1')
    assert mask.sum()==27 and log[mask].reason.str.startswith('no common').all()
    good=a.Dual_P2==a.truth
    base=a.M1==a.truth
    c1=a.config=='C1'
    assert c1.sum()==17 and (a[c1].platform=='Car').all()
    assert good[c1].sum()==12 and good[~c1].sum()==62 and (a[~good].Dual_P2==-1).all()
    assert base.sum()==61 and good.sum()==74
    out={'manski_intact':[74/106,101/106],'manski_all':[74/115,110/115],
         'cp_full_failure_scenario':ci(74,115),'cp_pitch':ci(11,14),
         'fisher_c1':fisher(12,17,62,62),'fisher_ground':fisher(74,79,61,79),
         'mcnemar_ground':float(binomtest(sum(good&~base),sum(good!=base)).pvalue)}
    for origins in (True,False):
        e=[np.sum(layout(key,origins)[0,:2]**2) for key in ('C1','C2','C3')]
        out['sensor_energy' if origins else 'box_energy']=dict(m2=e,ratio=[e[1]/e[0],e[2]/e[0]])
    s=pd.read_csv('results/sim_summary.csv').set_index(['grid','group','method']).sort_index()
    for grid,col,k,l in [('standard','wrong','M1','GB2'),('tilt','wrong','M1','GB2'),
                         ('tilt','wrong','Dual_P2','GB2'),('jitter','wrong','Dual_P2','GB2'),
                         ('jitter','wrong','M1_aniso','GB2'),('independent','correct','Dual_P2','M1'),
                         ('coherent','correct','Dual_P2','M1')]:
        g=s.loc[(grid,'all')]
        n=int(g.loc[k,'n'])
        out[grid+'_'+k+'_vs_'+l]=fisher(int(g.loc[k,col]),n,int(g.loc[l,col]),n)
    # The only as-extreme tables place all 27 errors on one side or the other.
    j=s.loc[('jitter','all')]
    assert (j.loc[['GB2','Dual_P2','M1_aniso'],'n']==4800).all()
    assert tuple(j.loc[['GB2','Dual_P2','M1_aniso'],'wrong'])==(27,0,0)
    for method in ('Dual_P2','M1_aniso'):
        np.testing.assert_allclose(out['jitter_'+method+'_vs_GB2'],2*comb(4800,27)/comb(9600,27),rtol=1e-13,atol=0)
    assert s.loc[('standard','all','GB2'),'paired_M1_wrong']==.0625
    tier=s.loc[('standard','multi_0.04'),'accepted']
    assert tuple(tier.loc[['M1','Dual_P2']])==(1597,60)
    allstd=s.loc[('standard','all'),'accepted']
    drop=int(tier.M1-tier.Dual_P2)
    out['coverage_loss']=drop/int(tier.M1)
    out['share_of_net_loss']=drop/int(allstd.M1-allstd.Dual_P2)
    stress=s.loc[('tilt','all')]
    out['stress_far']={k:float(stress.loc[k,'far']) for k in ['GB2','M1','Dual_P2']}
    out['stress_risk']=float(stress.loc['Dual_P2','risk'])
    assert stress.loc['Dual_P2','accepted']==20 and stress.loc['Dual_P2','wrong']==17
    pitch=s.loc[('tilt','cont_pitch','Dual_P2')]
    assert pitch.accepted==14 and pitch.wrong==11
    assert s.loc[('tilt','outside','Dual_P2'),'wrong']==17
    out['g_spec_turn']=float(s.loc[('jitter','all','GSpec'),'correct']/2400)
    assert sum(s.loc[(g,'all','M1'),'n'] for g in s.index.levels[0])==41640
    b=pd.read_csv('results/board.csv')
    out['board']={}
    for search in ['lower','joint']:
        d=b[b.search==search].groupby('key').first()
        x,y=d.M1_ratio.median(),d.M1_aniso_ratio.median()
        out['board'][search]=[x,y,max(x,y)/min(x,y)]
    return out

if __name__=='__main__':
    result=json.dumps(verify(),indent=2)
    Path('audit/SENSITIVITY.json').write_text(result+'\n')
    print(result)
