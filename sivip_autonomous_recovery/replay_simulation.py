"""Full offline replay, separate working directory and independent trial comparison."""
import os, shutil,tempfile
from pathlib import Path
import pandas as pd
from replay import run,src
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)
        (out/'upgrade').mkdir()
        for f in ['ig_cfd.py','sim_identifiability.py','translation_screen.py','upgrade/cb0_shake.npz']:
            shutil.copyfile(src/f,out/f)
        for name in ['sim_identifiability.py','translation_screen.py']:
            run(out,name)
        for name in ['trials.csv.gz','guard_trials.csv.gz','cb0.csv','s4.csv','simulation.csv','guard.csv']:
            p=Path('upgrade')/name
            pd.testing.assert_frame_equal(pd.read_csv(out/p),pd.read_csv(src/p),rtol=1e-10,atol=1e-10)
            print('reproduced',name)
