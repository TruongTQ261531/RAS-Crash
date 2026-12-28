from preflight import *
from urllib.parse import quote
p=Path('/workspace/scratch/stmeta')
tree=json.loads((p/'tree').read_bytes())
assert tree['sha']=='4db09264c293d72406af65f0851509bd34dc2f2e' and not tree['truncated']
dc=json.loads((p/'dc').read_bytes())['data']['attributes']
assert dc['rightsList'][0]['rightsIdentifier']=='cc-by-4.0'
lookup={m['path']:m for m in tree['tree']}
out={}
def record(name,role,c,scenario):
    root=f"Data/{'Car' if name[0]=='C' else 'ROSBOT'}_Exp/Conf_{c}/"
    parts=[]
    for i in IDs+['MRU']:
        key=root+('MRU/MRU measurs' if i=='MRU' else f"DOTs/{'Bottom' if i in IDs[:4] else 'Top'}/DOT {i}")+' '+scenario+'.csv'
        if key not in lookup:print('missing',key);return
        row=lookup[key]
        parts.append(dict(id=str(i),key=key,size=row['size'],sha=row['sha']))
    out[name]=dict(role=role,conf=c,scenario=scenario,files=parts)
record('C0','legacy',2,'bloom square 2')
record('R0','legacy',3,'sine fast 2')
record('C1','dev',3,'Bloom LM 1')
record('R1','dev',2,'circle medium 1')
for j,(car,rob) in enumerate([('MP square 1','rectangle fast 1'),('MP LM 2','rectangle slow 2'),('Bloom to MP 1','sine medium 1'),('MP to Bloom 2','sine slow 2'),('Bloom Double LM 1','circle fast 2'),('MP square 2','rectangle medium 2')]):
    record('CH'+str(j),'confirm',3 if j==4 else 2+j%2,car)
    record('RH'+str(j),'confirm',3-j%2,rob)
for j,(car,rob) in enumerate([('MP LM 1','rectangle fast 2'),('Bloom to MP 2','circle slow 2'),('MP to Bloom 1','sine slow 1')]):
    record('CB'+str(j),'reserve',3,car)
    record('RB'+str(j),'reserve',2+j%2,rob)
print({role:sum(f['size'] for a in out.values() if a['role']==role for f in a['files']) for role in ('legacy','dev','confirm','reserve')})
print(list(out))
assert len(out)==22
assert len({f['sha'] for a in out.values() for f in a['files']})==9*len(out)
with open('inputs.json','x') as f:json.dump(out,f,indent=2)
