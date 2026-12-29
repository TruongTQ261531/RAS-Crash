"""No reference array is loaded here. Injecting slot permutations is a group action."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import pandas as pd,numpy as np,json,sys
from kmr_select import geometry, run,score,decide,filt,P,TURN
CACHE=Path(sys.argv[1]) if __name__=='__main__' and len(sys.argv)>1 else Path('/workspace/scratch/kmr/signal')
OLD=json.load(open('../inputs.json'))
EXT=json.load(open('extended.json'))['records']
def load(key):
    if key.startswith('MM'):
        a=np.load('../upgrade/mimu/exp_'+key[2:]+'.npz')
        fs=62.5
        rest=a['rest']
        x=a['motion']-rest.mean(0)
        return rest,filt(x,fs),a['r'],fs,None
    d=np.load(CACHE/(key+'.npz'))
    t,x=d['t'],d['x']
    rest=x[(t>=2)&(t<10)]
    x=x-rest.mean(0)
    fs=1/.008333
    c={**OLD,**EXT}[key]['conf']
    return rest,filt(x,fs)[t>=10],geometry(1 if c=='MC1' else c),fs,x[(t>=13)&(t<19)]
def reorder(z,idx):
    return z[:,idx] if z is not None else None
def injected_index(base,j):
    return -1 if base<0 else int(np.flatnonzero((P==P[base][P[j]]).all(1))[0])
def check(k):
    rest,x,r,fs,shock=load(k)
    raw=run(rest,x,r,fs,shock=shock)
    rows=[dict(key=k,method=m,**v) for m,v in raw.items()]
    if k in EXT or k in OLD:
        # global upper permutation IDs in its own native row order
        for j in [0,17]:
            order=np.r_[4:8,np.argsort(P[j])]
            other=run(rest[:,order],x[:,order],r[np.r_[4:8,0:4]],fs)
            rows.append(dict(key=k,method='upper_M1_base'+str(j),**other['M1']))
            if not j: rows.append(dict(key=k,method='upper_B3',**other['B3']))
    stress=[]
    if k.startswith(('CH','RH','CB','RB','MM')):
        # Convert assumed correct assignments to nominal slot order.
        fix=0 if k.startswith('MM') else 17
        idx=np.r_[np.argsort(P[fix]),4:8]
        rest,x,shock=[reorder(a,idx) for a in (rest,x,shock)]
        for group,ids in [('lower',range(24)),('joint',TURN)]:
            orig=run(rest,x,r,fs,group,shock)
            for j in ids:
                for name,v in orig.items():
                    # Exactly the same multiset of scores for every row relabeling.
                    # No numeric tie-breaking by row order.
                    stress.append(dict(key=k,source='MIMU' if fix==0 else 'MAGF',group=group,
                        truth=j,method=name,top=injected_index(v['top'],j),label=injected_index(v['label'],j),
                        ratio=v['ratio'],tie=v['tie']))
    print(k,'complete',flush=True)
    return rows,stress
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        batches=list(pool.map(check,[*OLD,*EXT,*['MM'+str(i) for i in range(1,11)]]))
    for j,path in enumerate(['decisions','stress']):
        pd.DataFrame([x for b in batches for x in b[j]]).to_csv(path+'.csv',index=False)
