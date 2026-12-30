"""Offline verification of both submissions and the signed-off study record."""
from pathlib import Path
import argparse, csv, gzip, hashlib, io, json, re, subprocess, sys, tarfile, zipfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from scipy.stats import binomtest
from audit.tables import generate, read
from audit.verify_45_refs import entries, norm
from audit.package import OUT, RESEARCH, DOCS, stage, compile_tex, research_files
from tempfile import TemporaryDirectory
from audit.verify_manski_and_c1 import verify as sensitivity
from experiments.lock import check, sha

def load(p):
    return json.loads(Path(p).read_text())

def command(*args):
    return subprocess.check_output(args, text=True)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def contains(text, *terms):
    for term in terms:
        assert term in text, term

def references(text):
    with open('audit/REF_45_AUDIT.csv') as f:
        rows = list(csv.DictReader(f))
    items = entries()
    assert len(rows) == len(items) == 45
    refs = text.split('References')[1]
    for i, (e, row) in enumerate(zip(items, rows), 1):
        assert (row['number'], row['key'], row['status']) == (str(i), e['ID'], 'MATCH')
        assert row['id'] == (e.get('doi') or e.get('eprint') or e['url'])
        assert re.fullmatch('[a-f0-9]{64}', row['sha256'])
        assert norm(row['title']) == norm(e['title']) and row['year'] == e['year']
        assert norm(row['first']) in norm(e['author'].split(' and ')[0])
        part = refs.split(f'[{i}] ')[1].split(f'[{i+1}] ')[0]
        if 'doi' in e:
            assert e['doi'] in re.sub(r'\s+', '', part), (i, e['doi'])
        if 'eprint' in e:
            assert e['eprint'] in re.sub(r'\s+', '', part)
    contains(refs,
             '2601.14872v3, November 2026', '[35] Gong, S., Wu, Y., Xu, J.',
             '33, 446–450 (2026)')
    assert 'ael31d' not in refs
    print('PASS 45 cited entries with online receipts, 41 ASCII DOIs')

def compare(actual, expected):
    if isinstance(expected, dict):
        assert actual.keys() == expected.keys()
        for k in actual:
            compare(actual[k], expected[k])
    else:
        np.testing.assert_allclose(actual, expected, rtol=1e-11, atol=0)

def numbers(main, supp):
    # Poppler can insert a space after an en dash at a column break.
    main=re.sub(r'(?<=\d)\s*–\s*(?=\d)','–',main)
    main=re.sub(r'(?<=\d)\s*×\s*(?=10−)',' × ',main)
    # Audit the sealed 50,000-draw receipt, without generating new draws.
    a, s = load('audit/NOISE.json'), sensitivity()
    assert a['n'] == 50000 and a['seed'] == 20261230
    k = a['kappa']
    assert round(k,4) == 89.3025
    compare(a['analytic_pre'], [2+4/k,5+k/2+.5/k])
    compare(a['ratio'],a['floor'][1]/a['floor'][0])
    assert [round(v,3) for v in a['analytic_pre']+a['floor']+[a['ratio'],a['ratio_se']]] == [
        2.045,49.657,13.523,64.880,4.798,0.014]
    for rule in ('M1_aniso','Dual_P2'):
        assert f"{s['jitter_'+rule+'_vs_GB2']:.8e}" == '1.43647227e-08'
    compare(s, load('audit/SENSITIVITY.json'))
    ratios = s['sensor_energy']['ratio']
    assert [round(float(v),4) for v in ratios] == [4.2253,3.7636]
    assert [round(float(v),2) for v in ratios] == [4.23,3.76]
    contains(main, '41,640', '74/79', '74/106', '74/115', '12/17', '62/62', '17/20', '11/14',
             f"{a['kappa']:.4f}", f"{a['ratio']:.3f}", 'SE 0.014',
             f"{s['stress_risk']:.1%}", f"{11/14:.1%}", f"{s['coverage_loss']:.2%}",
             f"{s['share_of_net_loss']:.2%}", f"{s['g_spec_turn']:.1%}",
             f"{ratios[0]:.2f} and {ratios[1]:.2f} times",
             f"p = {s['standard_M1_vs_GB2']:.4f}", f"p = {s['fisher_c1']:.6f}",
             f"p = {s['fisher_ground']:.5f}", f"p = {s['mcnemar_ground']:.6f}")
    for key in ('manski_all','manski_intact','cp_full_failure_scenario','cp_pitch'):
        lo, hi = s[key]
        digits = 1 if key == 'cp_pitch' else 2
        contains(main, f'{100*lo:.{digits}f}–{100*hi:.{digits}f}%')
    for k, p in s.items():
        if '_vs_' in k and k != 'standard_M1_vs_GB2':
            m, exponent = f'{p:.2e}'.split('e')
            contains(main, m + ' × 10−' + str(-int(exponent)))
    for x in s['stress_far'].values():
        contains(main, f'{x:.2%}')
    for first, second, factor in s['board'].values():
        contains(main, f'{first:.3f}', f'{second:.3f}', f'{factor:.2f}')
    contains(supp, str(a['seed']), f"{a['n']:,}", *(f'{x:.3f}' for x in a['analytic_pre']+a['floor']))
    print('PASS M1-A 4.798, SE 0.014 | Fisher 1.43647227e-8 | origin ratios 4.2253 and 3.7636')


def crosswalk():
    items={e['ID']:e for e in entries()}
    with open('audit/REF_45_AUDIT.csv') as f:
        receipts={r['key']:r for r in csv.DictReader(f)}
    pairs=load('audit/PUBLISHED_PAIRS.json')
    assert set(pairs)=={'toepl','vaswani'}
    for key,m in pairs.items():
        e=items[key]
        assert m['sha256']==receipts[key]['sha256']
        assert e['doi'].lower()==m['doi'].lower()
        assert e['title'].strip('{}')==m['title'] and e['year']==str(m['issued'][0])
        assert e['pages']==m['pages'].replace('-','--') and e.get('volume')==m['volume']
        assert (e.get('journal') or e['booktitle']) in m['venue']
        for (first,last),name in zip(m['authors'],e['author'].split(' and '),strict=True):
            assert name in (first+' '+last,last+', '+first)
    print('PASS both published records and ordered author lists')


def frozen():
    check()
    check('SIM_LOCK')
    base=load('manifests/BASE_A6DF342_SHA256.json')
    previous=load('manifests/POLISH_653B15F_SHA256.json')
    assert len(base)==104 and len(previous)==120
    for name,h in previous.items():
        if name.startswith(('src/','tests/','experiments/','results/','manifests/')) or name in (
                'audit/NOISE.json','audit/SENSITIVITY.json','audit/REF_45_AUDIT.csv',
                'audit/FIGURE_SHA256.txt','audit/tables.py','audit/figures.py'):
            assert sha(name)==h, name
            if not name.startswith('audit/'):
                assert base.get(name,h)==h, name
    for line in Path('audit/FIGURE_SHA256.txt').read_text().splitlines():
        h,name=line.split()
        assert sha(name)==h and len(command('pdfimages','-list',name).splitlines())==2
    tabs=generate()
    assert len(tabs)==11
    for file,expected in tabs.items():
        assert file.read_text()==expected, file
    for row in read('real_summary').itertuples():
        ci=binomtest(row.k,row.n).proportion_ci(.95,method='exact')
        np.testing.assert_allclose(ci,[row.lo,row.hi],rtol=0,atol=1e-11)
    print('PASS both study locks, frozen files, 11 table sources, exact intervals, two vector figures')


def preservation(original, polished, historical):
    for repo,rev,expected in [(original,'a6df342','BASE_A6DF342'), (original,'566b11d','BASE_566B11D'),
                              (polished,'653b15f','POLISH_653B15F')]:
        data=subprocess.check_output(['git','--no-optional-locks','-C',repo,'archive','--format=tar',rev])
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            got={p.name:digest(archive.extractfile(p).read()) for p in archive if p.isfile()}
        assert got==load('manifests/'+expected+'_SHA256.json'), rev
        print('PASS',rev,len(got),'tree SHA-256 digests')
    for repo,name,n in [(original,'SOURCE',262),(polished,'POLISH',325)]:
        prior=load('manifests/'+name+'_CHECKOUT_SHA256.json')
        live={digest(str(p.relative_to(repo)).encode()):sha(p) for p in repo.rglob('*') if p.is_file()}
        assert live==prior and len(live)==n, name
    assert command(sys.executable,'audit/preserve.py',historical).strip()=='2066 files'
    print('PASS 262 source and 325 editorial files including Git metadata, 2,066 historical files')


LEGACY=tuple('-'.join(x) for x in [('ras','crash'),('k','mrds')])
BAD=re.compile(r'pending|awaiting|await\s|unconfirmed|AUTHOR_CONFIRM|EDIT_BEFORE_UPLOAD|\?\?|ael31d|'
               +'|'.join(map(re.escape,LEGACY)),re.I)


def pdf_text(pdf):
    raw=command('pdftotext','-raw',pdf,'-')
    for t in [raw,command('pdftotext',pdf,'-'),command('pdftotext','-layout',pdf,'-')]:
        assert not BAD.search(t), (pdf,BAD.findall(t))
    pages=raw.rstrip('\f').split('\f')
    clean='\n'.join(re.sub(r'\n\d+\s*$','',p) for p in pages)
    clean=re.sub(r'(?<=[a-z])-\n(?=[a-z])','',clean)
    clean=' '.join(clean.split())
    assert not BAD.search(clean)
    return pages,clean


def paper(pdfdir,n):
    docs=[pdf_text(pdfdir/(doc+'.pdf')) for doc in DOCS]
    (pages,m),(suppages,s)=docs
    assert len(pages)==n and len(suppages) in ([4] if n==10 else [4,5])
    for first in (pages[0],suppages[0]):
        contains(' '.join(first.split()),'Tong Quang Truong','FPT University, Ho Chi Minh City, Vietnam.',
                 re.search(r'\\newcommand\{\\CorrespondingEmail\}\{([^}]+)\}',
                           Path('manuscript/author_config.tex').read_text())[1])
    if n==8:
        assert [int(k) for k in re.findall(r'\[(\d+)\] [A-Z]',pages[-1])]==list(range(24,46))
        assert pages[-1].startswith('[24]') and not re.search('Table |Fig. |Declarations|Conclusion',pages[-1])
    else:
        layout=command('pdftotext','-layout',pdfdir/'main.pdf','-')
        headings=re.findall(r'(?m)^\f?([1-9]) ([A-Z].*)',layout)
        source=re.findall(r'\\section\{([^{}]+)\}',Path('manuscript/main.tex').read_text())
        assert len(source)==6 and headings==[(str(i),t) for i,t in enumerate(source,1)]
        contains(m,'10.1088/1361-6501/ae131d','10.1109/TIM.2026.3676210')
    assert len(re.findall(r'Table \d+ [A-Z]',m))==(7 if n==10 else 3)
    assert len(re.findall(r'Table S\d+ [A-Z]',s))==(4 if n==10 else 8)
    contains(m,'Table 1 Correct/wrong releases','GSpec 7994/24 0/0 88/617 45/447',
             'Dual-P2 6537/0 2400/0','Robot (C2–C3, 0/27 C1) 41/41 [91.40, 100.00]',
             '360/432','24/24 [85.75, 100.00]','50/55 [80.05, 96.98]','26/26 [86.77, 100.00]',
             'OpenAI Codex (December 2026)','The author independently verified all derivations, code, numerical results, and citations and takes full responsibility for the content.')
    assert not re.search(r'(?<!\d)(?:400/0|100/0|11/41)\b',m)
    assert m.count('2400/0')==5
    for label in ('B3-g','M1','M1-A','Dual','Dual-P2'):
        assert re.search(r' '+label+r' \d+/\d+ 2400/0 ',m)
    contains(m if n==10 else s,'3 4/16 2/9 6/20 0/1 1.75e-05',
             'Vector RMSE (rad s−1 ) Vertical cosine ID Samples + − + − Choice',
             'TT1 19824 1.2721 0.2022 -0.979 0.970 −')
    contains(s,'Reflections across the y and x axes can also survive respectively for pure x and y rates because each flips a zero horizontal column.',
             'Turn 0 600/0 296/0 600/0 600/0 600/0 600/0',
             'coherent 0.00 1200/0 594/0 1200/0 1200/0 1200/0 1185/0',
             '2.045 and 49.657','13.523 and 64.880','4.798 (Monte Carlo SE 0.014)')
    assert 'y and z axes' not in s and '4.81' not in m+s
    declaration=m.split('Declarations')[1].split('References')[0]
    contains(declaration,'AI Use Declaration.', 'Section 4','OpenAI Codex','no generative imagery',
             'AI tools are not authors.','Funding. No funding was received','Competing interests.',
             'Author contributions (CRediT). Tong Quang Truong','Ethics approval. Not applicable.',
             'Data availability.', 'CC BY 4.0','2f2a8b1','MIT license','Code availability.',
             'included with this submission for peer review')
    references(m)
    numbers(m,s)
    print(f'PASS {n}+{len(suppages)} pages, author, disclosures, sensitive cells, S1, zero forbidden strings')


def scan_zip(path,expected):
    raw={f['sha256'] for f in load('manifests/DATA_PROVENANCE.json')['files'].values()}
    approved=load('manifests/POLISH_653B15F_SHA256.json')
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and sorted(z.namelist())==sorted(expected)
        for name in z.namelist():
            p=Path(name)
            assert not p.is_absolute() and '..' not in p.parts
            assert (name in ('LICENSE','.gitignore','SHA256SUMS') or p.suffix in
                    '.tex .bib .bst .cls .pdf .py .md .sh .ini .txt .json .sha256 .csv .gz'.split())
            data=z.read(name)
            assert data==expected[name] and digest(data) not in raw,name
            if p.suffix in ('.gz','.csv'):
                assert digest(data)==approved[name]
            if p.suffix=='.gz':
                data=gzip.decompress(data)
            if p.suffix=='.pdf':
                assert p.name in ('main.pdf','supplement.pdf','board.pdf','pitch.pdf')
                t=subprocess.check_output(['pdftotext','-','-'],input=data)
                assert not BAD.search(t.decode())
                data+=t
            else:
                data.decode('utf8')
            assert all(x.encode() not in (name.encode()+data).lower() for x in LEGACY), name
    print('PASS',path.name,len(expected),'entries, no original sensor data or legacy identifiers')


def verify_archives():
    for n in (10,8):
        folder=OUT/f'{n}_page'
        zpath=folder/f'SIViP_Submission_{n}p_LaTeX.zip'
        with TemporaryDirectory() as stage_dir, TemporaryDirectory() as extract_dir:
            d=Path(stage_dir)
            stage(d,n)
            inputs={str(p.relative_to(d)):p.read_bytes() for p in d.rglob('*') if p.is_file()}
            scan_zip(zpath,inputs)
            if n==8:
                contains((d/'main.tex').read_text(),'iicol','twocolumn')
            for tab in generate():
                assert tab.name in inputs
            clean=Path(extract_dir)
            assert not any(clean.iterdir())
            with zipfile.ZipFile(zpath) as z:
                z.extractall(clean)
            compile_tex(clean,n)
            for doc in DOCS:
                file=doc+'.pdf'
                assert (clean/file).read_bytes()==(folder/file).read_bytes(), (n,doc)
                if n==10:
                    assert (clean/file).read_bytes()==Path('manuscript' if doc=='main' else doc,file).read_bytes()
            print('PASS byte-identical rebuild of both PDFs after extraction')
        paper(folder,n)
    files=research_files()
    files['SHA256SUMS']=''.join(digest(v)+'  '+k+'\n' for k,v in files.items()).encode()
    scan_zip(OUT/'zenodo'/RESEARCH,files)
    with TemporaryDirectory() as d, zipfile.ZipFile(OUT/'zenodo'/RESEARCH) as z:
        z.extractall(d)
        subprocess.run(['sha256sum','-c','--quiet','SHA256SUMS'],cwd=d,check=True)


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--offline',action='store_true',help='Recipient verification without original worktrees or private correspondence')
    cli.add_argument('--source',type=Path,default=Path('../gyrofree_array_registration_sivip'))
    cli.add_argument('--polished',type=Path,default=Path('../gyrofree_array_registration_sivip_polish'))
    cli.add_argument('--historical',type=Path,default=Path('..') / ('RAS'+'-Crash'))
    cli.add_argument('--renders',type=Path,default=Path('audit/receipts/pages'))
    args=cli.parse_args()
    frozen()
    crosswalk()
    verify_archives()
    if not args.offline:
        pages=Path('audit/RENDER_SHA256.txt').read_text().splitlines()
        assert len(pages)==26
        for row in pages:
            h,png=row.split()
            assert sha(args.renders/png)==h,png
        print('PASS 26 reviewed PNG digests at 150 dpi')
        docs=OUT/'submission_docs'
        assert len((docs/'EMAIL_MIMU4444_COURTESY.txt').read_text().splitlines())==6
        assert 250<=len((docs/'COVER_LETTER.txt').read_text().split())<=350
        contains((docs/'UPLOAD_COMMANDS.txt').read_text(),'git push','Zenodo','author_config.tex')
        preservation(args.source,args.polished,args.historical)
        print('READY_TO_UPLOAD')
    else:
        print('PASS offline package verification')


if __name__=='__main__':
    main()
