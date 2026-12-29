from package import root,sha,archive
import json,subprocess
assert json.loads((root/'audit/FINAL_GATE_RECEIPT.json').read_text())['verdict']=='READY_FOR_HUMAN_SIGN_OFF'
manifest=root/'manifests/OUTPUT_SHA256.txt'
bundle=root/'KMR_Human_Review.zip'
checks=root/'downloads.sha256'
files=sorted(p for p in root.rglob('*') if p.is_file() and p not in (manifest,bundle,checks) and not any(z.startswith('.') or z=='__pycache__' for z in p.relative_to(root).parts))
def save(p,listing):
    p.write_text(''.join(f'{sha(f)}  {f.relative_to(root)}\n' for f in listing))
    subprocess.run(['sha256sum','--quiet','-c',str(p)],check=True,cwd=root)
save(manifest,files)
archive(bundle,files+[manifest])
save(checks,[bundle,root/'KMR_Submission_LaTeX.zip',manifest,root/'manuscript/main.pdf',root/'supplement/supplement.pdf'])
print(len(files),'files verified')
