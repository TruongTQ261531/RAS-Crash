from pathlib import Path
import json,urllib.request,urllib.parse,concurrent.futures
d=Path('/workspace/scratch/lit')
def get(pair):
    k,url=pair
    try:
        if not (d/k).exists():
            with urllib.request.urlopen(url,timeout=25) as f:b=f.read()
            (d/k).write_bytes(b)
        print(k,(d/k).stat().st_size)
    except Exception as e:print(k,e)
urls={'guide1':'https://www.springer.com/journal/11760/submission-guidelines','guide2':'https://link.springer.com/journal/11760/submission-guidelines/','guide3':'https://link.springer.com/journal/11760','guide4':'https://link.springer.com/journal/11760/submission-guidelines?via=journal','guide5':'https://link.springer.com/journal/11760/aims-and-scope'}
for i,title in enumerate(['Inertial Sensor Arrays Maximum Likelihood and Cramer Rao Bound','Angular velocity estimation using non-coplanar accelerometer arrays','Self Calibration of Inertial Sensor Arrays Carlsson','Inertial Navigation Using an Inertial Sensor Array Carlsson','unlabeled sensing random linear measurements','Gyroscope-Free Inertial Measurement Units Accelerometer array nine accelerometers','gyroscope free measurement of angular velocity angular acceleration accelerometer rigid body']):
    urls[f'ref{i}']='https://api.crossref.org/works?rows=6&query.title='+urllib.parse.quote(title)
    urls[f'oa{i}']='https://api.openalex.org/works?per_page=6&search='+urllib.parse.quote(title)
with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(get,urls.items()))
