"""No generation of experimental conditions. Run from the review workspace."""
import csv,sys,zipfile,json,re,hashlib,subprocess,os
from pathlib import Path
from PIL import Image
from refcheck import verify,order,read
from verify_stress_counts import check,render
from check_tables import run,sha
root=Path(__file__).resolve().parents[1]
os.chdir(root)
out=Path('audit/FINAL_GATE_RECEIPT.json')
def file(x):return Path(x).read_text()
def pdfinfo(p,*args):return subprocess.check_output(['pdfinfo',*args,str(p)],text=True)
def pages(p):return int(re.search(r'Pages:\s+(\d+)',pdfinfo(p)).group(1))
def inspect_log(p):
    s=file(p)
    over=[float(x) for x in re.findall(r'Overfull \\hbox \(([.\d]+)pt',s)]
    warnings=[x for x in s.splitlines() if 'Warning:' in x]
    assert not re.search(r'(?im)^!|fatal error|undefined|Missing character|Rerun to get|Overfull \\vbox',s)
    assert max(over,default=0)<=2
    return dict(warnings=warnings,overfull_hbox_pt=over,underfull_hbox=s.count(r'Underfull \hbox'),underfull_vbox=s.count(r'Underfull \vbox'))
def gate(row):
    assert __debug__
    m=file('manuscript/main.tex');s=file('supplement/supplement.tex')
    conf=file('manuscript/author_config.tex')
    assert 'AUTHOR_CONFIRM' not in m.replace('\\','') and r'\confirm' not in m
    assert r'\blindedtrue' in conf and r'\newif\ifblinded' in conf
    for name in ['Funding','CompetingInterests','Ethics','DataAvailability','CodeAvailability','Contributions','AIDisclosure']:
        assert '\\Author'+name in m and r'\newcommand{\Author'+name+'}' in conf
        assert name in file('submission_packet/AUTHOR_SIGN_OFF.md')
    assert pages('submission_packet/AUTHOR_SIGN_OFF.pdf')==1
    assert file('HUMAN_SIGN_OFF.md')==file('submission_packet/AUTHOR_SIGN_OFF.md')
    assert 'pending confirmation' not in m
    assert r'Reflections across the $y$ and $x$ axes' in s and r'Reflections across the $y$ and $z$' not in s
    for j in range(2):
        g=[[-int(a==b and a!=j) for b in (0,1)] for a in (0,1)]
        assert [[x*(-1 if i==j else 1) for i,x in enumerate(r)] for r in g]==g
    assert all(x in m for x in [r'$d_{-}$',r'J_{(1)}^{(4)}',r'$r_{*}$',r'\sum_{i=0}^{t-1}',r'\sum_{t=0}^{N-h-1}',r'\beta=\lambda_{\min}'])
    assert all(x in s for x in [r'$v=1$',r'$100\rho/\|h\|$',r'\mathrm{rad\,s^{-2}}',r'\mathrm{m\,s^{-2}}'])
    assert not re.search(r'rad/s|\brads\b',s+m)
    assert 'RB0 &' in file('supplement/radius.tex')
    assert all(x+' &' in file('supplement/byrecord.tex') for x in ['D1','D2','D3','D4','CB0','CN0','TT0','RB0'])
    assert all(x+' &' in file('manuscript/labels.tex') for x in ['Car C1','Robot C1*'])
    assert len(file('supplement/duality.tex').splitlines())==24
    assert all(x.count('&')==11 for x in file('supplement/duality.tex').splitlines())
    assert re.findall(r'^\\bibitem.*\]\{(.*?)\}',file('manuscript/main.bbl'),re.M)==order
    b=read(Path('manuscript/references.bib'))
    refs=verify()
    assert list(csv.reader(open('audit/REF_30_AUDIT.csv')))==[list(map(str,x)) for x in refs]
    assert order[0]=='mag' and b[order[0]]['doi']=='10.1038/s41597-024-03917-6'
    assert order[8]=='smimu' and b[order[8]]['doi']=='10.1109/TIM.2026.3676210'
    links={line.split()[-1] for line in pdfinfo('manuscript/main.pdf','-url').splitlines() if 'Annotation' in line}
    for k,v in b.items():
        assert ('https://doi.org/'+v['doi'] if v.get('doi') else v['url']) in links,k
    assert sum('doi' in v for v in b.values())==28
    row['refs']=dict(Crossref=28,PMLR=1,JMLR=1,http_200=30,metadata_normalized_matches=30,full_text_certification=False)
    d=check()
    assert file('supplement/tilt.tex')==render(d)
    sec=m.split(r'\subsection{Selective error and tilt}')[1].split(r'\subsection')[0]
    assert all(t in sec for t in ['28/28','0/28','114 errors versus 7',r'16.3\times','9,072','254 errors','49 level','60 held tilt','145 pitch',r'3.4\times','75 for M1',r'2.9\times','88 for Dual','13 of 18','11 of 14'])
    row['stress']=d
    row['table_hashes']=run()
    assert row['table_hashes']==json.loads(file('audit/table_receipt.json'))
    for folder,name,n in [('manuscript','main',10),('supplement','supplement',4)]:
        p=folder+'/'+name
        assert pages(p+'.pdf')==n
        txt=subprocess.check_output(['pdftotext','-layout',p+'.pdf','-'],text=True)
        assert '??' not in txt and 'AUTHOR_CONFIRM' not in txt
        if n==10:
            for key in ['mag','smimu']:assert b[key]['doi'] in txt
            assert 'withheld for review' in txt and 'Gated-B2 made 254 errors' in txt
        else:
            assert all(pg.strip().endswith('S'+str(i+1)) for i,pg in enumerate(txt.split('\f')[:4]))
        imgs=sorted(Path('audit/pages').glob(name+'-*.png'))
        assert len(imgs)==n and all(Image.open(png).size==(1241,1754) and png.stat().st_mtime>=Path(p+'.pdf').stat().st_mtime for png in imgs)
        row[name]=dict(pages=n,rendered_at_dpi=150,sha256=sha(Path(p+'.pdf')),**inspect_log(p+'.log'))
    assert 'Warning--' not in file('manuscript/main.blg')
    assert re.findall(r'Pages:\s+(\d+)',file('audit/unblinded_build.log'))==['10','4']
    row['unblinded_template']=dict(pages=[10,4],**inspect_log('audit/unblinded.log'))
    log=file('audit/pytest.log')
    assert '11 passed, 2 deselected' in log and '2 passed' in log and 'failed' not in log
    row['pytest']=dict(original_passed=11,excluded_simulator_tests=['test_fresh_ledger','test_secondary_safeguard'],additional_stored_csv_passed=2)
    archive=Path('KMR_Submission_LaTeX.zip')
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for k in z.namelist():
            assert Path(k).suffix in ['.tex','.cls','.bib','.bbl','.bst','.pdf']
            assert z.read(k)==Path(k).read_bytes()
        row['zip_entries']=len(z.namelist())
    for f in ['manuscript/main.pdf','supplement/supplement.pdf','manuscript/main.bbl']:
        assert f+' identical '+sha(Path(f)) in file('audit/zip_rebuild.log')
    row['clean_rebuild']='byte-identical'
    row['zip_sha256']=sha(archive)
    assert Path('audit/VISUAL_REVIEW.md').is_file()
    row['visual_review']='14 pages at 150 dpi, see VISUAL_REVIEW.md'
    row['new_simulations']=0
    row['measurement_downloads']=0
    row['authorization']='Human approval required before release or submission'
if __name__=='__main__':
    row={'verdict':'HOLD'}
    try:
        gate(row)
    finally:
        try:
            subprocess.run([sys.executable,'-B','audit/preserve.py','after'],check=True)
            lock=json.loads(file('manifests/SHA256_PRESERVATION.json'))
            assert lock['before']==lock['after'] and lock['matched']=={'history':757,'kmr_technical':186}
            row['unchanged']=lock['matched']
        finally:out.write_text(json.dumps(row,indent=2))
    row['verdict']='READY_FOR_HUMAN_SIGN_OFF'
    out.write_text(json.dumps(row,indent=2))
    print(row['verdict'])
