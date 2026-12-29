from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
import json,hashlib,re,time
c=Path('audit/cache')
bib=Path('work/paper/sources.bib').read_text()
dois=dict(re.findall(r'@\w+\{([^,]+),.*?doi=\{([^}]+)',bib))
assert len(dois)==27
dois.update(dict(pan='10.1109/TIT.2017.2776217',slaw='10.1214/18-EJS1498',koka='10.1016/j.sigpro.2024.109579',distill='10.1109/LSP.2026.3674623',micro='10.3390/mi15030346',nie='10.1016/j.measurement.2025.119426',beck='10.1137/060653253'))
ids=['2303.01175v3','2506.09773v1','2410.00078v1','2504.03097','1509.06494','2506.00371','2510.08161','2606.17202v1','2403.15494v1']
queries=dict(peng='Peng Tsakiris 1580 1584 2020 unlabeled',toeplitz='toeplitz unlabeled sensing 2025',de='DE-FDI 9998 10014 IEEE sensors 2025',yang='Yang IJRR 2024 calibration inertial',chen21='Chen 2021 accelerometer arrays gyroscope free IEEE Sensors Journal',beck='Beck Eldar 606 625 matrix 2007')
sources={k:'https://api.crossref.org/works/'+v for k,v in dois.items()}
sources.update({'q_'+k:'https://api.crossref.org/works?query.bibliographic='+quote(v)+'&rows=4' for k,v in queries.items()})
sources.update(dict(springer='https://link.springer.com/journal/11760',submission='https://link.springer.com/journal/11760/submission-guidelines',figshare='https://api.figshare.com/v2/articles/26927089/versions/1',figdoi='https://api.datacite.org/dois/10.6084/m9.figshare.26927089.v1',magrepo='https://raw.githubusercontent.com/ansfl/MAGF-ID/4db09264c293d72406af65f0851509bd34dc2f2e/README.md',arxiv='https://export.arxiv.org/api/query?id_list='+','.join(ids),upca='https://www.jmlr.org/papers/v25/22-0816.html',openshoe='https://www.openshoe.org/'))
sources.update({'ax'+i:'https://arxiv.org/abs/'+i for i in ids})
sources.update({'pdf'+i:'https://arxiv.org/pdf/'+i for i in ids})
def get(item):
    k,url=item
    p=c/k
    if not p.exists():
        try:
            with urlopen(Request(url,headers={'User-Agent':'ScholarlyMetadataCheck/1.0'}),timeout=20) as h:
                b=h.read(15000000)
            p.write_bytes(b)
        except Exception as e:return [k,url,str(e)]
        time.sleep(.3)
    return [k,url,len(p.read_bytes()),hashlib.sha256(p.read_bytes()).hexdigest()]
if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        log=list(pool.map(get,sources.items()))
    Path('audit/source_receipts.json').write_text(json.dumps(log,indent=1))
    print([r[0] for r in log if len(r)<4])
