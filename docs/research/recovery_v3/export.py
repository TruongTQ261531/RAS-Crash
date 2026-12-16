"""Development-only fold 3. Train & export portable RF and two linear mappings."""
from learn import *
from evaluate import scores,log
from fetch import sha256,Path
from pilot import features
import gzip

def head(m):
    scaler,reg=m.steps[0][1],m.steps[1][1]
    w=reg.coef_[0]/scaler.scale_
    return [float(reg.intercept_[0]-w@scaler.mean_),w.tolist()]

def export():
    d,ix=arrays(96);y=d['y']
    f,t,v,_=list(splits(d))[3]
    sc,params=scores(96,f,t,y)
    assert params['sensor']=='RF' and params['visual']=='box_hidden'
    x=np.stack(list(map(features,clean(d['val']))))
    rf=RandomForestClassifier(n_estimators=300,min_samples_leaf=2,random_state=1567,n_jobs=1).fit(x[t],y[t])
    z=d['z'][:,3]
    clf=linear(params['C']['box_hidden']).fit(z[t],y[t])
    joint=linear(1).fit(np.c_[log(sc['RF'][t]),log(sc['box_hidden'][t])],y[t])
    assert np.allclose(rf.predict_proba(x[v])[:,1],sc['RF'][v])
    assert np.allclose(clf.predict_proba(z[v])[:,1],sc['box_hidden'][v])
    trees=[]
    for tree in rf.estimators_:
        a=tree.tree_
        trees.append(list(zip(a.feature.tolist(),a.threshold.tolist(),a.children_left.tolist(),
                              a.children_right.tolist(),a.value[:,0,1].tolist())))
    cuts=json.load(open('results96.json'))['folds'][3]['thresholds']
    model=dict(version='dev-f3-v1',encoder=sha256(Path('visual.onnx')),forest=trees,visual=head(clf),
               fusion=head(joint),sensor_cut=cuts['RF'],fusion_cut=cuts['add'])
    Path('dev.json.gz').write_bytes(gzip.compress(json.dumps(model,separators=(',',':')).encode(),mtime=0))
    print(sha256(Path('dev.json.gz')),len(t),len(v))
if __name__=='__main__':export()
