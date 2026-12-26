"""Offline reviewer entry point. Run with python -I -B verify.py."""
import hashlib
import importlib.metadata
import json
import sys
import tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit import main,K,D,L
import mechanisms
import exhibits

def verify():
    if not __debug__:
        raise RuntimeError('Do not run with optimized Python')
    assert sys.version.split()[0]==(L/'.python-version').read_text().strip()
    for s in (L/'requirements.txt').read_text().splitlines():
        pkg,v=s.split('==')
        assert importlib.metadata.version(pkg)==v
    for name in ('INPUT_SHA256.txt','OUTPUT_SHA256.txt'):
        for row in (L/name).read_text().splitlines():
            h,path=row.split('  ',1)
            assert hashlib.sha256((D.parent/path).read_bytes()).hexdigest()==h,path
    with tempfile.TemporaryDirectory(dir=L) as tmp:
        out=Path(tmp)
        main(out)
        mechanisms.run(out)
        exhibits.render(out)
        actual=sorted(p.name for p in out.iterdir())
        expected=sorted("""ACCESSED_DIAGNOSTIC.csv CAUSALITY_TEST_RECEIPT.json
        FAULT_MASK_DIAGNOSTIC.csv FINAL_MATCHED_BASELINE_SUMMARY.csv HISTORICAL_ABLATION.csv
        HYPOTHESIS_RECONCILIATION.csv NATURAL_RMSE.csv PROSPECTIVE_RECHECK.csv REFERENCE_AGGREGATES.csv
        REFERENCE_ALIGNMENT_REASSESSMENT.csv REFERENCE_AND_COHORT_CLAIM_MAP.csv STUDY2_RECHECK.csv
        THEORY_NUMERICAL_CHECK.json UNIT_TESTS.json historical.tex injection.tex natural.tex points.tex""".split())
        assert actual==expected
        for p in out.iterdir():
            original=(L/'manuscript' if p.suffix=='.tex' else L)/p.name
            if p.name=='CAUSALITY_TEST_RECEIPT.json':
                # Linear algebra libraries can vary in least significant digits.
                import math
                got,ref=[json.loads(f.read_text()) for f in (p,original)]
                for group,key in [('acceleration','max_output_delta_through_2s'),('blocked','delta_at_time_zero')]:
                    assert math.isclose(got[group].pop(key),ref[group].pop(key),rel_tol=1e-6)
                assert got==ref
            else:
                assert p.read_bytes()==original.read_bytes(),p.name
        assert len(json.loads((out/'UNIT_TESTS.json').read_text()))==11
        gate=json.loads((L/'FINAL_EVIDENCE_GATE.json').read_text())
        assert gate['promotion']=='FAIL' and gate['hypotheses']['H2']=='PARTIAL'
        assert len(gate['gates'])==10
        return dict(regenerated=actual,unit_functions=11,prospective_pairs=210,study2_pairs=112,
                    order_changes=96,pair_reversals=80,natural_gaps=92,raw_replay=False,
                    expected_causality_failures=2,derived_verification='PASS')

if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True))
