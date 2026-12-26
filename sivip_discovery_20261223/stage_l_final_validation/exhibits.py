"""Render manuscript numbers by an independent CSV / math.fsum path."""
import csv, math
from collections import defaultdict
from audit import K,J,G,L,tracks,C,S,B,M,U,G4,B0

def rows(p):
    with p.open() as f:
        yield from csv.DictReader(f)

def avg(x):
    return math.fsum(x)/len(x)

def render(dst):
    vals=defaultdict(list)
    pairs=defaultdict(dict)
    for r in rows(K/'PROSPECTIVE_EVALUATION.csv'):
        key=tracks[r['track']],r['channel'],r['scenario'][:2]
        m=r['method']
        v=float(r['rmse_all'])
        vals[key,m].append(v)
        pairs[key,r['win_id']][m]=v
    summary={(tracks[r['track']],r['channel'],r['scenario'][:2]):r for r in rows(L/'FINAL_MATCHED_BASELINE_SUMMARY.csv')}
    def line(cells):
        return ' & '.join(cells)+r' \\'+'\n'
    rmse,fig='',''
    for i,(axis,sc) in enumerate([('wz','F7'),('ay','F4')]):
        for j,tr in enumerate(['5A1','5A2','5B2']):
            k=tr,axis,sc
            x=sorted(p[C]/p[S] for (cell,w),p in pairs.items() if cell==k)
            assert len(x)==(8 if j==2 else 12)
            y=5-3*i-j
            fig+=rf'\node[left] at (0,{y}) {{{tr}}};'+'\n'
            for h,v in enumerate(x):
                fig+=rf'\fill[{"navy" if i==0 else "rust"}] ({v:.8f},{y+.055*(h-(len(x)-1)/2):.3f}) circle (1.25pt);'+'\n'
    for tr in ['5A1','5A2','5B2']:
        for axis in ['wz','ay']:
            for sc in (['F1','F5','F7','F8'] if axis=='wz' else ['F1','F4','F5','F8']):
                k=tr,axis,sc
                cells=[tr,axis,sc]
                for m in [B0,'B2_Secondary_LP10','B7_Matched_VibLP',B,U,M,S,C]:
                    a=avg(vals[k,m])
                    assert math.isclose(float(summary[k][m]),a,abs_tol=1e-12)
                    cells.append(format(a,'.6f' if axis=='wz' else '.5f'))
                rmse+=line(cells)
            rmse+='\\addlinespace[2pt]\n'
    gaps=defaultdict(list)
    for label,path in [('G',G/'study1_real_dropouts.csv'),('G',J/'phase4_matched_controls_study1.csv'),
                       ('J',J/'phase5_natural_dropouts.csv'),('K',K/'phase5_boreas_rt_natural_dropouts.csv')]:
        for r in rows(path):
            gaps[label,r['channel'],r['method']].append(float(r['rmse_gap']))
    nat=''
    for r in rows(L/'NATURAL_RMSE.csv'):
        s,ch=r['stage'],r['channel']
        if ch not in ['wz','ay']:continue
        cell=[s,ch]
        for col,m in [('linear',B0),('matched_gaussian',G4),('AB',C) if s=='K' else ('v1','KMRDS_Proposed')]:
            a=avg(gaps[s,ch,m])
            assert math.isclose(float(r[col]),a,abs_tol=1e-12)
            cell.append(format(a,'.6f' if ch=='wz' else '.5f'))
        nat+=line(cell)
    hist=''
    names=['Expanded minimum','Original minimum','Gaussian (matched)','Huber','Student-$t$','Switch (matched)','Mixture']
    for name,r in zip(names,rows(L/'STUDY2_RECHECK.csv'),strict=True):
        block=[x for x in rows(K/'STATISTICAL_REASSESSMENT.csv') if x['comparator_rule']==r['']]
        a=sum(float(x['p_holm_m16'])<=.05 and float(x['mean_kmrds'])<float(x['mean_comp']) for x in block)
        b=sum(float(x['p_holm_m16'])<=.05 for x in block)-a
        assert [a,b,16-a-b]==[int(r[x]) for x in ['v1','comparator','ns']]
        hist+=line([name,str(a),str(b),str(16-a-b)])
    for name,body in [('injection',rmse),('natural',nat),('historical',hist),('points',fig)]:
        (dst/(name+'.tex')).write_text(body)

if __name__=='__main__':
    render(L/'manuscript')
