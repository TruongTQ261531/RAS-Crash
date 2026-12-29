from pathlib import Path
s=Path('work/paper/supplement.tex').read_text()
def cut(a,b,new):
    global s
    i=s.index(a);s=s[:i]+new+'\n'+s[s.index(b,i):]
cut('The five classes',r'\newpage',r'''The residual fraction is $\|(I-P_R)R_\pi\|_F^2/\|R_\pi\|_F^2$ for centered $R=BD$ and its column projector $P_R$. It vanishes on the eight dihedral rows. Eight remaining rows lose the $X$ component and eight lose $Y$, giving respectively $X^2/(X^2+Y^2)$ and $Y^2/(X^2+Y^2)$. No row has zero transfer.

\textbf{Planar boundary.} Write $v=\omega_z^2$. The index 17 symmetric block has diagonal $(h/\rho,\rho h)$ and off-diagonal $v(\rho^{-1}-\rho)/2$. Index 22 negates it. Thus a wrong turn survives exactly when its signed trace is nonpositive and $h^2\ge v^2(\rho-\rho^{-1})^2/4$ at every sample. For $\rho=1/2$, $v=1$, $h=-2$ the two eigenvalues are $-4.177$ and $-0.823$. For $\rho=1,2,3$ the trace gains are $2,2.5,3.333$ and absolute cross couplings are $0,1.5,2.667$.

\textbf{Nonplanar boundary.} Always check trace and determinant. Index 17 has diagonal $((h-u)/\rho,\rho(h+u))$ and off-diagonal $(q/\rho-\rho p)/2$. The axial flips of $x$ and $y$ survive respectively for pure $x$ and $y$ rates with $h=0$. The diagonal reflections have determinant $u^2-h^2-(\rho p+q/\rho)^2/4\le0$. Equality requires $h=\omega_z=0$ and $X|\omega_y|=Y|\omega_x|$. Select the reflection with nonpositive trace. For a square and $(1,1,0)$, row 0132 gives eigenvalues $-2,0$ in the declared slot order. These are instantaneous tests, subject to trajectory consistency.

\textbf{Two faces.} Joint rotations preserve the centered affine column space. A wrong horizontal block violating semidefiniteness cannot occur in any full centrifugal tensor. For noiseless planar motion satisfying the theorem, the correct three-dimensional penalty is zero and each wrong joint turn has positive penalty somewhere.''')
cut('Use the rigid generator',r'\begin{center}',r'''The simulation rotates each perturbed triad measurement $f+\alpha\times r_i+\omega\times(\omega\times r_i)$ by an independent isotropic mounting rotation and adds Gaussian noise. Use 2 s rest then 4 s motion at 40 Hz, sinusoidal translation and signed squared-sine rates. Cross 24 lower permutations with five aspect ratios (0.5, 0.75, 1, 1.5, 2), three noise SDs (0.005, 0.03, 0.10 m\,s$^{-2}$), three angles (0, 1, 2 degrees), three offsets (0, 1.5, 3 mm) and five rate scales (0, 0.003, 0.04, 0.2, 0.8 rad\,s$^{-1}$). SNR is per-component rotational RMS divided by noise SD. Bins include the upper endpoint.''')
cut(r'\textbf{Sampling and timing.}',r'\newpage',r'''Before the veto, under the simulated angles through $2^\circ$ and rest subtraction, the error per attempt was $5/16200=0.0309\%$, conditional error $5/7854=0.0637\%$ and translation error $2/3240=0.0617\%$. Above SNR 1, zero errors occurred among 7316 original and 6793 revised acceptances. The replay is retrospective.

\textbf{Separate sensitivity check.} Entries count instantaneous crossings per 4096 draws at 3 m\,s$^{-2}$ with per-axis noise SD 0.00912 m\,s$^{-2}$ and a separate rest cutoff. Each triplet uses angle caps of 2, 2.5 and 3 degrees. These are contrast tests, not recording decisions. In the absence of noise and the rest term, opposite rotations at $2.1^\circ$ breach the $2^\circ$ slope every time.
\begin{center}\small
\begin{tabular}{lrrr|rrr}\toprule
Angle & \multicolumn{3}{c}{Isotropic axes}&\multicolumn{3}{c}{Opposite rotations}\\\midrule
\readtable{sensitivity.tex}
\bottomrule\end{tabular}
\end{center}''')
s=s.replace(r'\heading{S3\quad Stress design and recording integrity}',r'\heading{S3\quad Stress design and translation sensitivity}')
Path('supplement/supplement.tex').write_text(s)
