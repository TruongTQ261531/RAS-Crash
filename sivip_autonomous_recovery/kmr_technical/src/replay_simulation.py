"""Regenerate all simulated conditions with no access to measurement caches."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import pandas as pd
from sim import batch
from safety import trial
from report import R

def check(new,stem):
    ref=pd.read_csv(R/(stem+'.csv.gz'))
    # Preserve row order and discrete decisions. CSV decimals round at readback.
    new=new.reset_index(drop=True)
    for c in ref:
        if pd.api.types.is_float_dtype(new[c]):
            pd.testing.assert_series_equal(new[c],ref[c],atol=1e-12,rtol=1e-10,check_dtype=False)
        else:
            pd.testing.assert_series_equal(new[c],ref[c],check_exact=True,check_dtype=False)
    print(stem,'verified',len(ref),'rows and',len(ref.columns),'fields',flush=True)

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        for name,n in [('fresh',5),('stress',42)]:
            check(pd.concat(pool.map(batch,[(name,i) for i in range(n)])),name)
        grid=product(['random','paired'],[2,2.5,3,5],['level','held','pitch','combined'])
        check(pd.concat(pool.map(trial,grid)),'guard')
