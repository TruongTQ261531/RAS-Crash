"""Offline, from project root. Check summary and table contents, not just hashes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import csv,json,re,subprocess
import numpy as np,pandas as pd
from scipy.stats import binomtest
from audit.tables import generate,read
from audit.summarize import derive
from experiments.lock import check,sha
def main():
    if not __debug__:raise RuntimeError('assertions must remain enabled')
    check('SIM_LOCK');check()
    for name,frame in derive().items():
        pd.testing.assert_frame_equal(frame,read(name),rtol=1e-12,atol=1e-14)
    for row in read('real_summary').itertuples():
        ci=binomtest(row.k,row.n).proportion_ci(method='exact')
        np.testing.assert_allclose(ci,[row.lo,row.hi],atol=1e-11,rtol=0)
    pd.testing.assert_frame_equal(read('rates'),read('rates_prior'),atol=1e-7,rtol=1e-7)
    ref=pd.read_csv('audit/REF_VERIFICATION.csv')
    assert len(ref)==45 and ref.doi.notna().sum()==41 and ref.status.eq('MATCH').all()
    tabs=generate()
    for file,expected in tabs.items():
        assert file.read_text()==expected,file
    for parent,doc in [('manuscript','main'),('supplement','supplement')]:
        root=Path(parent)
        tex=(root/(doc+'.tex')).read_text()
        assert r'\begin{tabular}' not in tex
        found={root/(t+'.tex') for t in re.findall(r'\\input\{([^}]+)\}',tex) if Path(t).name!='author_config'}
        assert found=={file for file in tabs if file.parent==root}
        pdf=root/(doc+'.pdf')
        text=subprocess.check_output(['pdftotext','-layout',pdf,'-'],text=True)
        assert '??' not in text
        if doc=='main':
            assert re.search('Table 5.*Historical',text) and '360/432' in text
            assert re.search(r'\[45\]\s*Hurwitz',text)
        else:assert 'Reflections across the' in text and 'and x axes' in text
        log=root/(doc+'.log')
        if log.exists():
            t=log.read_text(errors='replace')
            assert not re.search(r'Fatal error|undefined (references|citations)|^!|Citation .* undefined',t,re.M)
            assert all(float(v)<=2 for v in re.findall(r'Overfull \\hbox \(([\d.]+)pt',t))
    assert '360/432' in Path('manuscript/strata.tex').read_text()
    print(len(tabs),'generated tables match. All exact intervals, historical counts, paired rates and both locks verified.')
if __name__=='__main__':main()
