"""Regenerate two post hoc diagnostics from authorized local files. No transfer."""
from pathlib import Path
from replay import src,locks,prepare,run
import os,sys,tempfile,shutil,json
import pandas as pd
if __name__=='__main__':
    os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    assert __debug__
    locks()
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)
        prepare(out,Path(sys.argv[1]).resolve(strict=True))
        for folder in ['results','faces','tables']:
            shutil.copytree(src/folder,out/folder,dirs_exist_ok=True)
        for cmd,reserve in [('io_mag.py',False),('phase2_io.py',True)]:
            run(out,cmd,*[k for k,m in json.load(open(src/'inputs.json')).items() if (m['role']=='reserve')==reserve])
        run(out,'instrument.py','scratch','--write')
        run(out,'measurement_checks.py','--raw','scratch')
        assert (out/'logs/time_support.json').read_bytes()==(src/'logs/time_support.json').read_bytes()
        for f in ['tables/cross_instrument.csv','tables/measurement_checks.csv','paper/radius.tex','paper/crossref.tex']:
            assert (out/f).read_bytes()==(src/f).read_bytes(),f
        print('PASS. Exact clock support, reference sensitivity and post hoc decomposition, two more tables.')
