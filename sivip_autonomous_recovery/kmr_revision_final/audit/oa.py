from more import *
urls={}
for p in c.glob('info*'):
    for i,r in enumerate(json.load(open(p))['locations']):
        if r.get('pdf_url') and 'projecteuclid' not in r['pdf_url']:urls['open'+p.name[4:]+str(i)]=r['pdf_url']
for k in ['chen','pan','distill','nie','schopp','unc','lu','chang','beckreg','field','tan','vib','mmv','diverse','local','unlab','carl','naa','de','yangchen','smimu','skog','mag']:
    d=json.load(open(c/k))['message']
    urls['metadata'+k]='https://api.openalex.org/works/https://doi.org/'+d['DOI']
for k in ids: urls['api'+k]='https://export.arxiv.org/api/query?id_list='+k+'&max_results=1'
collect(urls,'sources7')
