from more import *
import xml.etree.ElementTree as ET
source={}
for k,v in dois.items():
    if k in ['beck']:continue
    d=json.load(open(c/k))['message']
    title=re.sub('<[^>]+>','',d['title'][0]).replace('&',' ')
    source['lookup_'+k]='https://export.arxiv.org/api/query?search_query='+quote('ti:"'+title+'"')+'&max_results=3'
for p in c.glob('metadata*'):
    d=json.load(open(p))
    for r in d.get('locations',[]):
        url=r.get('pdf_url') or ''
        if 'arxiv.org/pdf/' in url:
            source['api'+url.split('/')[-1]]='https://export.arxiv.org/api/query?id_list='+url.split('/')[-1]+'&max_results=1'
for k in ['yang','schopp','de','distill','nie','carl','smimu','yangchen','lu','chang','beckreg','koka']:
    d=json.load(open(c/k))['message']
    source['doiorg_'+k]='https://doi.org/'+d['DOI']
collect(source,'sources8')
