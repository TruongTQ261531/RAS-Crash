from metadata import *
import time
p=cache/'index.json'
a=json.loads(p.read_text())
for k,v in a.items():
    if v['status']=='200':continue
    for url in [v['url'],v['url'].replace('10.1109/tim','10.1109/TIM').replace('10.1109/jsen','10.1109/JSEN')]:
        time.sleep(3)
        raw=subprocess.run(['curl','--max-time','18','-sSL','-w','%{http_code}',url],capture_output=True).stdout
        print(k,raw[-3:],flush=True)
        if raw[-3:]==b'200' and json.loads(raw[:-3])['message']['DOI'].lower()==original[k]['doi'].lower():
            (cache/(k+'.json')).write_bytes(raw[:-3])
            a[k]=dict(status='200',url=url,sha256=hashlib.sha256(raw[:-3]).hexdigest(),retry_after='429')
            break
p.write_text(json.dumps(a,indent=1))
