"""Post hoc reference sensitivity and consistency checks. No parameter changes."""
from pathlib import Path
import json, numpy as np, pandas as pd
from faces import project,lp,dt

def rms(v):
    return np.sqrt(np.mean(v*v))
def distance(d,r,h):
    # Normalized L2 distance to the equal-RMSE hyperplane
    q=d-r
    signed=(rms(d-h)**2-rms(r-h)**2)/(2*rms(q))
    tie=h+signed*q/rms(q)
    np.testing.assert_allclose(rms(tie-d),rms(tie-r),rtol=0,atol=1e-12)
    return dict(signed_radius=signed,ratio=signed/rms(h),rmse_D=rms(d-h),rmse_R=rms(r-h),
                gain=1-rms(r-h)/rms(d-h),duration=len(h)*dt)
def calculate():
    rows=[]
    for k,m in json.load(open('inputs.json')).items():
        phase=m['role'] if m['role']!='legacy' else 'dev'
        f=Path('results')/phase/k
        z=np.load(f/'wave.npz')
        d,r,h=[z[a] for a in ('figure','registered','mrualpha')]
        s=json.load(open(('logs/v2schema_' if phase=='reserve' else 'logs/schema_')+k+'.json'))
        u=s['MRU']
        # Use the cached clock support derived from actual timestamps (not nominal sample rate).
        times=json.load(open('logs/time_support.json'))[k]
        idx=(z['t']>=times['first'])&(z['t']<=times['last'])
        x=distance(d,r,h)
        x.update(key=k,phase=phase,uncovered=int((~idx).sum()),inside_gain=distance(d[idx],r[idx],h[idx])['gain'])
        rows.append(x)
    for k,m in json.load(open('face_inputs.json')).items():
        z=np.load(f'faces/{k}.npz')
        def center(v):return v[120:-120]-np.mean(v[120:-120],axis=0)
        top,d,r=center(project(z['acc'],m['c'])).T
        h=center(np.gradient(lp(np.deg2rad(np.median(z['gyro_z'],axis=1))),dt))
        x=distance(d,r,h)
        x.update(key=k,phase='faces',uncovered=0,inside_gain=x['gain'])
        rows.append(x)
    return pd.DataFrame(rows)
if __name__=='__main__':
    import sys
    if '--raw' in sys.argv:
        out={}
        for k,m in json.load(open('inputs.json')).items():
            base=Path(sys.argv[2]) / ('autocacheB' if m['role']=='reserve' else 'autocache')
            data=np.load(base/(k+'_score.npz'))
            out[k]=dict(first=data['u'][0],last=data['u'][-1])
        Path('logs/time_support.json').write_text(json.dumps(out,indent=1))
    d=calculate()
    if '--raw' in sys.argv:
        d.to_csv('tables/measurement_checks.csv',index=False)
        with open('paper/radius.tex','w') as f:
            for phase in ['reserve','faces']:
                for r in d[d.phase==phase].sort_values('key').itertuples():
                    f.write(f'{r.key} & {r.duration:.2f} & {r.rmse_D:.4f} & {r.rmse_R:.4f} & {r.signed_radius:.4f} & {100*r.ratio:.1f} '+chr(92)*2+chr(10))
    pd.testing.assert_frame_equal(d,pd.read_csv('tables/measurement_checks.csv'),rtol=0,atol=1e-12)
    print(d[d.uncovered>0].to_string(index=False))
    print(d.groupby('phase').signed_radius.agg(['min','median','max']).to_string())
