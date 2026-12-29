"""Final checks of institutional links, policy, public article IDs and bibliographic metadata."""
from fetchmeta import get, quote
from pathlib import Path
import time,json
queries={
 'kth_1':'https://urn.kb.se/resolve?urn=urn:nbn:se:kth:diva-295268',
 'liu_1':'https://urn.kb.se/resolve?urn=urn:nbn:se:liu:diva-174644',
 'venue_final':'https://link.springer.com/journal/11760/submission-guidelines',
 'field_oa':'https://arxiv.org/pdf/1911.09556',
 'panquery':'https://export.arxiv.org/api/query?search_query='+quote('au:Pananjady AND ti:"permutation"')+'&max_results=5',
 'chen_exact':'https://api.crossref.org/journals/1530-437X/works?filter=from-pub-date:2021-01-01,until-pub-date:2021-12-31&query.author=Chen&query.title=Gyro-Free+Inertial&rows=25'}
log=[]
for name,url in queries.items():
    r=get((name,url))
    print(name,r[2],flush=True)
    log.append(r)
    if 'arxiv.org' in url:time.sleep(4)
Path('audit/sources10.json').write_text(json.dumps(log,indent=1))
