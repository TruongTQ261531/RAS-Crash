"""Offline audit from stored evidence. Unpacked bundles attest the original hash pass via the signed-off receipt only."""
from pathlib import Path
import os, sys, subprocess, hashlib, json, re
import numpy as np
import pandas as pd
import bounds
import math_check as mc
import leakage
import kmr_select as ks

A=Path(__file__).resolve().parent
R=A.parent
W=R/'work'
M=R/'manuscript'
S=R/'supplement'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def test_source_preservation():
    receipt=R/'manifests/HISTORICAL_PRESERVATION_OK.json'
    if R.parent.joinpath('kmr_revision/evidence.sha256').is_file():
        subprocess.run([sys.executable,'-B',str(A/'preserve.py'),'after'],check=True)
    h=json.loads(receipt.read_text())
    i=R/'manifests/INPUT_SHA256.json'
    snap=json.loads(i.read_text())
    assert h['modified']==0 and h['unchanged']==len(snap['sha256'])==3978
    assert sha(i)==h['input_snapshot'] and h['verified']==snap['verified']
    assert sorted(h['verified'].values())==[89,124,475,866]
    for p in W.rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts:
            assert sha(p)==snap['sha256']['sivip-pr/sivip_autonomous_recovery/kmr_revision/'+str(p.relative_to(W))]

def test_regeneration_and_cells(monkeypatch):
    monkeypatch.chdir(W)
    import audit_all_tables_and_math as verify
    first, rec=verify.main(write=False)
    assert len(first)==15
    assert rec['rejections']['lowerM1']==['CH4'] and rec['rejections']['jointM1']==[]
    assert "360/432" in first['injections'] and " 60/432" not in first['injections']
    assert "60/72" in first['injections']
    for k,v in first.items():
        p=M/(k+'.tex')
        if not p.exists():p=S/(k+'.tex')
        assert v.encode()==p.read_bytes()
    second,rep=verify.main(write=False)
    assert first==second and rec==rep and rec==json.loads((A/'tables_assert_receipt.json').read_text())
    assert rec['constant_records']==0
    for name,n in [('M1',6793),('M1-base',7316)]:
        q=rec['sim'][name]
        assert (q['accepted_gt1'],q['wrong_gt1'],q['gt1'])==(n,0,7780)
    rates=pd.read_csv(A/'EXACT_RATES.csv',dtype=str).set_index(['method','metric'])
    for name,metric,digits,value in [('B2','FAR',4,'40.14'),('M1-base','risk',4,'0.0637'),
                              ('M1-base','FAR',4,'0.0309'),('M1-base','translation',4,'0.0617')]:
        col='four_significant_digits' if name=='B2' else 'four_decimals'
        assert rates.loc[(name,metric),col]==value

def test_abstract_and_text():
    values=dict(re.findall(r'\\newcommand\{\\val(\w+)\}\{([^}]+)\}',(M/'numbers.tex').read_text()+(M/'revised.tex').read_text()))
    f=pd.read_csv(W/'full.csv').query("method=='M1' and source=='external'").set_index('key')
    t=f.loc[f.index.str.startswith('TT')]
    assert len(t)==6
    pct=lambda x:f'{100*x:.2f}'
    s=json.loads((A/'tables_assert_receipt.json').read_text())
    u=s['sim']['M1']
    old=s['sim']['M1-base']
    rates=pd.read_csv(W/'rate_records.csv')
    b,g=[rates[rates.method==n].set_index('key').vector for n in ['drawing','registered']]
    sign=pd.read_csv(W/'sign.csv').set_index('key').loc['TT1']
    assert (b>g).sum()==5
    joints=pd.read_csv(W/'gate_joint.csv').groupby('source').size()
    sims=pd.read_csv(W/'gate_trials.csv.gz')
    peak=sims[sims.amp==sims.amp.max()]
    check=dict(ExtGain=pct(t.gain.median()),ExtAgree=pct(t.inter_gain.median()),
            Before=pct(t.positive_D.median()),After=pct(t.positive_R.median()),SyncN=len(t),
            Cover=pct(u['accepted']/len(sims)),Wrong=u['wrong'],Trials=len(sims),Risk=f"{100*u['risk']:.4f}",
            Rate=f"{100*u['far']:.4f}",Accepted=u['accepted'],Translations=(sims.amp==0).sum(),
            Lost=old['accepted']-old['wrong']-u['accepted'],High=f"{100*np.mean(peak.label==peak.truth):.0f}",
            JointA=joints.MAGF,JointB=joints.MIMU,DrawBad=f"{b.TT1:.3f}",RegBad=f"{g.TT1:.3f}",
            DrawPool=f"{s['pooled_rate'][0]:.3f}",RegPool=f"{s['pooled_rate'][1]:.3f}",
            RateGain=pct((1-g/b).median()),Nconv=rates.converged.sum(),
            Sign=f'{sign.z_cosine:.3f}',AbsZ=f'{sign.magnitude_rmse:.3f}')
    for k,j in [('Car','CB0'),('Table','TT0')]:
        check[k+'Sec']=f"{f.loc[j,'seconds']:.1f}"
        check[k+'Positive']=pct(f.loc[j,'positive_R'])
    assert values=={k:str(v) for k,v in check.items()}
    x=pd.read_csv(A/'results.csv').set_index('key')
    assert f"{{{100*x.loc['F3','agreement']:.1f}}}" in (S/'supplement.tex').read_text()
    assert 'constant spin about $x$' in (M/'main.tex').read_text()

def test_exact_permutations():
    rows=mc.symbolic()
    assert len(rows)==24 and pd.DataFrame(rows).to_csv(index=False)==(A/'symbolic.csv').read_text()
    assert mc.algebra()['qr_error']<=1e-14

def test_projectors():
    stats=mc.projection_test()
    assert stats['positive_tests']>=300 and stats['max_relative_or_zero_abs']<1e-13
    assert stats['max_completion']<1e-12

def test_uniqueness_boundary():
    for diag in [(2,2,-5),(3,2,-5),(1,1,-1),(0,0,0),(2,2,2)]:
        a,b,c=diag
        mu=max(0,-(b+c)/2)
        candidates=[mc.proj(np.sqrt(mu)*n) for n in np.eye(3)]
        losses=[np.sum((v-np.diag(diag))**2) for v in candidates]
        assert abs(losses[0]-ks.distance(np.diag(diag)))<1e-12
        assert (np.array_equal(candidates[0],candidates[1]) or losses[0]<losses[1])==(b+c>=0 or a>b)

def test_translation_bounds_and_determinism():
    first=bounds.sweep()
    second=bounds.sweep()
    assert first.to_csv(index=False)==second.to_csv(index=False)==(A/'EQ3_SENSITIVITY_TABLE.csv').read_text()
    a,t=bounds.thresholds()
    assert a['kappa']==leakage.KAPPA
    assert a['centered']['margin']>1>a['raw_orthogonal']['margin']
    assert t.to_csv(index=False)==(A/'minimum_excitation.csv').read_text()
    assert abs(t.radius.max()-np.linalg.norm(ks.geometry(2)[0,:2]))<1e-14

def test_real_loader_removes_static_gravity(tmp_path,monkeypatch):
    # Pass synthetic triads through the original MAGF-ID preprocessing, never open outside signals.
    monkeypatch.chdir(W)
    import real
    monkeypatch.setattr(real,'CACHE',tmp_path)
    t=np.arange(0,23,.008333)
    x=np.zeros((len(t),8,3))
    x[t>11,:,0]=1.5
    x[t>11,:,1]=np.array([.1501,-.1501]*4)
    out=[]
    for offset in [np.zeros(3),np.array([0,0,9.80665])]:
        np.savez(tmp_path/'CB0.npz',t=t,x=x+offset)
        _,v,_,fs,_=real.load('CB0')
        out.append(v)
    np.testing.assert_allclose(*out,rtol=0,atol=1e-12)
    assert leakage.supported(out[1],0.01,fs)[0]
    assert not leakage.supported(out[1]+offset,0.01,fs)[0]

def test_references_and_publication():
    data=pd.read_csv(A/'REF_VERIFICATION.csv').set_index('key')
    assert len(data)==48 and data.legacy.sum()==27
    assert data.loc[data.legacy,'status'].eq('VERIFIED_DOI').all()
    refs=dict(re.findall(r'^@\w+\{(\w+), (.*)$',(M/'references.bib').read_text(),re.M))
    cited={k for y in re.findall(r'\\cite\{([^}]+)\}',(M/'main.tex').read_text()) for k in y.split(',')}
    assert set(refs)==cited and len(refs)==30
    for k,s in refs.items():
        d=data.loc[k]
        assert str(d.year) in s
        if pd.notna(d.doi):assert d.doi.lower() in s.lower()
        else:assert d.url in s
    for f,n in [(M/'main',10),(S/'supplement',4)]:
        pdf=str(f)+'.pdf'
        body=subprocess.check_output(['pdftotext','-layout',pdf,'-'],text=True)
        pages=body.rstrip().split('\f')
        assert len(pages)==n and '??' not in body and 'dddS' not in body
        if n==4:
            for j,p in enumerate(pages,1):assert p.strip().startswith(f'S{j}') and p.strip().endswith(f'S{j}')
        else:
            body=subprocess.check_output(['pdftotext','-raw',pdf,'-'],text=True)
            assert '360/432' in body and body.index('Declarations')<body.index('References')
        if f.with_suffix('.log').is_file():
            log=f.with_suffix('.log').read_text()
            assert not re.search(r'undefined (?:references|citations)|Overfull \\[hv]box|Missing character|^!',log,re.M|re.I)
    for p in [*M.glob('*.pdf'),S/'supplement.pdf',A/'EQ3_SENSITIVITY.pdf']:
        fonts=subprocess.check_output(['pdffonts',p],text=True).splitlines()[2:]
        assert fonts and all(line.split()[-5]=='yes' for line in fonts)
        assert len(subprocess.check_output(['pdfimages','-list',p],text=True).splitlines())==2

def test_same_times_decomposition():
    d=pd.read_csv(A/'COMMON_SUPPORT.csv')
    assert set(d.id)=={'CH4','D3','CB0','CN0'} and len(d)==96
    original=pd.read_csv(A/'TABLE7_RAW_J1_J2_DIAGNOSTIC.csv').set_index('id')
    for k,g in d.groupby('id'):
        assert sorted(g.permutation)==list(range(24)) and g.n_common.nunique()==1
        assert 0<g.n_common.iloc[0]<=min(original.loc[k,'B3_samples'],original.loc[k,'M1_samples'])
        for v in ['Ex','Ey','Ez','W','J']:
            np.testing.assert_allclose(g['M1_'+v]-g['B3_'+v],g['offset_'+v],atol=1e-14,rtol=0)
        np.testing.assert_allclose(g.offset_J,g.offset_Ex+g.offset_Ey+g.offset_Ez+g.offset_W,atol=1e-14,rtol=0)
        assert np.ptp(g.offset_J)>1e-5
        winners=[]
        for method in ('B3','M1'):
            a=g.nsmallest(2,method+'_J')
            assert a.permutation.iloc[0]==17
            winners.append(a.permutation.iloc[1])
            if k=='CH4':
                ratio=a[method+'_J'].iloc[1]/a[method+'_J'].iloc[0]
                assert f'{ratio:.3f}' in (M/'main.tex').read_text()
        assert winners[0]!=winners[1]
