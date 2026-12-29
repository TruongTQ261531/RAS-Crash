from pathlib import Path
import hashlib, zipfile,json
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def pack(z,files):
    with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as out:
        for f in files:out.write(f,f.as_posix())
    with zipfile.ZipFile(z) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist())==len(files)
        for f in files:
            assert hashlib.sha256(archive.read(f.as_posix())).hexdigest()==sha(f)
    print(z,len(files),z.stat().st_size)
def save(man,files):
    man.write_text(''.join(f'{sha(f)}  {f.as_posix()}\n' for f in files))
assert json.loads(Path('results/integrity.json').read_text())['unchanged']==757
assert 'Stored-output verification passed' in Path('results/verify.log').read_text()
for n in [16200,9072,2304]:
    assert 'verified '+str(n)+' rows' in Path('results/replay.log').read_text()
old={'monte.tex','offsets.tex','injections.tex','rates.tex','selective.pdf'}
tex=sorted([p for d in ['manuscript','supplement'] for p in Path(d).iterdir() if p.suffix in ['.tex','.bib','.cls','.bst','.pdf','.bbl'] and p.name not in old]+[Path('build.sh')])
checks=Path('SHA256SUMS')
files=sorted(set(tex+[p for d in ['results','records','src','audit'] for p in Path(d).iterdir() if p.is_file() and p.suffix!='.png']+[p for p in Path('.').iterdir() if p.is_file() and p.suffix in ['.md','.sh','.py','.txt','.pdf','.csv']]+[Path('manuscript/main.log'),Path('supplement/supplement.log')]))
save(checks,files)
z1=Path('KMR_Technical_Review.zip')
z2=Path('KMR_Technical_LaTeX.zip')
pack(z1,files+[checks])
pack(z2,tex)
save(Path('downloads.sha256'),[z1,z2,Path('BAO_CAO.pdf'),Path('manuscript/main.pdf'),Path('supplement/supplement.pdf'),Path('results/degradation.pdf')])
