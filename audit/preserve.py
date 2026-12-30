"""Hash worktree file content (including ignored outputs), keeping path names private."""
import sys,hashlib,json,os
from pathlib import Path
def digest(b):return hashlib.sha256(b).hexdigest()
root=Path(sys.argv[1]).resolve()
assert root.is_dir() and (root/'.git').exists()
out={}
for p in sorted(root.rglob('*')):
    rel=p.relative_to(root)
    if '.git' in rel.parts or not(p.is_file() or p.is_symlink()):continue
    out[digest(str(rel).encode())]=digest(os.readlink(p).encode() if p.is_symlink() else p.read_bytes())
m=Path('manifests/HISTORICAL_PRESERVATION_SHA256.json')
if '--init' in sys.argv:
    with m.open('x') as f:json.dump(out,f,indent=1)
else:assert out==json.loads(m.read_text())
print(len(out),'files')
