"""Recalculate from retained window and gap scores. No sensor downloads."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.stats import rankdata

L = Path(__file__).resolve().parent
D = L.parent
K = D/'stage_k_scientific_strengthening'
J = D/'stage_j_hardening'
G = D/'stage_g'
C, S, T = 'KMRDS_Cand_AB','KMRDS_v1_ScenarioTau','KMRDS_v1_ConsistentTau'
B, M, U = 'B4_Matched_SatMask','MMCC_SatMask','B6_SatMask'
B0, G4 = 'B0_DMU_Linear','B4_Matched_VibLP_QGap'
tracks = {'NavINST_5A1_3IMU_NonCircular':'5A1','NavINST_5A2_Hetero200_100':'5A2',
          'BoreasRT_5B2_SamePlatform':'5B2'}
read = pd.read_csv

def signed(d):
    # Enumerate all sign assignments, with midranks and zeros discarded.
    d = d[d != 0]
    if not len(d):
        return 1.
    r = rankdata(abs(d))
    scores = np.array([0.])
    for v in r:
        scores = np.concatenate((scores+v,scores-v))
    return np.mean(abs(scores) >= abs(r @ np.sign(d)))

def holm(p):
    order = np.argsort(p)
    a = np.minimum(1,np.maximum.accumulate(np.array(p)[order]*np.arange(len(p),0,-1)))
    return a[order.argsort()]

def close(a,b):
    np.testing.assert_allclose(a,b,rtol=1e-9,atol=1e-11)

def prospective(out):
    df = read(K/'PROSPECTIVE_EVALUATION.csv')
    ref = read(K/'phase5_prospective_fixed_stats.csv')
    proto = json.loads((K/'FROZEN_CONFIRMATION_PROTOCOL.json').read_text())
    groups = proto['predeclared_comparators']
    names = sum([v for v in groups.values() if isinstance(v,list)],[])
    assert len(df)==5720 and len(ref)==210 and set(df.method)==set(names)
    wide = df.pivot(index=['track','channel','scenario','win_id'],columns='method',values='rmse_all')
    assert np.isfinite(wide.values).all()
    means = wide.groupby(level=[0,1,2]).mean()
    means['mean_candidate_fi_f1'] = df[df.method==C].groupby(['track','channel','scenario']).fi_f1.mean()
    by_fault = df.groupby(['track','channel','scenario','method']).rmse_fault.agg(['mean','count'])
    by_fault.to_csv(out/'FAULT_MASK_DIAGNOSTIC.csv')
    means.to_csv(out/'FINAL_MATCHED_BASELINE_SUMMARY.csv')
    rows = []
    for (tr,comp),fam in ref.groupby(['track','comp']):
        assert comp in (S,T,B,M,U)
        assert set(zip(fam.ch,fam.sc))==set(means.loc[tr].index) and len(fam)==len(means.loc[tr])
        raw = []
        for r in fam.itertuples():
            w = wide.loc[tr,r.ch,r.sc]
            a,b = w[C].values,w[comp].values
            p = signed(b-a)
            raw.append(p)
            assert len(a)==r.n_win==(8 if tracks[tr]=='5B2' else 12)
            assert sum(a<b)==r.wins
            rel = 100*(1-a.mean()/b.mean())
            close([a.mean(),b.mean(),rel,p],[r.mean_cand,r.mean_comp,r.rel_red_pct,r.p_raw])
            rows.append([tracks[tr],r.ch,r.sc[:2],comp,len(a),a.mean(),b.mean(),rel,r.wins,p,r.p_holm])
        close(holm(raw),fam.p_holm)
    assert len(rows)==210
    f = pd.DataFrame(rows,columns='track axis fault comparator n AB other reduction_pct wins p holm'.split())
    f.to_csv(out/'PROSPECTIVE_RECHECK.csv',index=False)
    # Additional descriptive B0 comparisons, separate from the 210 published tests.
    checks = []
    def check(h,tr,ch,sc,m,margin,detail):
        block = wide.loc[next(k for k,v in tracks.items() if v==tr),ch]
        sub = block[block.index.get_level_values(0).str.startswith(sc+'_')]
        a,b = sub[C],sub[m]
        effect = 100*(1-a.mean()/b.mean())
        status = 'PARTIAL' if margin is None else ('PASS' if effect>=margin else 'FAIL')
        checks.append([h,tr,ch,sc,m,len(a),a.mean(),b.mean(),effect,margin,int((a<b).sum()),status,detail])
    for tr in tracks.values():
        for ch in ['wz','ay']:
            for i in ([1,5,8] if tr=='5A1' else [1,2,3,5,6,8]):
                sc = f'F{i}'
                check('H1',tr,ch,sc,S,-1,'non-clipping')
                if i==5 or (ch=='wz' and i==2):
                    check('H1',tr,ch,sc,T,50,'fixed tau')
        check('H2',tr,'wz','F7',S,40,'compound')
        check('H2',tr,'ay','F4',S,-5,'non-regression')
        for m in (B,U,M):
            check('H2',tr,'wz','F7',m,None,'competitive undefined')
    for ch in ('wz','ay'):
        check('H3','5A2',ch,'F1',G4,-10,'dropout')
        for sc in (['F5','F8'] if ch=='wz' else ['F5']):
            for m in (B,U,M):
                check('H3','5A2',ch,sc,m,50,'F5 not axis restricted in protocol')
        check('H4','5A1',ch,'F1',B0,0,'strict decrease observed')
        for sc in ('F5','F8'):
            for m in (G4,'MMCC_DualRTS_NoParity'):
                check('H4','5A1',ch,sc,m,None,'RMSE proxy only, comparator isolation scores absent')
    pd.DataFrame(checks,columns='hypothesis track axis fault comparator n AB other reduction_pct minimum_pct wins component interpretation'.split()).to_csv(out/'HYPOTHESIS_RECONCILIATION.csv',index=False)
    return f

def study2(out):
    data = pd.concat([read(G/'study2_dual_imu_faults.csv'),read(J/'phase4_matched_controls_study2.csv')])
    w = data.pivot(index=['channel','scenario','sequence','win_id'],columns='method',values='rmse_all')
    assert len(w)==640 and not w.isna().any().any()
    seq = w.groupby(level=[0,1,2]).mean()
    a = read(G/'study3_ablations.csv').pivot(index=['channel','scenario','win_id'],columns='ablation',values='rmse_all')
    assert a.shape==(640,10)
    close(a.Full_KMRDS,w.KMRDS_Proposed.droplevel('sequence').reindex(a.index))
    a.groupby(level=[0,1]).mean().to_csv(out/'HISTORICAL_ABLATION.csv')
    ref = read(K/'STATISTICAL_REASSESSMENT.csv')
    assert len(ref)==112
    counts = {}
    for key,fam in ref.groupby('comparator_rule'):
        assert len(fam)==16 and set(zip(fam.channel,fam.scenario))==set(w.index.droplevel([2,3]))
        ps, effects = [],[]
        for r in fam.itertuples():
            block = seq.loc[r.channel,r.scenario]
            assert len(block)==r.n_clusters==10
            if key.startswith('BEST'):
                pool = ['B4_Gauss_MR_DualRTS','B5_Huber_MR_DualRTS','B6_StudentT_MR_DualRTS','B7_BAC_InnovSwitch']
                if key=='BEST_MATCHED':
                    pool += [G4,'B7_Matched_VibLP','MMCC_DualRTS_NoParity']
                assert block[pool].mean().idxmin()==r.comparator_name
            else:
                assert key=='FIXED:'+r.comparator_name
            a,b = block.KMRDS_Proposed.values,block[r.comparator_name].values
            d = b-a
            ps.append(signed(d))
            effects.append(d.mean())
            hl = np.median((d[:,None]+d)[np.triu_indices(len(a))])/2
            cliff = np.sign(a[:,None]-b).mean()
            idx = np.random.default_rng(42).integers(10,size=(10000,10))
            ci = np.percentile(100*d[idx].mean(1)/b[idx].mean(1),[2.5,97.5])
            close([a.mean(),b.mean(),d.mean(),100*d.mean()/b.mean(),(d>0).sum(),hl,cliff,*ci],
                  [r.mean_kmrds,r.mean_comp,r.abs_diff_comp_minus_kmrds,r.rel_red_pct,r.win_clusters,
                   r.hl_median_diff,r.cliffs_delta_seq10,r.ci95_rel_lo,r.ci95_rel_hi])
        adj = holm(ps)
        close(ps,fam.p_wilcoxon_seq10)
        close(adj,fam.p_holm_m16)
        cats = ['NON_SIGNIFICANT' if p>.05 else ('KMRDS' if d>0 else 'COMPARATOR')+'_FAVORABLE_SIGNIFICANT' for p,d in zip(adj,effects)]
        assert cats==list(fam.outcome_category)
        counts[key] = [sum(c.startswith(k) for c in cats) for k in ('KMRDS','COMPARATOR','NON')]
    pd.DataFrame.from_dict(counts,orient='index',columns=['v1','comparator','ns']).to_csv(out/'STUDY2_RECHECK.csv')
    return counts

def references(out):
    f = read(K/'phase1c_reference_alignment_sensitivity.csv')
    def ranks(x):
        a = np.stack([x[['rmse_'+m+'_'+s for m in ('b0','b4m','k')]].values
                      for s in ('med','phys','phys_debias')],axis=1)
        assert np.isfinite(a).all() and (np.diff(np.sort(a),axis=2)>0).all()
        order = np.argsort(a,axis=2)
        changed = np.any(order != order[:,0:1],axis=(1,2))
        flip = np.ptp(np.sign(a[:,:,1]-a[:,:,2]),axis=1)>0
        return changed,flip
    assert len(f)==240 and not f.duplicated(['gap_id','channel']).any()
    f['order_changed'],f['K_B4_reversed'] = ranks(f)
    f.to_csv(out/'REFERENCE_ALIGNMENT_REASSESSMENT.csv',index=False)
    groups = f.groupby(['cohort','channel'])
    means = groups.mean(numeric_only=True)
    means['order_changed_aggregate'],means['K_B4_reversed_aggregate'] = ranks(means)
    means['gaps'] = groups.size()
    means.to_csv(out/'REFERENCE_AGGREGATES.csv')
    assert len(means)==6 and not means.order_changed_aggregate.any()
    assert (f.order_changed.sum(),f.K_B4_reversed.sum())==(96,80)

    nat = [read(G/'study1_real_dropouts.csv'),read(J/'phase5_natural_dropouts.csv'),
           read(K/'phase5_boreas_rt_natural_dropouts.csv')]
    routes = {row['sequence']:row['route'] for row in json.loads((D/'boreas_rt_sensor_inventory.json').read_text())}
    labels = []
    for stage,x,n in zip(['G','J','K'],nat,[33,47,12]):
        assert x.gap_id.nunique()==n
        for seq,s in x.groupby('sequence'):
            route = routes[seq]
            if 'route' in s:
                assert set(s.route)=={route}
            labels.append([stage,'Boreas-RT',seq,route,s.gap_id.nunique(),'acquisition gaps, six axes'])
    assert len(set(r[2] for r in labels))==15 and len(set(r[3] for r in labels))==5
    labels.append(['K','NavINST','Urban02 Day','Kingston',0,'5A1 and 5A2 share one recording, injections only'])
    pd.DataFrame(labels,columns='stage platform recording route gaps scope'.split()).to_csv(out/'REFERENCE_AND_COHORT_CLAIM_MAP.csv',index=False)
    nat[0] = pd.concat([nat[0],read(J/'phase4_matched_controls_study1.csv')])
    panels = []
    for label,d,method in zip(['G','J','K'],nat,['KMRDS_Proposed','KMRDS_Proposed',C]):
        w = d.pivot(index=['gap_id','channel'],columns='method',values='rmse_gap')
        if label=='K':
            close(w[C],w.KMRDS_v1)
        a = w[[B0,G4,method]].copy()
        assert not a.isna().any().any()
        a.columns = ['linear','matched_gaussian','AB' if label=='K' else 'v1']
        panels.append(a.groupby('channel').mean())
    pd.concat(panels,keys=['G','J','K'],names=['stage','channel']).to_csv(out/'NATURAL_RMSE.csv')
    diagnostic = read(K/'phase7_diagnostic_regression_accessed.csv')
    diagnostic.groupby(['cohort','channel','scenario','method']).rmse_all.mean().to_csv(out/'ACCESSED_DIAGNOSTIC.csv')

def main(out):
    assert __debug__
    f = prospective(out)
    counts = study2(out)
    references(out)
    assert counts['BEST_MATCHED']==[5,6,5]
    print(len(f),counts)
if __name__=='__main__':
    main(L)
