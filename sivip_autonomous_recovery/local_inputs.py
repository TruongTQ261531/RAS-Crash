"""Stage only the selected files from an existing MAGF-ID checkout for offline replay."""
import hashlib, json, sys
from pathlib import Path
from replay import src,locks

def stage(repository,dest):
    locks()
    dest.mkdir(mode=0o700,parents=False,exist_ok=False)
    for n in ['autodata','straw','facestudy']:(dest/n).mkdir(mode=0o700)
    for k,m in json.load(open(src/'inputs.json')).items():
        for item in m['files']:
            p=repository/item['key']
            b=p.read_bytes()
            assert len(b)==item['size'] and hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==item['sha'],p
            name=(str(m['conf']) if m['role']=='legacy' else k)+'_'+item['id']+'.csv'
            (dest/('straw' if m['role']=='legacy' else 'autodata')/name).symlink_to(p.resolve())
    for k,m in json.load(open(src/'face_inputs.json')).items():
        sha=json.load(open(src/f'logs/slice_{k}.json'))
        for item in m['files']:
            p=repository/item['path']
            assert p.stat().st_size==item['size'],p
            with p.open('rb') as f:
                f.seek(530000)
                b=f.read(230000)
            assert hashlib.sha256(b).hexdigest()==sha[item['sha']],p
            with (dest/'facestudy'/item['sha']).open('xb') as f:f.write(b)
    print('Prepared private inputs in',dest,'using symlinks to full files and local byte ranges.')
if __name__=='__main__':
    assert __debug__
    stage(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]))
