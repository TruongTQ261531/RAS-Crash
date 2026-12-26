import concurrent.futures,urllib.request as u,urllib.parse as p,json,re,datetime as dt
from pathlib import Path
doi=re.findall('DOI: (10\\.\\S+)',Path('prompt').read_text())[:8] if Path('prompt').exists() else ['10.1109/RCAE53607.2021.9638917','10.1109/JSEN.2024.3425589','10.1109/TAC.2020.2997315','10.1016/j.sigpro.2021.108215','10.1109/JSEN.2025.3536806','10.3390/s140508167','10.1080/02664763.2020.1810645','10.3389/fams.2022.836349']
urls=[base+d for d in doi for base in ['https://doi.org/','https://api.openalex.org/works/https://doi.org/','https://api.crossref.org/works/']]
urls+=['https://link.springer.com/journal/11760'+x for x in ('','/submission-guidelines','/aims-and-scope','/how-to-publish')]+['https://www.springernature.com/gp/editorial-policies/artificial-intelligence--ai-/25428500','https://www.scimagojr.com/journalsearch.php?q=6200180165&tip=sid','https://www.frdr-dfdr.ca/repo/dataset/8f8b4d74-3264-4e7d-b851-8a7b4e804cf8','https://navinst.github.io/platform','https://arxiv.org/html/2502.13863','https://pmc.ncbi.nlm.nih.gov/articles/PMC9196092/','https://www.mdpi.com/1424-8220/14/5/8167','https://www.frontiersin.org/journals/applied-mathematics-and-statistics/articles/10.3389/fams.2022.836349/full']
urls+=['https://api.openalex.org/works?per_page=5&search='+p.quote(q) for q in ['asymmetric dual IMU identifiability observability','asynchronous multirate fusion robust smoothing Student t correntropy','Tobit censoring robust outlier smoothing','IMM Bayesian switching state space changepoint','mixture of experts selective risk learning defer ensemble algorithm selection','sensor fault accommodation uncertainty','Signal Image and Video Processing inertial restoration 2026']]
def probe(x):
 try:
  with u.urlopen(x,timeout=8) as f:
   b=f.read(16384); return [x,f.status,len(b),b[:70].decode(errors='replace')]
 except Exception as e:return [x,str(e),0]
with concurrent.futures.ThreadPoolExecutor(5) as t:
 data=list(t.map(probe,urls))
Path('O/SOURCE_VERIFICATION_LOG.json').write_text(json.dumps(dict(utc=dt.datetime.now(dt.UTC).isoformat(),probes=data),indent=2))
print([r for r in data if r[2]])
