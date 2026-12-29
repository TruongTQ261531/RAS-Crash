from pathlib import Path
import json,re,subprocess,concurrent.futures,hashlib
orig=Path('../kmr_technical/manuscript')
cache=Path('audit/metadata')
def read(p):
    return {r.split('{')[1].split(',')[0]:dict(re.findall(r'(\w+)=\{(.*?)\}(?:, |\}$)',r)) for r in p.read_text().splitlines() if r.startswith('@')}
original=read(orig/'references.bib')
order=re.findall(r'^\\bibitem.*\]\{(.*?)\}',(orig/'main.bbl').read_text(),re.M)
assert len(order)==len(original)==30
def fetch(k):
    r=original[k]
    urls=['https://api.crossref.org/works/'+r['doi']] if 'doi' in r else [r['url']]
    if k=='upca':urls.insert(0,r['url'].replace('www.',''))
    if 'doi' in r and r['doi'].lower()!=r['doi']:urls.append(urls[0].lower())
    for url in urls:
        dest=cache/(k+('.json' if 'doi' in r else '.html'))
        v=subprocess.run(['curl','--connect-timeout','6','--max-time','16','-LsS','-w','%{http_code}','-o',str(dest),url],capture_output=True,text=True)
        if v.stdout=='200':break
    return k,dict(url=url,status=v.stdout,error=v.stderr,sha256=hashlib.sha256(dest.read_bytes()).hexdigest() if dest.exists() else '')
if __name__=='__main__':
    cache.mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(4) as pool: a=dict(pool.map(fetch,order))
    (cache/'index.json').write_text(json.dumps(a,indent=1))
    print({k:v['status'] for k,v in a.items()})
