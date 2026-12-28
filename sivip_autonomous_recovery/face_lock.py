from preflight import *
src=json.load(open('/workspace/scratch/stmeta/tree'))
look={a['path']:a for a in src['tree']}
seen={r['sha'] for a in json.load(open('inputs.json')).values() for r in a['files']}
forms=[('Car',2,'Bloom LM 1'),('Car',2,'MP LM 1'),('Car',3,'bloom square 1'),('ROSBOT',2,'sine fast 1'),('ROSBOT',3,'rectangle fast 2'),('ROSBOT',3,'sine medium 2')]
out={}
for j,(p,c,k) in enumerate(forms):
    paths=[]
    for i in IDs:
        a=look[f"Data/{p}_Exp/Conf_{c}/DOTs/{'Bottom' if i in IDs[:4] else 'Top'}/DOT {i} {k}.csv"]
        assert a['sha'] not in seen and a['size']>760000
        seen.add(a['sha']);paths.append(a)
    out['F'+str(j+1)]=dict(platform=p,c=c,scenario=k,files=paths)
with open('face_inputs.json','x') as f:json.dump(out,f,indent=1)
