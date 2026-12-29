from more import *
s={}
for k in list(dois)[:27]+['yang','de','detect','peng','cross','tune','liang','gauge','micro','hoff','yangchen','distill','slaw','pan','koka','nie','beckreg','spectral','toepl']:
    d=json.load(open(c/k))['message']
    p=c/('lookup_'+k)
    if p.is_file() and b'<entry>' in p.read_bytes():continue
    s['bytitle_'+k]='https://export.arxiv.org/api/query?search_query='+quote('ti:"'+d['title'][0]+'"')+'&start=0&max_results=2'
for k in ['mmv','unlab','naa','diverse','field','local','unc','vib']:
    d=json.load(open(c/('metadata'+k)))
    for r in d['locations']:
        if r.get('pdf_url'):s['primary_'+k]=r['pdf_url'];break
collect(s,'sources9')
