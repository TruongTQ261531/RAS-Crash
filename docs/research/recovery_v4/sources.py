"""Fingerprint public documentation only. No dataset archives."""
from pathlib import Path
import json,hashlib,sys
from urllib.request import urlopen
links={**{'deepaccident.github.io_'+p+'.html':'https://deepaccident.github.io/'+p+'.html' for p in ('data','download','index')},
       **{'www.carlanomaly.de_'+p+'_':'https://www.carlanomaly.de/'+p+'/' for p in ('format','download','dataset')},
       'catalog.html':'https://data.carlanomaly.de/v1/','casum.txt':'https://data.carlanomaly.de/v1/SHA256SUMS.txt',
       **{p:'https://huggingface.co/datasets/nadayusc/carla-rerun-scenarios/raw/main/'+p for p in ('catalog.jsonl','FORMAT.md')}}
if __name__=='__main__':
    out={}
    for key,url in links.items():
        data=(Path(sys.argv[1])/key).read_bytes() if len(sys.argv)>1 else urlopen(url,timeout=45).read(500000)
        assert 0<len(data)<500000
        out[key]=dict(source=url,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
        if key=='catalog.jsonl':out[key]['collision_records']={d['id']:d['events']['collision'] for d in map(json.loads,data.splitlines())}
    print(json.dumps(out,indent=2))
