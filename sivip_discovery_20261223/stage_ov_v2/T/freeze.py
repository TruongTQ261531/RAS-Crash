"""One-time internal seal. Refuse to reseal."""
import csv,datetime,hashlib,json
from pathlib import Path
files=sorted({p for pat in ['Q/*.py','R/**/*.py','S/*.py','T/*.py','S/FROZEN_V2_CANDIDATE/*.json','S/EXTENDED_FAULT_PROTOCOL.json','O/headers.json','T/FROZEN_V2_PROTOCOL.json','requirements.txt','environment.txt'] for p in Path('.').glob(pat)})
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=Path('T/FROZEN_DEPENDENCY_MANIFEST.csv')
with manifest.open('x') as f:
 w=csv.writer(f);w.writerow(['path','bytes','sha256'])
 for p in files:w.writerow([p,p.stat().st_size,h(p)])
Path('T/internal_seal.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.UTC).isoformat(),sha256=h(manifest),independent_timestamp=False),indent=2))
