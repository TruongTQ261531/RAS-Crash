import json,re,sys
from multiprocessing import get_context
from pathlib import Path
import pandas as pd
from experiments.fetch_magfid import folder
from experiments.run_magfid_full115 import evaluate
from experiments.lock import check
def inventory():
    exposed={v.lower():k for k,v in json.load(open('manifests/exposed.json')).items()}
    groups={}
    for path in sorted(folder.rglob('*.csv')):
        m=re.search(r'(Data/(Car|ROSBOT|Table)_Exp/Conf_(MC1|[123]))/DOTs/[^/]+/DOT (\d+) (.+)\.csv$',str(path),re.I)
        if not m:continue
        platform={'car':'Car','rosbot':'Robot','table':'Turntable'}[m[2].lower()]
        config='MC1' if m[3]=='MC1' else 'C'+m[3]
        scenario=m[5].strip().lower()
        files=groups.setdefault((platform,config,scenario),{})
        assert int(m[4]) not in files
        files[int(m[4])]=path
    for n,((platform,config,scenario),files) in enumerate(sorted(groups.items())):
        alias=exposed.get('data/'+str(files.get(9,'')).split('/Data/')[-1].lower())
        yield dict(key=alias or f'R{n+100}',platform=platform,config=config,scenario=scenario,exposed=int(bool(alias))),files
def score(job):
    info,files=job
    try:rows,stats=evaluate(files,info['config'])
    except (ValueError,pd.errors.ParserError) as e:return dict(**info,reason=str(e)),[]
    return dict(**info,reason='included',**stats),[dict(**info,**stats,**row) for row in rows]
def run():
    check()
    jobs=list(inventory())
    print(len(jobs),flush=True)
    assert len(jobs)>=115
    cons=[];scores=[]
    with get_context("fork").Pool(3,maxtasksperchild=1) as pool:
        for meta,rows in pool.imap(score,jobs):
            cons.append(meta);scores.extend(rows)
            print(meta['key'],meta['reason'],flush=True)
            pd.DataFrame(cons).to_csv('results/consort.csv',index=False)
            pd.DataFrame(scores).to_csv('results/mag.csv',index=False)
