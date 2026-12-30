"""Recheck metadata without storing third-party pages in the project."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
import csv, re, json, sys, time, requests, bibtexparser
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audit.verify_refs import norm
from bs4 import BeautifulSoup

def entries():
    bib=Path('manuscript/references.bib').read_text()
    raw=re.findall(r'(?m)^@\w+\{([^,]+),',bib)
    database=bibtexparser.loads(bib).entries
    bykey={e['ID']:e for e in database}
    assert len(database)==len(raw)==len(set(raw))==len(bykey)==45
    main=Path('manuscript/main.tex').read_text()
    cited=list(dict.fromkeys(k.strip() for group in re.findall(r'\\cite\{([^}]+)\}',main) for k in group.split(',')))
    assert set(cited)==set(bykey)
    dois=[e['doi'] for e in database if 'doi' in e]
    assert len({d.lower() for d in dois})==len(dois)==41
    assert all(d.isascii() and re.fullmatch(r'10\.\d+/[^\s]+',d) for d in dois)
    return [bykey[k] for k in cited]

def fetch(url):
    for tries in range(3):
        try:
            response=requests.get(url,timeout=24)
            response.raise_for_status()
            return response.content
        except requests.RequestException:
            if tries==2:raise
            time.sleep(4*(tries+1))

def audit(item):
    i,e=item
    k=e['ID']; d=e.get('doi',''); ar=e.get('eprint','')
    if k=='figshare':url='https://api.datacite.org/dois/'+d
    elif d:url='https://api.crossref.org/works/'+d
    elif ar:url='https://export.arxiv.org/api/query?id_list='+ar
    else:url=e['url']
    row=dict(number=i,key=k,id=d or ar or url,ascii=True,cited=True,source=url)
    try:
        body=fetch(url)
        row['sha256']=sha256(body).hexdigest()
        note=''
        if k=='figshare':
            m=json.loads(body)['data']['attributes']
            assert m['doi'].lower()==d.lower()
            title=m['titles'][0]['title']; first=m['creators'][0]['familyName']; year=m['publicationYear']
        elif d:
            m=json.loads(body)['message']
            assert m['DOI'].lower()==d.lower()
            title=m['title'][0]; first=m['author'][0]['family']; year=m['issued']['date-parts'][0][0]
            if k in ['lu','vaswani','smimu']:
                assert m['volume']==e['volume'] and m['page']==e['pages'].replace('--','-')
                note='issued '+str(m['issued']['date-parts'][0])+' print '+str(m.get('published-print',{}).get('date-parts','absent'))
                if k=='vaswani':assert year==2026
        elif ar:
            m=ET.fromstring(body).find('{*}entry')
            title=' '.join(m.findtext('{*}title').split())
            version=m.findtext('{*}id').split('/')[-1]
            assert version.split('v')[0]==ar
            names=[v.findtext('{*}name') for v in m.findall('{*}author')]
            assert list(map(norm,names))==list(map(norm,e['author'].split(' and ')))
            first=names[0].split()[-1]; year=m.findtext('{*}published')[:4]
            note=version+' updated '+m.findtext('{*}updated')[:10]+' | '+', '.join(names)
        else:
            soup=BeautifulSoup(body,'html.parser')
            title=soup.title.get_text(strip=True)
            first=e['author'].split(' and ')[0].split()[-1]
            year=e['year']
            assert norm(first) in norm(soup.get_text()) and year in soup.get_text()
        row.update(title=title,first=first,year=year,note=note)
        assert norm(title)==norm(e['title']) and norm(first) in norm(e['author'].split(' and ')[0]) and str(year)==e['year']
        row['status']='MATCH'
    except Exception as exc:
        row.update(status='REQUIRES_HUMAN_CHECK',error=type(exc).__name__+' '+str(exc)[:100])
    return row

def main():
    with ThreadPoolExecutor(3) as pool:rows=list(pool.map(audit,enumerate(entries(),1)))
    with open('audit/REF_45_AUDIT.csv','w') as f:
        w=csv.DictWriter(f,fieldnames='number key id ascii cited source sha256 title first year note status error'.split(),lineterminator='\n')
        w.writeheader();w.writerows(rows)
    print([(r['number'],r['key'],r.get('note'),r.get('error')) for r in rows if r.get('note') or r.get('error')])
    assert all(r['status']=='MATCH' for r in rows)
if __name__=='__main__':main()
