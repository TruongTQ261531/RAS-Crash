"""Metadata only. Freeze before any new payload retrieval."""
from pathlib import Path
import json
root=Path('/workspace/scratch/stmeta')
tree=json.load(open(root/'tree'))
assert tree['sha']=='4db09264c293d72406af65f0851509bd34dc2f2e' and not tree['truncated']
assert json.load(open(root/'dc'))['data']['attributes']['rightsList'][0]['rightsIdentifier']=='cc-by-4.0'
lookup={f['path']:f for f in tree['tree']}
old={f['sha'] for file in ['inputs','face_inputs'] for d in json.load(open('../'+file+'.json')).values() for f in d['files']}
assert len(old)==246
plan={}
for plat,names in [('Table',['Fast 10 2 1','Fast 2 10 1','Fast 13 5 1','Fast 5 13 1','Slow 2 10 1','Free 10 13 1','Constant 13 13 1','Constant 5 5 1']),('Car',['Bloom LM 1','MP Square 1']),('ROSBOT',['circle fast 1','rectangle fast 1','sine fast 1','circle medium 1'])]:
    for j,name in enumerate(names):
        key=plat[0]+('T' if plat=='Table' else 'N')+str(j)
        c='MC1' if plat=='Table' else '1'
        base=f'Data/{plat}_Exp/Conf_{c}/'
        files=[]
        for i in [9,10,11,15,5,7,8,12,6,'MRU']:
            if i=='MRU':
                sub='MEMSense3025/MEMSense 3025' if c=='MC1' else 'MRU/MRU measurs'
            else:
                level='Ceiling' if i==6 else ('Bottom' if i>=9 and i!=12 else 'Top')
                sub=f'DOTs/{level}/DOT {i}'
            f=lookup[base+sub+' '+name+'.csv']
            assert f['sha'] not in old
            old.add(f['sha'])
            files.append(dict(id=str(i),key=f['path'],size=f['size'],sha=f['sha']))
        plan[key]=dict(conf=c,scenario=name,files=files)
size=sum(f['size'] for v in plan.values() for f in v['files'])
print(len(plan),size)
assert size<600000000
with open('extended.json','x') as h:json.dump(dict(commit=tree['sha'],bytes=size,records=plan),h,indent=2)
