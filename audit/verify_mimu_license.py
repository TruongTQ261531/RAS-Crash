from pathlib import Path
import hashlib,requests,concurrent.futures
base='https://raw.githubusercontent.com/hcarlsso/Self-Calibration-Inertial-Sensor-Arrays-BCD.jl/2f2a8b179882f05b2343e1be6e861af50d583b3d/'
folder='experimental_data/calibration/'
dest=Path('../array_inputs/board')
def download(key,filename,expected=None):
 p=dest/filename
 if not p.exists():
  r=requests.get(base+key,timeout=90);r.raise_for_status()
  if expected:assert hashlib.sha256(r.content).hexdigest()==expected
  p.write_bytes(r.content)
 if expected:assert hashlib.sha256(p.read_bytes()).hexdigest()==expected
 return p
if __name__=='__main__':
 dest.mkdir(exist_ok=True,parents=True)
 for key in ['LICENSE','README.md',folder+'IMU_positions.csv',folder+'REAME.md']:
  try:print(download(key,key.replace('/','_')),flush=True)
  except requests.HTTPError:raise
 def fetch(line):
  sha,name=line.split()
  print(download(folder+name[:-4]+'/measurements_static_and_dynamic.hdf',name,sha),flush=True)
 with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(fetch,open('manifests/board.sha256')))
