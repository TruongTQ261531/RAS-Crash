"""Create the complete contingency layout and PDFs in a fresh directory."""
from pathlib import Path
import sys, tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audit.layouts import stage
from audit.package import compile_tex

if __name__=='__main__':
    d=Path(tempfile.mkdtemp(prefix='layout-8p-'))
    print(d,flush=True)
    stage(d,8)
    compile_tex(d,8)
