"""Read stored decisions only. CSV truth -2 means any released decision is wrong."""
from pathlib import Path
from fractions import Fraction
import json, gzip,csv,collections,hashlib
root=Path(__file__).resolve().parents[1]
src=root.parent/'kmr_technical'
def read(name):
    p=src/'results'/name
    manifest={k:h for h,k in (s.split('  ',1) for s in (src/'SHA256SUMS').read_text().splitlines())}
    assert hashlib.sha256(p.read_bytes()).hexdigest()==manifest['results/'+name]
    with (gzip.open if name.endswith('.gz') else open)(p,'rt') as f:return list(csv.DictReader(f))
def count(data,models):
    return [sum(int(d[m])>=0 and int(d[m])!=int(d['truth']) for d in data) for m in models]
def check():
    raw=read('stress.csv.gz')
    models=['Gated_B2','M1','Dual']
    assert len(raw)==len({tuple(r[k] for k in ('mode','tilt','deg','sd','mm','perm')) for r in raw})==9072
    assert all((int(r['truth'])==int(r['perm']) if r['tilt']=='rolling' else int(r['truth'])==-2) for r in raw)
    rows=[]
    for key,lab in zip(('level','held','rolling'),('Level','Held tilt','Continuous pitch')):
        sub=[r for r in raw if r['tilt']==key]
        assert len(sub)==3024
        rows.append([lab,*count(sub,models)])
    rows.append(['Total',*count(raw,models)])
    assert [r[1:] for r in rows]==[[49,2,2],[60,11,15],[145,62,71],[254,75,88]]
    fresh=read('fresh.csv.gz')
    assert len(fresh)==16200
    before=count(fresh,['B2_pre','M1_pre'])
    assert before==[114,7] and count(fresh,models)==[1,0,0]
    a,b,c=rows[-1][1:]
    ratios=[Fraction(a,b),Fraction(a,c),Fraction(*before)]
    assert ratios==[Fraction(254,75),Fraction(127,44),Fraction(114,7)]
    joint=collections.defaultdict(list)
    for r in read('joint.csv'):joint[r['key']].append(r)
    assert len(joint)==28 and all(len(v)==4 and {int(r['truth']) for r in v}=={0,7,17,22} for v in joint.values())
    wins=[sum(all(int(r[m])==int(r['truth']) for r in v) for v in joint.values()) for m in models]
    assert wins==[0,28,28] and all(int(r['Gated_B2'])==-1 and float(r['b_ratio'])==1 for v in joint.values() for r in v)
    return dict(models=models,rows=rows,ratios=list(map(str,ratios)),pre_veto=before,joint=wins)
def render(d):
    lines=[' & '.join(map(str,r))+r' \\' for r in d['rows']]
    return '\n'.join(lines)+'\n'
if __name__=='__main__':
    d=check()
    print(d)
    (root/'audit/stress_receipt.json').write_text(json.dumps(d,indent=2))
    (root/'supplement/tilt.tex').write_text(render(d))
