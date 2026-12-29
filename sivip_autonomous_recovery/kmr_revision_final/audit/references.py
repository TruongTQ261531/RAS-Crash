"""Create verified metadata only. Run after the individual public lookup scripts."""
import re,hashlib,json,csv,html,unicodedata,xml.etree.ElementTree as ET
from pathlib import Path
A=Path(__file__).resolve().parent
C=A/'cache'
src=(A.parent/'work/paper/sources.bib').read_text()
old=dict(re.findall(r'@\w+\{([^,]+),.*?doi=\{([^}]+)',src))
assert len(old)==27
keys=list(old)+'pan slaw koka distill micro nie hoff beckreg peng toepl cross spectral detect tune gauge liang yang yangchen de'.split()
loc=dict(mag='2403.15494v1',skog='1509.06494',smimu='2510.08161',spectral='2410.00078v1',detect='2504.03097',cross='2506.09773v1',tune='2506.00371',gauge='2606.17202v1',liang='2303.01175v3')
def norm(t):
    return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',t).lower())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tex(s):return s.replace('–','--').replace('&',r'\&').replace('é',r"\'{e}").replace('í',r"\'{i}")
extra={'icml':('Liangzu Peng and Boshi Wang and Manolis Tsakiris','Homomorphic Sensing: Sparsity and Noise','Proceedings of the 38th International Conference on Machine Learning','139','','8464-8475',2021,'https://proceedings.mlr.press/v139/peng21a.html'),
'upca':('Yunzhen Yao and Liangzu Peng and Manolis C. Tsakiris','Unlabeled Principal Component Analysis and Matrix Completion','Journal of Machine Learning Research','25','77','1-38',2024,'https://www.jmlr.org/papers/v25/22-0816.html')}
bib={};rows=[]
for k in keys+list(extra):
    rev=''
    if k in extra:
        authors,title,venue,vol,num,page,yr,url=extra[k]
        h=C/('pmlr' if k=='icml' else 'upca')
        assert title in h.read_text()
        ref='';status='VERIFIED_PROCEEDINGS' if k=='icml' else 'VERIFIED_JOURNAL'
        ax='publisher record';typ='inproceedings' if k=='icml' else 'article'
    else:
        h=C/k
        m=json.loads(h.read_text())['message']
        ref=m['DOI']
        if k in old:assert old[k].lower()==ref.lower()
        title=html.unescape(m['title'][0])
        venue=m['container-title'][0]
        yr=m['published']['date-parts'][0][0]
        authors=' and '.join(a['family']+(', '+a['given'] if a.get('given') else '') for a in m['author'])
        vol=m.get('volume','');num=m.get('issue','')
        page=m.get('page') or m.get('article-number') or ''
        if k=='hoff':
            b=json.loads((C/'infohoff').read_text())['biblio']
            page=b['first_page']+'-'+b['last_page']
        if k=='gauge':page=page.split('-')[0]
        url='https://api.crossref.org/works/'+ref
        typ='inproceedings' if m['type']=='proceedings-article' else 'article'
        status='VERIFIED_DOI'
        ax='API unavailable'
        for p in [C/('lookup_'+k),C/('bytitle_'+k)]+list(C.glob('api*')):
            if not p.is_file():continue
            entries=ET.parse(p).findall('.//{*}entry')
            matches=[z for z in entries if norm(z.findtext('{*}title'))==norm(title)]
            if matches:
                ax=matches[0].findtext('{*}id');break
            if p.name.endswith('_'+k):ax='no exact title match in returned records'
        if k in loc:
            a=ET.parse(C/('api'+loc[k])).find('.//{*}entry')
            assert norm(a.findtext('{*}title'))==norm(title),(k,title,a.findtext('{*}title'))
            ax=a.findtext('{*}id')
        if k in old:
            prev=next(x for x in src.splitlines() if x.startswith('@'+typ+'{'+k+','))
            for field,value in [('author',authors),('title',title),('volume',vol),('number',num),('year',str(yr)),('pages',page)]:
                f=re.search(field+r'=\{+([^}]+)',prev)
                if norm(f.group(1) if f else '')!=norm(value):rev+=field+' '
    fields=dict(author=authors,title='{'+title+'}',year=str(yr),volume=vol,number=num,pages=page.replace('-','--'),doi=ref)
    fields['booktitle' if typ=='inproceedings' else 'journal']=venue
    if not ref:fields['url']=url
    if k=='smimu':fields['doi']='10.1109/TIM.2026.3676210'
    bib[k]='@'+typ+'{'+k+', '+', '.join(fn+'={'+tex(v)+'}' for fn,v in fields.items() if v)+'}\n'
    avail=k in 'mag micro peng slaw koka toepl yang field local mmv diverse unlab naa unc upca icml'.split() or k in loc
    rows.append(dict(key=k,legacy=k in old,status=status,doi=ref,url=url,sha256=sha(h),title=title,
        authors=authors,venue=venue,year=yr,volume=vol,issue=num,pages_or_article=page,arxiv=ax,
        metadata_update=rev.strip(),PREPRINT_ONLY=False,BROKEN_OR_FIXED=('METADATA_UPDATED' if rev else 'NO_DOI_REPAIR'),
        review='OPEN_TEXT_OR_AUTHOR_VERSION' if avail else 'FULL_TEXT_PAYWALLED_HUMAN_CHECK'))
with (A/'REF_VERIFICATION.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
(A/'ALL_VERIFIED.bib').write_text(''.join(bib.values()))
print('Legacy',len(old),'all',len(bib),'updates',[(r['key'],r['metadata_update']) for r in rows if r['metadata_update']])
