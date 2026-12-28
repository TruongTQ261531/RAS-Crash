from pathlib import Path
import urllib.request,urllib.parse,json,concurrent.futures
d=Path('/workspace/scratch/lit')
queries={'mag':'https://api.openalex.org/works/https://doi.org/10.1038/s41597-024-03917-6',
'cal':'https://api.openalex.org/works/https://doi.org/10.1109/TIM.2016.2549758','sivip':'https://link.springer.com/journal/11760/submission-guidelines','skog':'https://arxiv.org/pdf/2201.11983'}
def read(kv):
 k,url=kv
 try:
  with urllib.request.urlopen(url,timeout=18) as h:b=h.read()
  (d/k).write_bytes(b)
  print(k,len(b))
  if k=='mag':
   j=json.loads(b)
   read(('citing','https://api.openalex.org/works?filter=cites:'+j['id'].split('/')[-1]+'&per_page=100'))
  if k=='citing':
   for a in json.loads(b)['results']:print(a['doi'],a['title'])
 except Exception as e:print(k,e)
with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(read,queries.items()))
