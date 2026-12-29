from metadata import *
import csv,unicodedata,html
def norm(s):
    s=s.replace(r"\'{e}",'e').replace(r"\'{i}",'i').replace(r'\"{a}','a').replace(r'\"{o}','o').replace(r'\aa','a')
    return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',html.unescape(s)).lower())
def verify():
    final=read(Path('manuscript/references.bib'))
    ledger=json.loads((cache/'index.json').read_text())
    rows=[]
    for i,k in enumerate(order,1):
        old=original[k]; b=final[k]; ref=ledger[k]
        doi=b.get('doi','')
        note=[f'[{i}]',ref['url']]
        p=cache/(k+('.json' if doi else '.html'))
        assert hashlib.sha256(p.read_bytes()).hexdigest()==ref['sha256']
        assert ref['status']=='200', (k,'NETWORK_UNVERIFIED_CHECK_MANUALLY')
        if doi:
            assert re.fullmatch(r'10\.\d+/[\w./-]+',doi,re.ASCII)
            d=json.loads(p.read_text())['message']
            assert d['DOI'].lower()==doi.lower()
            title=d['title'][0]
            authors=[a['family']+', '+a['given'] for a in d['author']]
            year=str(d['published']['date-parts'][0][0])
        else:
            def met(tag):
                return re.findall('name="citation_'+tag+'" content="([^"]+)"',p.read_text())
            title=met('title')[0];authors=met('author');year=met('publication_date')[0][:4]
            assert not met('doi') and b['url']==ref['url']
            note.append('Publisher metadata, no DOI supplied. Confirmed URL.')
        m=(norm(b['title'])==norm(title),[norm(s) for s in b['author'].split(' and ')]==[norm(s) for s in authors],b['year']==year)
        if k in ('skog','unc','carl','koka','cross'):note.append('Ordered names checked after folding accents. Diacritics retained or restored per author brief.')
        if k in ('toepl','cross'):note.append('Crossref repeats conference year. Venue shortened, year retained separately.')
        if k in ('mag','smimu'):note.append('Original DOI already complete and ASCII. Verify PDF link and visible text.')
        if ref.get('retry_after'):note.append('Successful retry after HTTP 429.')
        rows.append([k,*m,old.get('doi',''),doi,ref['status'],' '.join(note)])
        assert all(m),(k,m,b['author'],authors)
    return [['key','title_match','author_match','year_match','doi_raw','doi_fixed','http_status','notes'],*rows]
if __name__=='__main__':
    rows=verify()
    with open('audit/REF_30_AUDIT.csv','w') as f:csv.writer(f).writerows(rows)
    print(len(rows)-1,'matched')
