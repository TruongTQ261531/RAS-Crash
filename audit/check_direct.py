"""Compare orbit inference with direct refits on two eligible records, one per dataset."""
import pandas as pd,numpy as np
from experiments.inventory import inventory
from experiments.run_magfid_full115 import prepare
from experiments.run_mimu4444_aniso import parse,dest
from src.selectors import decide,METHODS
from src.gates import support
from src.geometry import index,P,layout
from experiments.lock import check
def run():
    check()
    files=next(files for row,files in inventory() if row['key']=='CH4')
    t,y=prepare(files)
    mag=(y[(t>=2)&(t<10)],y,1/.008333,np.searchsorted(t,10),layout('C3'))
    rest,dyn,r=parse(dest/'exp_1.hdf')
    for dataset,key,fix,inputs in [('mag','CH4',17,mag),('board','exp_1',0,(rest,dyn,62.5,0,r))]:
        d=pd.read_csv('results/'+dataset+'.csv')
        rest,y,fs,start,r=inputs
        for joint,j in [(False,3),(True,22)]:
            ix=np.r_[np.argsort(P[fix]),4:8][index(j,joint)]
            decision=decide(support(rest[:,ix],y[:,ix],fs,start),r,joint)
            row=d[(d.key==key)&(d.search==('joint' if joint else 'lower'))&(d.truth==j)].iloc[0]
            for m in METHODS:assert decision[m]==row[m],(key,j,m)
            print('direct agreement',key,j)
if __name__=='__main__':run()
