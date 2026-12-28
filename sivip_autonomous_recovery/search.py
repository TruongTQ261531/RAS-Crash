import json,urllib.request,urllib.parse,concurrent.futures
from pathlib import Path
p=Path('/workspace/scratch/lit')
queries=['accelerometer arrays self calibration unknown positions inertial sensors','gyro-free inertial sensor array placement permutation calibration correspondence','sensor permutation recovery unlabeled sensing sensor array geometry matching','MAGF-ID gyro-free angular velocity accelerometer array','accelerometers identification placement rigid body array misalignment angular velocity least squares','gyroscope-free accelerometer angular velocity smoothing factor graph inertial arrays']
def search(pair):
 i,q=pair
 for key,url in [('cross','https://api.crossref.org/works?rows=12&query.bibliographic='),('alex','https://api.openalex.org/works?per_page=10&search=')]:
  try:
   with urllib.request.urlopen(url+urllib.parse.quote(q),timeout=25) as f:b=f.read()
   (p/f'{key}{i}.json').write_bytes(b)
   j=json.loads(b)
   for a in j['message']['items'] if key=='cross' else j['results']:print(i,key,a.get('DOI',a.get('doi')),a.get('title'))
  except Exception as e: print(i,key,str(e))
with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(search,enumerate(queries)))
