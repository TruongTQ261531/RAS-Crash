import numpy as np,pandas as pd
from Q.router import stable
from Q.evidence import duration
from solver_cand import filter_min_physical_duration
from S.sim import simulate
from Q.router import config
from R.variants import make
def main():
 out=[]
 for epoch in [0,1.7e9]:
  for mode in ['offset_then_grid','grid_then_offset']:
   for i in range(100):
    t=np.arange(20)*.005
    grid=(epoch+i*.1)+t if mode=='offset_then_grid' else epoch+(i*.1+t)
    mask=t<.015
    out.append(dict(epoch=epoch,mode=mode,offset=i,AB=int(filter_min_physical_duration(grid,mask,.015)[0]),stable=int(duration(grid,mask)[0])))
 a=pd.DataFrame(out);a.to_csv('U/translation_stress.csv',index=False)
 print(a.groupby(['epoch','mode'])[['AB','stable']].sum())
if __name__=='__main__':main()
