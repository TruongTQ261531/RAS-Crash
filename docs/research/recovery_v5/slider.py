"""Separate paired sensitivity panel. Inertial response of a bounded tray slider."""
import numpy as np,json
from pathlib import Path
def mounted(x):
    # Relative velocity integrates inertial load and dry friction. A stop impulse
    # changes recorder velocity, never the simulated vehicle body or its label.
    u=np.zeros(len(x));p=u.copy();z=x.copy();hits=u.copy()
    for k in range(1,201):
        prev=u.copy()
        free=u-.01*x[:,k,0]
        u=np.sign(free)*np.maximum(0,abs(free)-.35*9.81*.01)
        p+=u*.01
        hit=abs(p)>.06
        p[hit]=np.sign(p[hit])*.06;u[hit]*=-.15;hits+=hit
        z[:,k,0]+=(u-prev)*100
        assert np.max(abs(p))<=.06
    assert np.allclose((z[:,:,0]-x[:,:,0]).sum(1)*.01,u) and np.isfinite(z).all()
    return z,hits
if __name__=='__main__':
    r={}
    for n in ['TRAINA','CALA','DEVELOPMENTA','DEVELOPMENTB']:
        d=np.load(n+'.npz');x=d['x'];y=d['t']>0
        z,h=mounted(x)
        r[n]=dict(n=len(x),stops=int(sum(h>0)),noncontact_stops=int(sum((h>0)&~y)),
                  min_positive=float(np.min(np.linalg.norm(z[y,:,:2],axis=2).max(1))),
                  max_negative=float(np.max(np.linalg.norm(z[~y,:,:2],axis=2).max(1))))
    Path('slider.json').write_text(json.dumps(r,indent=1)+'\n')
