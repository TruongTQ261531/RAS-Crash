from pathlib import Path
import zipfile,hashlib,subprocess,tempfile,shutil,difflib
root=Path(__file__).resolve().parents[1]
src=root.parent/'kmr_technical'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def archive(target,paths):
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(paths):
            info=zipfile.ZipInfo(p.relative_to(root).as_posix(),date_time=(2026,2,2,2,40,0))
            info.external_attr=(0o100755 if p.suffix=='.sh' else 0o100644)<<16
            z.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        for name in z.namelist():assert z.read(name)==(root/name).read_bytes()
def diff():
    out=['# Changes from kmr_technical','',
        'The unified diffs show the original and final line ranges. Only the active article and supplement sources are included. No publisher class, style, legacy table, or figure was edited.','','## Editorial decisions','',
        '* The original [1] and [9] DOI strings and PDF link targets were correct. Keep both and render each entire DOI in a single clickable box. Both S1 axes were already correct. The added sentence identifies the unchanged field column condition.',
        '* The screen-only pre-veto comparison is separate from Gated-B2 after veto. The new S3 table uses the stored matched trials. Repeated rotations, conditional errors and the additional Dual errors remain explicit.',
        '* The seven declarations are centralized. Author verification, third-party permissions and public deposit are still open.',
        '* Legacy unused fragments, stale compiled files and logs from the source workspace are excluded from the upload. The archive contains only active sources, bibliography files and three vector figures. All split and packaging changes are outside the frozen directory.','']
    for f in ['manuscript/main.tex','supplement/supplement.tex','manuscript/references.bib','manuscript/author_config.tex','supplement/tilt.tex']:
        p=src/f
        lines=list(difflib.unified_diff(p.read_text().splitlines() if p.exists() else [],(root/f).read_text().splitlines(),fromfile='kmr_technical/'+f if p.exists() else '/dev/null',tofile='kmr_submission_ready/'+f,n=1,lineterm=''))
        out+=['## '+f,'','~~~~diff',*lines,'~~~~','']
    (root/'audit/DIFF_FROM_KMR_TECHNICAL.md').write_text('\n'.join(out))
def clean():
    files=[p for d in ['manuscript','supplement'] for p in (root/d).iterdir() if p.suffix in ('.tex','.cls','.bst','.bib','.bbl') or p.name in ('stress_branch.pdf','trace_duality.pdf','layouts.pdf')]
    z=root/'KMR_Submission_LaTeX.zip'
    archive(z,files)
    with tempfile.TemporaryDirectory(dir=root) as t:
        with zipfile.ZipFile(z) as pack:pack.extractall(t)
        shutil.copyfile(root/'build.sh',Path(t)/'build.sh')
        s=subprocess.check_output(['bash','build.sh'],cwd=t,text=True)
        for f in ['manuscript/main.pdf','supplement/supplement.pdf','manuscript/main.bbl']:
            assert sha(Path(t)/f)==sha(root/f)
            s+=f+' identical '+sha(root/f)+'\n'
        (root/'audit/zip_rebuild.log').write_text(s)
        print(s)
    diff()
if __name__=='__main__':clean()
