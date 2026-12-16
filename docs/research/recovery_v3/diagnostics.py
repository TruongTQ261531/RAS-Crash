"""Compare paired deltas to the three-seed CNN and audit conditional utility."""
from evaluate import *
from pathlib import Path

def diagnose():
    d,_=arrays(96); y=d['y'];b=d['b']
    p=dict(np.load('challenge.npz'));e=d['e'].tolist()
    def rows(a):return list(zip(e,y.tolist(),a[:,1].astype(int).tolist()))
    a=p['C']
    result={}
    for name in ['C_D_add','C_D_quality','pool_mean_add','C_M_quality95']:
        z=p[name]
        effect=paired_counts(rows(a),rows(z))
        effect['sensitivity']=bands(y,b,a,z,1000)
        strata=[]
        # Exercise overlapping predeclared score bins, never route on labels.
        for k in range(3):
            i=np.where(np.digitize(a[:,0],[.2,.5])==k)[0]
            strata.append(dict(n=len(i),crashes=int(y[i].sum()),sensor=met(y[i],*a[i].T),candidate=met(y[i],*z[i].T)))
        effect['bins']=strata
        result[name]=effect
    folds=[]
    for block in range(8):
        i=np.where(b==block)[0]
        counts={}
        for key in ['C','C_D_add','C_D_quality']:
            u=p[key][i,1]
            counts[key]=[int(u[y[i]==1].sum()),int(u[y[i]==0].sum())]
        folds.append(dict(block=block,n=len(i),crashes=int(y[i].sum()),tp_fp=counts))
    result['blocks']=folds
    result['usable_sha256']=digest(sorted(e))
    Path('diagnostics.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
if __name__=='__main__':diagnose()
