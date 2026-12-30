"""Acquire outside the repository, enforcing pre-registration and source checks."""
from pathlib import Path
import hashlib,requests,json,zipfile,shutil
from experiments.lock import sha,check
root=Path('../array_inputs')
folder=root/'magfid'
url='https://ndownloader.figshare.com/files/48979765'
commit='4db09264c293d72406af65f0851509bd34dc2f2e'
def fetch():
    check()
    folder.mkdir(exist_ok=True)
    archive=root/'MAGF_ID_code_Data.zip'
    if not archive.exists():
        with requests.get(url,stream=True,timeout=180) as res:
            print('Figshare',res.status_code,flush=True)
            res.raise_for_status()
            tmp=archive.with_suffix('.part')
            with tmp.open('wb') as f:
                for b in res.iter_content(2**20):f.write(b)
            assert tmp.stat().st_size==1581124263
            with tmp.open('rb') as f:assert hashlib.file_digest(f,'md5').hexdigest()=='986d16f73c5d115496d1e8c2fa25d266'
            tmp.rename(archive)
    assert archive.stat().st_size==1581124263
    with archive.open('rb') as f:assert hashlib.file_digest(f,'md5').hexdigest()=='986d16f73c5d115496d1e8c2fa25d266'
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if info.is_dir():continue
            p=folder/info.filename
            assert p.resolve().is_relative_to(folder.resolve())
            p.parent.mkdir(parents=True,exist_ok=True)
            with z.open(info) as src,p.open('wb') as dst:shutil.copyfileobj(src,dst)
    print('verified',sha(archive))
if __name__=='__main__':fetch()
