from fetch import *
from urllib.request import Request
for key,m in meta.items():
 if m['role']!='reserve':continue
 for f in m['files']:
    p=path(key,f['id'])
    if p.exists():continue
    if key=='CB2':
        url='https://api.github.com/repos/ansfl/MAGF-ID/git/blobs/'+f['sha']
        try:
            with urlopen(Request(url,headers={'Accept':'application/vnd.github.raw+json'}),timeout=40) as h:
                b=h.read(f['size']+1)
            print(key,f['id'],len(b))
            if len(b)==f['size'] and hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==f['sha']:
                with p.open('xb') as g:g.write(b)
                p.chmod(0o400)
        except Exception as e: print(e)
    if not p.exists():
        print('fetching',key,f['id'])
        print(get((key,f)))
