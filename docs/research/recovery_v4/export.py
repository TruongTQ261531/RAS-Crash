"""Independent research replay of clean fold zero. No estimator deserialization."""
from fusion import *
import base64,gzip,hashlib

def pack(rf):
    return [list(zip(m.tree_.feature.tolist(),m.tree_.threshold.tolist(),m.tree_.children_left.tolist(),
                     m.tree_.children_right.tolist(),m.tree_.value[:,0,1].tolist())) for m in rf.estimators_]

if __name__=='__main__':
    assert not PREFIX
    x,v,y,f,g=load();s,z,r=inputs(x,v)
    k,t,b,i=next(folds(f,g))
    sf,_=forest(z,y,t);vf,_=forest(r,y,t)
    h=fit(y,f,t,z,r,s,v)['motion']
    sc,lr=h.steps[0][1],h.steps[1][1]
    w=lr.coef_[0]/sc.scale_
    m=dict(version='r4-clean-motion-fold0',sensor=pack(sf),camera=pack(vf),coef=w.tolist(),
        bias=float(lr.intercept_[0]-w@sc.mean_),st=json.load(open('base.json'))['folds'][0]['thresholds']['rf'],
        ft=json.load(open('fusion.json'))['folds'][0]['cuts']['motion'])
    data=gzip.compress(json.dumps(m,separators=(',',':')).encode(),mtime=0)
    Path('fold0.b64').write_bytes(base64.encodebytes(data))
    print(len(data),hashlib.sha256(data).hexdigest(),m['st'],m['ft'])
