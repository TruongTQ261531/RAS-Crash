import json,sys
from experiments.fetch_magfid import root,folder,url
from experiments.lock import sha,check
from pathlib import Path
check()
p=Path('manifests/DATA_PROVENANCE.json')
files=[root/'MAGF_ID_code_Data.zip']+sorted(x for d in [folder,root/'board'] for x in d.rglob('*') if x.is_file())
obj=dict(magfid=dict(url=url,doi='10.6084/m9.figshare.26927089.v1',rights='CC BY 4.0 (DataCite v1)',credit='Yampolsky et al., Scientific Data 11, 1080 (2024)',changes='resampling, filtering and statistical reduction'),
 board=dict(revision='2f2a8b179882f05b2343e1be6e861af50d583b3d',rights='REQUIRES_HUMAN_LICENSE_CHECK'),
 files={str(f.relative_to(root)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in files})
if p.exists():assert json.loads(p.read_text())==obj
else:p.write_text(json.dumps(obj,indent=1))
print(len(files),'source files')
