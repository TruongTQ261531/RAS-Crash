from pathlib import Path
import json,numpy as np,pandas as pd
from spatial import C
p=Path('results')
df=pd.read_csv(p/'metrics.csv')
out={}
for c in (2,3):
    d=json.loads((p/f'diagnostics{c}.json').read_text())
    a=np.load(p/f'pred{c}.npz')
    u=a['reference_time']
    w=a['reference'][(u>=26)&(u<a['t'][-1]-2)]
    m=df[(df.conf==c)&(df.region=='all')&(df.method=='ST-NoEnd')]
    nominal=m[m.ref=='nominal'].iloc[0]
    gates=dict(calibration=d['supported'],convergence=d['ST-NoEnd']['converged'],
               relative=bool((m.gain_pct>=15).all()),absolute=bool((m.gain_abs>=.025).all()))
    out[c]=dict(gates=gates,pass_all=all(gates.values()),gain_range=[m.gain_pct.min(),m.gain_pct.max()],
                max_rotation_deg=np.rad2deg(np.linalg.norm(d['rotvec'],axis=1).max()),
                rms_C_reference=np.sqrt(np.mean(C(w)**2)),
                rms_C_static_LS=np.sqrt(np.mean(np.square(d['static_tensor_rms']))),
                rms_C_measured_LS=np.sqrt(np.mean(np.square(d['tensor_rms']))),
                peak_RSS_MiB=max(v['cumulative_peak_MiB'] for v in d['costs'].values()))
decision={'records':out,'decision':'REVIEW' if all(q['pass_all'] for q in out.values()) else 'NO_GO_EXPANSION'}
print(json.dumps(decision,indent=2))
