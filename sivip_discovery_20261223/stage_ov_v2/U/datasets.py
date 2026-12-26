import pandas as pd,numpy as np,json,re
from pathlib import Path
files=pd.read_csv('O/data/DATA_INPUTS.csv')
test=json.load(open('T/inputs.json'))
rows=[]
for e in json.load(open('O/data/inventory.json')):
 name=e['sequence'];g=files[files.url.str.contains(name)]
 part={p:v['sha256'] for p,v in test.items() if p.startswith(name)}
 assert g.empty or not part
 role='untouched at freeze, T consumed' if part else ('ineligible secondary missing' if not e.get('imu/aeva_imu.csv') else 'inventory only, unverified')
 if len(g):role='previously accessed '+','.join(g.stage.unique())
 rows.append(dict(dataset='Boreas-RT',version=name,platform='Boreas RT vehicle',route=e['route'],inventory_role=e['proposed_role'],use=role,primary='DMU41 ~200 Hz',secondary='Aeva ~100 Hz',calibration='T matrices, inherited -11 ms when usable',reference='pre-edit DMU' if part else 'historical Applanix / pre-edit if evaluated',local=bool(part),license='CC BY 4.0',url='https://boreas.s3.amazonaws.com/'+name+'/',digest=json.dumps(part or dict(zip(g.url,g.receipt_sha256)))))
for r in files[files.dataset!='Boreas-RT'].itertuples():
 nav='NavINST' in r.dataset
 rows.append(dict(dataset=r.dataset,version=r.url.split('/')[-1],platform='Kingston' if nav else r.dataset,route='Urban02' if nav else r.url.split('/')[-2],use='historical diagnostic',primary='Xsens 100 Hz or KVH 200 Hz' if nav else 'see G external dataset record',secondary='Livox ~201 Hz or Xsens' if nav else 'semi-synthetic',calibration='L audit' if nav else 'G',reference='aligned KVH / clean KVH' if nav else 'historical',local=False,license=r.license_as_recorded,url=r.url,digest=r.receipt_sha256))
rows.append(dict(dataset='NavINST',route='Urban03',use='ineligible, unknown rig, exposure not certified',local=False,url='https://doi.org/10.20383/103.01089'))
pd.DataFrame(rows).to_csv('S/DATASET_AND_EXPOSURE_REGISTRY.csv',index=False)
d=pd.concat([pd.read_csv(p) for p in Path('O/data').glob('*drop*csv')])
g=d.drop_duplicates(['sequence','gap_id']);print(len(g),g.sequence.nunique(),g.gap_ms.min(),g.gap_ms.max())
g[['sequence','gap_id','gap_ms']].to_csv('O/gaps.csv',index=False)
