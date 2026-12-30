"""Resolve identifiers online. --cache reads local API receipts. Check metadata, not scientific claims."""
from pathlib import Path
import re,json,csv,html,sys,unicodedata
import bibtexparser,requests
from bs4 import BeautifulSoup
cache=Path('../array_inputs/refs')
def norm(t):
    t=re.sub(r'\\aa\b','a',t)
    return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',html.unescape(t)).lower())
def read(key,url):
    file=cache/key
    if '--cache' in sys.argv:return file.read_bytes()
    res=requests.get(url,timeout=50);res.raise_for_status()
    cache.mkdir(parents=True,exist_ok=True)
    file.write_bytes(res.content)
    return res.content
def verify(e):
    k=e['ID'];d=e.get('doi')
    if k=='figshare':
        url='https://api.datacite.org/dois/'+d
        m=json.loads(read('../datacite',url))['data']['attributes']
        assert m['doi'].lower()==d.lower()
        t=m['titles'][0]['title'];name=m['creators'][0]['familyName'];y=m['publicationYear']
    elif d:
        url='https://api.crossref.org/works/'+d
        m=json.loads(read(k+'.json',url))
        m=m.get('message',m)
        assert m['DOI'].lower()==d.lower()
        t=m['title'][0];name=m['author'][0]['family'];y=m['issued']['date-parts'][0][0]
    else:
        ar=e.get('eprint')
        url='https://arxiv.org/abs/'+ar if ar else e['url']
        page=BeautifulSoup(read(ar or {'icml':'pmlr','upca':'jmlr'}[k],url),'html.parser')
        t=re.sub(r'^\[.*?\] ','',page.title.get_text(strip=True))
        name=e['author'].split(' and ')[0].split()[-1]
        y=e['year']
        assert norm(name) in norm(page.get_text()) and y in page.get_text()
    ok=norm(e['title'])==norm(t) and norm(name) in norm(e['author'].split(' and ')[0]) and str(y)==e['year']
    return [k,d,url,t,name,y,'MATCH' if ok else 'CHECK']
if __name__=='__main__':
    entries=bibtexparser.load(open('manuscript/references.bib')).entries
    rows=[]
    for e in entries:
        try:r=verify(e)
        except Exception as error:r=[e['ID'],e.get('doi'),'','','','',type(error).__name__]
        if r[-1]!='MATCH':print(r)
        rows.append(r)
    with open('audit/REF_VERIFICATION.csv','w') as f:
        w=csv.writer(f);w.writerow(['key','doi','source','title','first_author','year','status']);w.writerows(rows)
    print(len(rows),sum(bool(r[1]) for r in rows))
    assert all(r[-1]=='MATCH' for r in rows)
    import xml.etree.ElementTree as ET
    crosswalk={'2509.09820':'vaswani','2502.12778':'toepl','2601.14872':'ota','2611.29186':'gong','2510.08161':'smimu','2606.17202':'gauge','2310.13452':'uav'}
    api='https://export.arxiv.org/api/query?id_list='+','.join(crosswalk)
    records=ET.fromstring(read('arapi',api))
    versions=[]
    for rec in records.findall('{*}entry'):
        v=rec.findtext('{*}id').split('/')[-1]
        key=crosswalk[v.split('v')[0]]
        title=' '.join(rec.findtext('{*}title').split())
        entry=next(e for e in entries if e['ID']==key)
        doi=rec.findtext('{*}doi','')
        if doi:assert doi.lower()==entry['doi'].lower()
        state='title match' if norm(entry['title'])==norm(title) else 'title differs; bibliographic relationship unconfirmed'
        assert norm(rec.findtext('{*}author/{*}name').split()[-1]) in norm(entry['author'])
        versions.append([key,v,title,doi,state])
    assert len(versions)==len(crosswalk)
    with open('audit/ARXIV_CROSSWALK.csv','w') as f:
        w=csv.writer(f);w.writerow(['key','version','title','api_doi','note']);w.writerows(sorted(versions))
