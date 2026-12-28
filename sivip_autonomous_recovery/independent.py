"""Independent computation of face contrast by edge differences.
Use direct-form filtering, a different differentiation path and no study code.
"""
import numpy as np, pandas as pd, json,hashlib,io,itertools,sys
from pathlib import Path
from scipy.signal import butter,filtfilt
from scipy.stats import rankdata
def verify(k,r,raw):
    z=np.load(f'faces/{k}.npz')
    if raw:
        a=[]
        hashes=json.load(open(f'logs/slice_{k}.json'))
        for entry in r['files']:
            b=(Path('/workspace/scratch/facestudy')/entry['sha']).read_bytes()
            assert len(b)==230000 and hashlib.sha256(b).hexdigest()==hashes[entry['sha']]
            v=pd.read_csv(io.BytesIO(b'\n'.join(b.splitlines()[1:-1])),header=None,float_precision='round_trip')
            a.append(v.set_index(1))
        common=a[0].index
        for v in a:common=common.intersection(v.index)
        np.testing.assert_array_equal(common-common[0],z['ticks']-z['ticks'][0])
        np.testing.assert_array_equal(np.stack([v.loc[common,[2,3,4]].values for v in a],1),z['acc'])
        np.testing.assert_array_equal(np.stack([v.loc[common,7].values for v in a],1),z['gyro_z'])
    X,Y=([.232,.332] if r['c']==2 else [.218,.314])
    def calc(v,indices):
        # (north west, north east, south west, south east)
        p,q,u,b=v[:,indices,:].transpose(1,0,2)
        return ((q[:,1]+b[:,1]-p[:,1]-u[:,1])/X-(p[:,0]+q[:,0]-u[:,0]-b[:,0])/Y)/4
    def centered(y):return y-np.mean(y,axis=0)
    def rms(y):return float(np.linalg.norm(y)/len(y)**.5)
    cfg=[(4,'all',0),(2,'all',0),(6,'all',0),(4,'upper',0),(4,'lower',0),(4,'all',-1),(4,'all',1)]
    checks=[]
    for hz,subset,shift in cfg:
        b,a=butter(4,hz*2*.008333)
        def smooth(y):return filtfilt(b,a,y,axis=0)
        v=smooth(z['acc'])
        gyro=z['gyro_z'][:,{'all':slice(None),'upper':slice(4,8),'lower':slice(0,4)}[subset]]
        rate=smooth(np.percentile(gyro,50,axis=1)*np.pi/180)
        h=centered((np.roll(rate,-1)-np.roll(rate,1))[120+shift:len(rate)-120+shift]/.016666)
        def measure(order):return centered(calc(v,order)[120:-120])
        u=measure([6,5,4,7])
        n=measure([0,2,3,1])
        m=measure([3,0,1,2])
        def slope(q):return np.linalg.lstsq(h[:,None],q,rcond=None)[0][0]
        e0,e1=rms(n-h),rms(m-h)
        scores=[rms(measure(order)-h) for order in itertools.permutations(range(4))]
        checks.append(dict(key=k,hz=hz,subset=subset,shift=shift,upper=slope(u),lower=slope(n),registered=slope(m),
            gain=1-e1/e0,abs_gain=e0-e1,agreement=1-rms(u-m)/rms(u-n),rank=1+sum(v<e1-1e-10 for v in scores),
            rms_h=rms(h),reg_error=e1,bottom_error=e0,top_error=rms(u-h)))
    return checks
if __name__=='__main__':
    d=pd.DataFrame(sum([verify(k,r,'--raw' in sys.argv) for k,r in json.load(open('face_inputs.json')).items()],[]))
    base=d.iloc[::7].reset_index(drop=True)
    results=pd.read_csv('faces/results.csv')
    cols=list(set(results.columns)&set(d.columns)-{'key'})
    np.testing.assert_allclose(base[cols],results[cols],rtol=0,atol=1e-8)
    ok=(base.upper.between(.7,1.3)&base.registered.between(.7,1.3)&(base.lower.abs()<=.3)&(base.gain>0)&(base.agreement>0))
    assert ok.sum()>=5 and min(ok[:3].sum(),ok[3:].sum())>=2 and base.gain.median()>=.4 and base.abs_gain.median()>=.025 and base.agreement.median()>=.30
    print('matched',sum(ok), 'max discrepancy',abs(base[cols]-results[cols]).max().max())
    print(d.groupby(['hz','subset','shift'])[['gain','abs_gain','agreement','upper','lower','registered','rank']].median().to_string())
    print(base.to_string(index=False))
    if '--raw' in sys.argv:d.to_csv('faces/secondary.csv',index=False)
