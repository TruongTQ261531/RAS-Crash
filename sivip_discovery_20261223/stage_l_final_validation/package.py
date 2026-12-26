"""Create a deterministic reviewer archive and verify only its extracted contents."""
import json
import subprocess
import tempfile
import zipfile
from audit import D,G,J,K,L
from inventory import sha

root=D.parent
local=L/'.local'
isolated=local/'isolated/bin/python'
inputs=[root/'LICENSE',D/'boreas_rt_sensor_inventory.json']
inputs+=list((D/'kmrds').glob('*.py'))+list((K/'candidate_kmrds').glob('*.py'))
inputs+=[G/n for n in ['run_confirmatory_eval.py','study1_real_dropouts.csv','study2_dual_imu_faults.csv','study3_ablations.csv']]
inputs+=[J/n for n in ['run_phase4_fairness_and_stats.py','phase4_matched_controls_study1.csv',
                       'phase4_matched_controls_study2.csv','phase5_natural_dropouts.csv']]
inputs+=[K/n for n in """FROZEN_CONFIRMATION_PROTOCOL.json SHA256SUMS.txt SHA256SUMS_V2_RFU_FIX.txt
    PROSPECTIVE_EVALUATION.csv STATISTICAL_REASSESSMENT.csv phase5_prospective_fixed_stats.csv
    phase5_boreas_rt_natural_dropouts.csv phase1c_reference_alignment_sensitivity.csv
    phase5_navinst_stream_audit.json phase5_navinst_verified_alignment.json
    phase7_diagnostic_regression_accessed.csv phase6_runtime_latency.json
    run_phase5_prospective_confirmation.py run_phase5_prospective_confirmation_v2.py
    navinst_bag_reader.py run_phase6_practical_impact.py""".split()]
inputs+=[L/n for n in 'audit.py mechanisms.py exhibits.py verify.py .python-version requirements.txt SOURCE_CHECKS.jsonl DATA_INPUTS.csv DEPENDENCIES.csv'.split()]
outputs=[p for p in L.iterdir() if p.suffix in ('.md','.json','.csv')
         and p not in inputs and p.name not in ('CLEANROOM_RECEIPT.json','PROTECTED_INTEGRITY.json','BRANCH_REVIEW.md')]
outputs+=[p for p in (L/'manuscript').iterdir() if p.suffix in ('.tex','.pdf','.bib','.bst','.cls','.sh')]
def manifest(name,paths):
    p=L/name
    p.write_text(''.join(f'{sha(x)}  {x.relative_to(root)}\n' for x in sorted(paths)))
    return p

files=inputs+outputs+[manifest('INPUT_SHA256.txt',inputs),manifest('OUTPUT_SHA256.txt',outputs)]
archive=L/'reviewer_artifact.zip'
with zipfile.ZipFile(archive,'w') as z:
    for p in sorted(files):
        raw=p.read_bytes()
        assert not any(t in raw for t in [b'/home/',b'/Users/',b'/workspace/',b'ghp_',b'PRIVATE KEY-----']),p
        i=zipfile.ZipInfo(p.relative_to(root).as_posix())
        i.external_attr=0o100644<<16
        z.writestr(i,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)

def run(cwd,script):
    return subprocess.run([str(isolated),'-I','-B',script],cwd=cwd,check=True,
                          env={'PATH':'/usr/bin:/bin','OPENBLAS_NUM_THREADS':'1'},
                          stdout=subprocess.PIPE,text=True).stdout

with tempfile.TemporaryDirectory(dir=local) as tmp:
    with zipfile.ZipFile(K/'artifact_v1_2/kmrds_stage_k_artifact.zip') as old:
        assert old.testzip() is None and len(old.infolist())==65
        old.extractall(tmp)
    run(tmp,'reproduce_stage_k.py')
    from pathlib import Path
    historical=json.loads((Path(tmp)/'cleanroom_run_output.json').read_text())
    assert historical['unit_tests']['tests_passed']==11
    assert historical['derived_tables']==dict(status='PASS',navinst_5a2_wz_f7_cand=.00129,
        navinst_5a1_ay_f4_cand=.29976,boreas_rt_5b1_natural_gaps=12,
        study2_16cell_counts=dict(kmrds_fav_sig=5,comp_fav_sig=6,ns=5),
        phase6_n1000_mean_ms=45.48,tunnel_diag_wz_f7_cand=.00305)
with tempfile.TemporaryDirectory(dir=local) as tmp:
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==len(files)
        z.extractall(tmp)
    work=Path(tmp)/L.relative_to(root)
    result=json.loads(run(work,'verify.py').splitlines()[-1])
    assert result['derived_verification']=='PASS' and len(result['regenerated'])==18
    assert all(sha(Path(tmp)/p.relative_to(root))==sha(p) for p in files)
receipt=dict(sha256=sha(archive),entries=len(files),crc='PASS',extracted_hashes='PASS',
             isolated_venv=True,python=(L/'.python-version').read_text().strip(),
             package_pins=(L/'requirements.txt').read_text().splitlines(),
             legacy_K_derived_tables=historical['derived_tables'],
             manuscript_tables=3,figure_points=64,result=result)
(L/'REVIEWER_ARTIFACT_SHA256.txt').write_text(f'{sha(archive)}  {archive.name}\n')
(L/'CLEANROOM_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(receipt)
