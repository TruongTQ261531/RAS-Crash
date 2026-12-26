"""Reanalysis of already-accessed Stage K scores. No estimator selection or raw replay.
All 440 matched groups, fixed comparator list, two metrics separately. LOO windows
are a descriptive concentration check, NOT an independent resampling CI.
"""
from pathlib import Path
import csv,hashlib,json,math
from collections import defaultdict
from statistics import mean,median
BASE=Path(__file__).resolve().parents[1]
INPUT=BASE/'stage_k_scientific_strengthening/PROSPECTIVE_EVALUATION.csv'
OUT=Path(__file__).resolve().parent
CAND='KMRDS_Cand_AB'
COMPS=('B0_DMU_Linear','B2_Secondary_LP10','B4_Matched_VibLP_QGap','B4_Matched_SatMask','B5_Huber_MR_DualRTS','B6_StudentT_MR_DualRTS','B6_SatMask','B7_Matched_VibLP','MMCC_DualRTS_NoParity','MMCC_SatMask','KMRDS_v1_ConsistentTau','KMRDS_v1_ScenarioTau')

def evaluate():
    raw=INPUT.read_bytes(); data=list(csv.DictReader(raw.decode().splitlines())); G=defaultdict(dict)
    for r in data:
        k=tuple(r[x] for x in ['track','platform','sequence','win_id','channel','scenario'])
        assert r['method'] not in G[k]
        G[k][r['method']]=r
    assert len(data)==5720 and len(G)==440 and all(set(g)==set(COMPS+(CAND,)) for g in G.values())
    rows=[]; groups=defaultdict(list)
    for k,rs in G.items():
        track,platform,seq,win,ch,sc=k
        for metric in ['rmse_all','rmse_fault']:
            if not rs[CAND][metric]: continue
            a=float(rs[CAND][metric]); assert math.isfinite(a) and a>=0
            for comp in COMPS:
                assert rs[comp][metric]
                b=float(rs[comp][metric]);assert math.isfinite(b) and b>=0
                groups[(track,platform,seq,ch,sc,metric,comp)].append((a,b,win))
    for k,rs in sorted(groups.items()):
        a,b=map(list,zip(*[(a,b) for a,b,_ in rs])); n=len(a);ma,mb=mean(a),mean(b)
        assert mb>=0 and n>=2 and len(set(w for _,_,w in rs))==n
        gain=100*(1-ma/mb) if mb>0 else None
        loo_abs=[mean(a[:i]+a[i+1:])-mean(b[:i]+b[i+1:]) for i in range(n)]
        loo=[100*(1-mean(a[:i]+a[i+1:])/mean(b[:i]+b[i+1:])) for i in range(n) if mean(b[:i]+b[i+1:])>0]
        rows.append(dict(zip(('track','platform','sequence','axis','scenario','metric','comparator'),k),n=n,mean_AB=ma,mean_control=mb,relative_reduction_pct=gain,strict_wins=sum(x<y for x,y in zip(a,b)),ties=sum(x==y for x,y in zip(a,b)),losses=sum(x>y for x,y in zip(a,b)),median_paired_difference=median([x-y for x,y in zip(a,b)]),leave_one_window_min_pct=min(loo) if len(loo)==n else None,leave_one_window_max_pct=max(loo) if len(loo)==n else None,leave_one_window_min_AB_minus_control=min(loo_abs),leave_one_window_max_AB_minus_control=max(loo_abs),direction_robust='YES' if (min(loo_abs)>0 or max(loo_abs)<0) else 'NO'))
    with (OUT/'PRACTICAL_VALUE_ALL_COMPARISONS.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    # Diagnostic frontier, not an operational selection rule. F1 versus F5, same track/axis/metric/comparator, errors in identical units.
    frontier=[]
    means={(r['track'],r['axis'],r['scenario'].split('_')[0],r['metric'],r['comparator']):r for r in rows}
    for (t,ax,sc,m,c),r in means.items():
        if sc!='F1' or c not in ['B2_Secondary_LP10','B4_Matched_SatMask','B6_SatMask','MMCC_SatMask']:continue
        q=means[(t,ax,'F5',m,c)]
        d1=r['mean_AB']-r['mean_control'];d5=q['mean_AB']-q['mean_control']
        p=-d1/(d5-d1) if d5!=d1 else None
        # p is only interpolation of two historical scenario means, not estimated population prevalence.
        frontier.append(dict(track=t,axis=ax,metric=m,comp=c,AB_minus_control_F1=d1,AB_minus_control_F5=d5,zero_crossing_p=p if p is not None and 0<=p<=1 else '',interpretation='AB lower for both' if max(d1,d5)<0 else 'AB higher for both' if min(d1,d5)>0 else ('AB lower above p' if d5<d1 else 'AB lower below p')))
    with (OUT/'F1_F5_CONDITIONAL_TRADEOFF.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(frontier[0]));w.writeheader();w.writerows(frontier)
    summary={'input_sha256':hashlib.sha256(raw).hexdigest(),'rows':len(data),'matched_groups':len(G),'fixed_comparators':len(COMPS),'pairwise_cells_across_metrics':len(rows),'mixture_frontiers':len(frontier),'classification':'descriptive post-hoc score audit; all Stage K cohorts already exposed; no new raw data, p-values, causal claim or algorithm tuning','primary_examples':[r for r in rows if r['axis']=='wz' and r['scenario'].split('_')[0] in ('F5','F7','F8') and r['comparator']=='B2_Secondary_LP10']}
    (OUT/'PRACTICAL_VALUE_RECEIPT.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
if __name__=='__main__': evaluate()
