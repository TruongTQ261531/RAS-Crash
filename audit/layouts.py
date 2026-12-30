"""Build either journal layout in an empty directory from the same sources."""
from pathlib import Path
import re, shutil


def stage(d, pages):
    assert pages in (8,10) and not any(d.iterdir())
    for folder in ('manuscript','supplement'):
        for p in Path(folder).iterdir():
            if p.suffix in ('.tex','.bib','.cls','.bst'):
                dest=d/p.name
                if dest.exists():
                    assert dest.read_bytes()==p.read_bytes()
                else:
                    shutil.copyfile(p,dest)
    (d/'figures').mkdir()
    for name in ('pitch.pdf','board.pdf'):
        shutil.copyfile(Path('manuscript/figures',name), d/'figures'/name)
    if pages==8:
        compact(d)


def swap(t,a,b):
    assert a in t,a
    return t.replace(a,b)
def compact(d):

    p=d/'main.tex'
    s=p.read_text()
    s=swap(s,'pdflatex,sn-mathphys-num','pdflatex,sn-mathphys-num,iicol')
    s=swap(s,'margin=25mm','hmargin=25mm,vmargin=28mm,twocolumn')
    s=swap(s,r'\maketitle',r'\maketitle\setlength{\emergencystretch}{1em}')
    for k in ['pitch','flow','margins','rates']:
        s=swap(s,r'\input{'+k+'}','')
    for a,b in [(r'Table~\ref{tab:pitch}',r'S3'),(r'Tables~\ref{tab:flow}--\ref{tab:strata}',r'S4 and Table~\ref{tab:strata}'),(r'Table~\ref{tab:margins}',r'S4'),(r'Table~\ref{tab:rates}',r'S4')]:
        s=swap(s,a,b)
    for k in ['fair','overall','strata']:
        tab=d/(k+'.tex')
        tab.write_text(tab.read_text().replace('{table}', '{table*}').replace('[htbp]','[t]'))
    s=s.replace('{figure}', '{figure*}').replace('[htbp]','[t]')
    s=swap(s,r'\mbox{\href{https://doi.org/#1}{\nolinkurl{#1}}}',r'\href{https://doi.org/#1}{\nolinkurl{#1}}')
    s=swap(s,r'\mu^*=[-(\lambda_2+\lambda_3)/2]_+,\qquad',r'\mu^*=[-(\lambda_2+\lambda_3)/2]_+,\]\[')
    s=swap(s,r'\bar f_{\rm dyn}(t)}_2,\qquad',r'\bar f_{\rm dyn}(t)}_2,\end{equation}\[')
    s=swap(s,r'\label{eq:gate}'+'\n'+r'\end{equation}',r'\]')
    s=swap(s,r'\norm{A_t}_F>',r'\label{eq:gate}\norm{A_t}_F>')
    s=swap(s,r'\norm{R_\pi\Delta^\top}_F^2',r'\begin{aligned}\norm{R_\pi\Delta^\top}_F^2&')
    s=swap(s,r'\ge\beta\norm{\Delta}_F^2 .',r'\\ &\ge\beta\norm{\Delta}_F^2 .\end{aligned}')

    # In two columns a spanning float usually starts on the next page.
    # Queue the first result pair ahead of the paragraph that cites it.
    fig1=re.search(r'\\begin\{figure\*\}.*?\\end\{figure\*\}',s,re.S).group()
    s=swap(s,fig1,'')
    s=swap(s,r'\input{fair}','')
    marker=r'\subsection{Common preprocessing and decision gates}'
    s=swap(s,marker,r'\input{fair}'+'\n'+fig1+'\n'+marker)
    s=swap(s,r'\maketitle',r'\renewcommand{\dbltopfraction}{.84}\maketitle')
    fig2=re.findall(r'\\begin\{figure\*\}.*?\\end\{figure\*\}',s,re.S)[1]
    block=r'\input{overall}'+'\n'+r'\input{strata}'
    s=swap(s,block,'')
    s=swap(s,fig2,'')
    marker=r'\paragraph{Single and joint searches.}'
    s=swap(s,marker,block+'\n'+fig2+'\n'+marker)
    s=swap(s,r'\setlength{\bibsep}{.25em}',r'\setlength{\bibsep}{.15em}')
    p.write_text(s)
    q=d/'supplement.tex'
    s=swap(q.read_text(),'margin=23mm','margin=18mm')
    s=swap(s,r'\maketitle',r'\maketitle\small\setlength{\intextsep}{7pt}\setlength{\textfloatsep}{7pt}')
    s=s.replace(r'\clearpage','')
    for para,tab in [('Scale of the planar test.','pitch'), ('Controlled labels.','flow'),
                     ('Board and sign replay.','margins')]:
        header=r'\paragraph{'+para+'}'
        s=swap(s,header,r'\input{'+tab+'}'+'\n'+header)
    s=swap(s,r'\end{document}',r'\input{rates}'+'\n'+r'\end{document}')
    q.write_text(s)
