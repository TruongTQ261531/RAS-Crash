"""Rebuild with stored CSVs only. Never call generators, solvers or raw signal readers."""
from pathlib import Path
import os,sys,shutil,subprocess,tempfile,json,hashlib
from verify_stress_counts import check,render
root=Path(__file__).resolve().parents[1]
os.chdir(root)
src=root.parent/'kmr_technical'
legacy=src.parent/'kmr_revision_final'
receipt=json.loads((legacy/'audit/tables_assert_receipt.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run():
    verified={}
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage=Path(tmp)
        for name in ('records','results','src'): shutil.copytree(src/name,stage/name)
        (stage/'manuscript').mkdir()
        subprocess.run([sys.executable,'-B','src/report.py'],cwd=stage,stdout=subprocess.DEVNULL,check=True)
        for k in ['records','prospective','rescue','branches']:
            f='manuscript/'+k+'.tex'
            assert sha(stage/f)==sha(src/f)==sha(root/f),k
            verified[f]=sha(root/f)
        for k in ['rate_summary','paired_rates','record_intervals','fresh_summary','stress_slices','guard_summary']:
            assert sha(stage/'results'/(k+'.csv'))==sha(src/'results'/(k+'.csv'))
        # Older summary cells do not all live in the technical results directory.
        # Use its original records where available and its SHA-pinned CSV lineage for the rest.
        a=stage/'audit';w=stage/'work'
        a.mkdir();w.mkdir()
        for f in ['decisions.csv','development_ids.csv','sync.csv','gate_trials.csv.gz','gate_records.csv','support.csv','gate_joint.csv','full.csv','mc.csv.gz','gated_evidence.py','kmr_select.py']:
            chosen=src/'records'/f
            if chosen.exists():assert sha(chosen)==sha(legacy/'work'/f)
            else:chosen=legacy/'work'/f
            shutil.copyfile(chosen,w/f)
        shutil.copytree(legacy/'work/paper',w/'paper')
        for f in ['math_check.py','measurement_checks.csv','secondary.csv','EQ3_SENSITIVITY_TABLE.csv']:
            shutil.copyfile(legacy/'audit'/f,a/f)
        # Isolate tabulations from archived optional trace diagnostics.
        code=(legacy/'audit/audit_all_tables_and_math.py').read_text()
        code=code[:code.index('    for r in f[(f.method')]+'    return d\n'+code[code.index('def simulation(t):'):code.index('def more(t,d)')]+code[code.index('def supplement(t):'):code.index('def main(write')]
        code+="""
t={}
decisions(t)
simulation(t)
supplement(t)
(A/'rebuilt.json').write_text(json.dumps(t))
"""
        (a/'check.py').write_text(code)
        subprocess.run([sys.executable,'-B','audit/check.py'],cwd=stage,check=True)
        prior=json.loads((a/'rebuilt.json').read_text())
        for k in ['challenge','labels','benefits','duality','byrecord','negative','snr','ablation','sensitivity','radius','stress']:
            f=('manuscript/' if k in ['challenge','labels','benefits'] else 'supplement/')+k+'.tex'
            assert (root/f).read_text()==prior[k],k
            assert sha(root/f)==sha(src/f)==receipt['table_sha256'][k],k
            verified[f]=sha(root/f)
        f='supplement/tilt.tex'
        assert (root/f).read_text()==render(check())
        verified[f]=sha(root/f)
        for k in ['numbers','revised']:
            f='manuscript/'+k+'.tex'
            assert sha(root/f)==sha(src/f)
        assert len(verified)==16
        print('Verified',len(verified),'table fragments. No simulation or optimizer executed.')
        return verified
if __name__=='__main__':
    (root/'audit/table_receipt.json').write_text(json.dumps(run(),indent=2))
