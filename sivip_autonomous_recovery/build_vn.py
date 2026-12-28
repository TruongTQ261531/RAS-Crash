"""Build the Vietnamese reader copy. Requires Pandoc, Noto Sans and XeLaTeX."""
from pathlib import Path
import subprocess
s=Path('BAO_CAO.md').read_text()
s=s.replace('Không dùng góc quay',r'\clearpage'+'\n\n## Ánh xạ cảm biến và hệ quả vật lý\n\nKhông dùng góc quay').replace('## 3.',r'\begin{center}\includegraphics[width=.9\linewidth]{paper/layouts.pdf}\end{center}'+'\n\n## 3.')
s=s.replace('### Kiểm định',r'\clearpage'+'\n\n### Kiểm định').replace('Đạo hàm gyro DOT dùng',r'\begin{center}\includegraphics[width=.83\linewidth]{paper/response.pdf}\end{center}'+'\n\nĐạo hàm gyro DOT dùng')
s=s.replace('## 4.',r'\clearpage'+'\n\n## 4.')
s=s.replace('## 5.',r'\begin{center}\includegraphics[width=.76\linewidth]{paper/traces.pdf}\end{center}'+'\n\n## 5.')
s=s.replace('|---|---|---|','|----------------------|---------------------|-------------------------------------------------------|').replace('|---|---:|---:|---:|---:|','|----------|----------------:|-----------------:|-----------------:|------------------------------:|')
s=s.replace('**Trạng thái tiếp tục.**','**Trạng thái tiếp tục**')
body=subprocess.check_output(['pandoc','-f','markdown','-t','latex'],input=s.encode()).decode()
body=body.replace("→",r"$\rightarrow$").replace("−","$-$")
preamble=r'''\documentclass[10pt,a4paper]{article}
\usepackage[margin=19mm,headheight=14pt]{geometry}
\usepackage{fontspec,graphicx,booktabs,calc,array,longtable,xcolor,fancyhdr,titlesec,hyperref}
\setmainfont{Noto Sans}
\definecolor{ink}{HTML}{183D58}\definecolor{jade}{HTML}{00665E}
\hypersetup{hidelinks}
\titleformat{\section}{\color{ink}\Large\bfseries}{}{0pt}{}
\titleformat{\subsection}{\color{jade}\large\bfseries}{}{0pt}{}
\titleformat{\subsubsection}{\color{jade}\large\bfseries}{}{0pt}{}
\providecommand{\tightlist}{\setlength{\itemsep}{3pt}\setlength{\parskip}{1pt}}
\setcounter{secnumdepth}{-1}
\setlength{\parindent}{0pt}\setlength{\parskip}{5pt}
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\small\color{ink}\textbf{RAS-CRASH}\quad / \quad MAGF-ID}
\fancyhead[R]{\small\color{jade}Kiểm chứng thực nghiệm}
\fancyfoot[R]{\small\thepage}
\renewcommand{\arraystretch}{1.15}
\begin{document}\raggedright
'''
Path('paper/report_vn.tex').write_text(preamble+body+'\n'+r'\end{document}')
for _ in range(2):
    with open('paper/report_vn.compile.log','w') as f:
        subprocess.run(['xelatex','-interaction=nonstopmode','-halt-on-error','-output-directory=paper','paper/report_vn.tex'],stdout=f,check=True)
