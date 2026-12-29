#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p paper
cat > paper/header.tex <<'TEX'
\usepackage{graphicx,xcolor,titlesec,fancyhdr}
\definecolor{navy}{HTML}{17435C}
\definecolor{accent}{HTML}{006454}
\titleformat{\section}{\Large\bfseries\color{navy}}{}{0pt}{}
\titleformat{\subsection}{\large\bfseries\color{accent}}{}{0pt}{}
\titlespacing*{\section}{0pt}{0pt}{5pt}
\titlespacing*{\subsection}{0pt}{6pt}{3pt}
\setlength{\parskip}{4pt}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small\color{navy}RAS-Crash\enspace / \enspace KMR-Select}
\fancyhead[R]{\small\color{navy}Kiểm toán kỹ thuật}
\fancyfoot[R]{\small\thepage}
\setlength{\headheight}{16pt}
\AtBeginEnvironment{longtable}{\small}
\emergencystretch=3em
TEX
python - <<'PY'
from pathlib import Path
s=Path('BAO_CAO.md').read_text()
s=s.replace('## 2.',r'\newpage'+'\n\n## 2.').replace('## 4.',r'''\begin{center}\includegraphics[width=.89\linewidth]{results/degradation.pdf}\end{center}
\newpage

## 4.''')
s=s.replace('−',r'\ensuremath{-}').replace('|---|---:|---:|---:|---:|','|-----------------------------|--------------:|-------:|---------:|---------------------:|',1)
s=s.replace('Số bản ghi cải thiện so với bản vẽ','Thắng bản vẽ').replace('RMSE gộp bản vẽ','Gộp bản vẽ').replace('RMSE gộp sau gán','Gộp sau gán').replace('RMSE TT1 sau gán','TT1 sau gán')
s+=r"""
\begin{center}\includegraphics[width=.97\linewidth]{manuscript/stress_branch.pdf}\end{center}
"""
Path('paper/vi.md').write_text(s)
PY
pandoc paper/vi.md --standalone --pdf-engine=xelatex -V geometry:margin=19mm -V papersize:a4 -V mainfont="Noto Sans" -V fontsize=10pt -V colorlinks=true -H paper/header.tex -o BAO_CAO.pdf
pdfinfo BAO_CAO.pdf |grep Pages
pdftoppm -scale-to 480 -png BAO_CAO.pdf paper/vn
python - <<'PY'
from PIL import Image
from pathlib import Path
pics=[Image.open(f) for f in sorted(Path('paper').glob('vn-*.png'))]
o=Image.new('RGB',(345*len(pics),485),'#ddd')
for i,p in enumerate(pics):o.paste(p,(345*i,0))
o.save('results/vn.png')
PY
