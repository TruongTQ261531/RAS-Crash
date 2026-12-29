from pathlib import Path
import re
p=Path('manuscript/main.tex')
s=Path('work/paper/article.tex').read_text()
def cut(a,b,new):
    global s
    i=s.index(a)
    s=s[:i]+new+'\n'+s[s.index(b,i):]
s=s.replace(r'\input{numbers.tex}',r'''\input{numbers.tex}
\newcommand{\confirm}{\texttt{[AUTHOR\_CONFIRM]}}
\newcommand{\rs}{\ensuremath{\mathrm{rad\,s^{-1}}}}
\newcommand{\rss}{\ensuremath{\mathrm{rad\,s^{-2}}}}''')
cut(r'\abstract{',r'\keywords',r'''\abstract{Rotating the channel labels of a rectangular accelerometer array can preserve the affine fit while removing angular acceleration from its skew component. We derive the transfer into the horizontal trace for all 24 assignments of four corners and characterize the excitation needed to distinguish them. KMR-Select combines an affine residual with distance to a centrifugal tensor and withholds weak decisions using a translation bound. Under controlled common rotations it resolves \valJointA{} of \valJointA{} MAGF-ID orientations and \valJointB{} of \valJointB{} MIMU4444 orientations, all affine ties. In a retrospective replay the bound removes both false acceptances among \valTranslations{} translations at \valCover\% overall coverage. On six synchronized turntable runs a cyclic reassignment shared by all four rules reduces lower-face angular acceleration error by a median \valExtGain\%. Downstream vector rate error decreases on five runs, yet one sign reversal increases pooled error. Registration and signed rate recovery therefore require distinct checks.}''')
cut(r'\section{Related work}',r'\section{Skew--trace duality}',r'''\section{Related work}
\textbf{Inertial arrays.} Spatial reconstruction and rate estimation exploit rigid acceleration fields \cite{field,skog,naa}. Related measurement designs include distributed navigation \cite{yangchen,chang,lu} and vibration instrumentation \cite{nie}. The MAGF-ID opposite pairs in Libero and Klein \cite{smimu}, $\{12,9\}$, $\{5,11\}$, $\{7,15\}$ and $\{8,10\}$, agree with Fig.~\ref{layout}a,b. We compare explicit file interpretations without attributing a convention to other software. Separate problems include multi-IMU fault isolation \cite{de}, knowledge transfer \cite{distill}, virtual-frame placement \cite{tune} and integration truncation error \cite{gauge}. Jiang et al.~\cite{micro} use integrated acceleration to determine rate signs. We examine what registration leaves unresolved before integration.

\textbf{Calibration.} Consider continuous geometry estimation \cite{carl,unc,yang}. In an unconstrained affine model $Y=RH^\top$, every common face symmetry gives $PR=RL$ for an invertible $L$. Thus $PY=R(HL^\top)^\top$. Even allowing free positions can absorb a permutation by assigning each stream its fitted position. That fit alone does not identify a discrepancy relative to a named drawing. Conversely, known invertible motion allows $R=YH^{-\top}$ and direct comparison to nominal slots. This ambiguity concerns an unrestricted field, not every calibrated experiment.

\textbf{Unlabeled observations.} Shuffled regression, sparse permutations and finite transformations motivate discrete recovery \cite{pan,slaw,peng,icml}. Generic designs \cite{unlab,liang}, Toeplitz designs \cite{toepl}, low-rank recovery \cite{upca}, and cross-channel subspaces \cite{koka,cross} impose different structure. For an exact cuboid, a whole symmetry group preserves the spatial fit even under noise. Table~\ref{tab:scope} distinguishes recovery of an assignment from detecting shuffled observations \cite{detect}.

\begin{table*}[t]
\caption{Operations compared with the present registration test.}\label{tab:scope}
\centering\small
\begin{tabular}{@{}p{.24\textwidth}p{.31\textwidth}p{.41\textwidth}@{}}\toprule
Setting & Prior operation & Distinction here\\\midrule
Array likelihood \cite{skog} & Eliminate nuisance terms for given offsets & Change the offsets assigned to each stream.\\
Geometry \cite{carl,unc} & Estimate continuous parameters & Test discrete alternatives to a nominal map.\\
Spectral matching \cite{spectral} & Match points and recover rigid pose & Remove a common force and test tensor spectra.\\
Unlabeled sensing \cite{unlab,liang} & Generic measurement designs & Enumerate exact symmetries of a fixed rectangle.\\
Symmetric array \cite{smimu} & Opposite-corner pairing & Predict signed transfer for every assignment.\\
\bottomrule\end{tabular}
\end{table*}
''')
cut(r'\textbf{Theorem.}',r'\section{KMR-Select}',r'''\textbf{Theorem.} For aligned rectangular corners under pure $z$ rotation and arbitrary common translation, the true assignment uniquely satisfies both the affine and horizontal negative-semidefinite tests if the samples contain nonzero rate and both signs of $h$. On a square these conditions are also necessary. In continuous time a differentiable rate with both derivative signs cannot vanish everywhere.

\emph{Proof.} Write $v=\omega_z^2$, so $G=-vI+hJ$ with $J$ the positive quarter-turn generator. The eight dihedral orderings preserve the opposing pairs. The other sixteen break the pair-sum identity, which remains broken after any invertible $G$ since $\det G=v^2+h^2$. Identity gives $-vI$ in the symmetric part. A half-turn gives $vI$, requiring a nonzero rate to exclude it. Axis reflections give determinant $-v^2-h^2$. Diagonal reflections give opposite diagonal signs when $h\ne0$. Finally the quarter-turn traces are $\pm(\rho+\rho^{-1})h$. Each is positive somewhere. On a square their symmetric parts are exactly $\pm h I$, so a missing sign leaves one admissible. This proves necessity as well. \hfill$\square$

At steady nonzero spin a square admits both quarter-turns. A nonsquare rejects both because the symmetric off-diagonal is nonzero at zero trace. In three dimensions one must test both eigenvalues (Supplement S1). For example, constant spin about $x$ gives $G=\mathrm{diag}(0,-\omega_x^2)$, unchanged by reflecting the first coordinate. Sampling $\omega_z=\sin t$ only at multiples of $\pi$ leaves a half-turn tie despite opposite derivative signs.
''')
s=s.replace('For a measured symmetric matrix',r'\textbf{Computational lemma.} For a symmetric matrix').replace('The von Neumann trace inequality','Spectral alignment by the von Neumann trace inequality (equivalently the Hoffman--Wielandt bound \\cite{hoff})')
cut(r'When $\mu^*>0$',r'\subsection{Decision rule}',r'''The centrifugal cone is nonconvex. Adding its diagonal elements with spectra ordered as $(0,-1,-1)$ and $(-1,0,-1)$ gives $(-1,-1,-2)$ outside the cone. The projected matrix is unique exactly when $\mu^*=0$ or $\lambda_1>\lambda_2$, since a positive optimum uses any leading unit axis. For $\mathrm{diag}(2,2,-5)$ a circle of axes gives $\mu^*=1.5$ and squared distance 28.5.

The horizontal cone is closed and convex. Clipping eigenvalues $\gamma_1\ge\gamma_2$ at zero gives $d_-^2=[\gamma_1]_+^2+[\gamma_2]_+^2$. For clipped eigenvalues $a\ge b$, take $\omega_z^2=-a$ and horizontal squared norm $a-b$ along the leading axis to realize the projected block.
''')
cut('Even pure translation',r'\section{Evidence and timing}',r'''Use $\tilde a_i$ after removing each triad's mean specific force at rest, then filtering. This removes static gravity and bias. Gravity changes due to tilt remain. Under pure translation with fixed misalignment and noiseless measurements, $\tilde a_i=R_i f_{\rm dyn}$. For rotations within $\theta\le2^\circ$ the measured mean $\bar f$ projects onto the input direction by at least $\cos\theta\,\|f_{\rm dyn}\|$. Hence
\begin{align}
 \|\Delta A_t\|_F^2
 &=8(\|f_{\rm dyn}\|^2-\|\bar f\|^2)\nonumber\\
 &\le8\tan^2\theta\,\|\bar f\|^2 .
\end{align}
M1 also requires one second in total with
\[
 \|\Delta A_t\|_F>\tau_{\rm stat}
 +\sqrt8\tan(2^\circ)\|\bar f\|.
\]
The original rest cutoff $\tau_{\rm stat}$ is empirical. This retrospective veto only withholds assignments. Equal opposite rotations about a perpendicular axis attain equality in (3). The chord $2\sin(\theta/2)$ bounds one sensor's displacement from the input. Using it in place of the tangent changes the reference norm. Neither mounting tolerance nor the noisy bound is certified in the field (Supplement S3).
''')
cut(r'\textbf{Recording history.}',r'\textbf{Stress design.}',r'''MAGF-ID \cite{mag} supplies four development runs (D1--D4), two exposed groups of twelve and six, and six historical excerpts excluded here (S4). We added eight turntable and six C1 trials. The turntable uses MC1 and a MEMSense IMU3025. C1 and MC1 span $160\times115\times150$ mm. We used eight corners and checked the ninth file separately. All primary records use full common support.

We resample DOTs at 8333 microseconds and center at 2--10 s. Four C1 robot clocks lack common rest. Their exploratory alignment matches ends to DOT 10 and refines lags within 0.4 s by acceleration. These runs stay outside primary evidence. External alignment maximizes acceleration cosine over 12--20 s within $\pm5$ s at 10 ms then 1 ms resolution. Require an interior peak of at least 0.50 with margin 0.05 beyond 50 ms. We differentiate filtered external rate on overlapping times only, filter rate products after multiplication, and check the median upper gyros separately. Gain is one minus selected over drawing RMSE.
''')
cut('Write $W_',r'\subsection{Does registration',r'''Adding a constant $c_0$ to both B3 costs gives the prediction $r_* = 1+(r_3-1)/(1+c_0/J_1^{(3)})$. We test this model using the difference of the two winning costs for $c_0$. No recording has constant offsets across the 24 permutations. In Table~\ref{parts} the winners agree but the runners-up change. On CH4 and D3 the dominant affine error is horizontal. Tilt, flex and vibration cannot be separated by these residuals. The diagnostic margin $m=(J_2-J_1)/\hat\sigma^2$ cancels a common offset at fixed noise variance. We use mean squared spatially centered rest acceleration per scalar channel. Neither margin replaces 1.50.

\begin{table*}[t]
\caption{Best and second costs in $10^{-3}$ m$^2$ s$^{-4}$, observed ratios, common-offset prediction and diagnostic margins. D3 is the earlier development run named C1.}\label{parts}
\centering\small
\begin{tabular}{lrrrrrrrrr}\toprule
ID&B3 best&B3 next&M1 best&M1 next&$r_3$&$r_M$&$r_*$&$m_3$&$m_M$\\\midrule
\readtable{offsets.tex}
\bottomrule\end{tabular}
\end{table*}
''')
s=s.replace('The median paired vector gain', 'MC1 is rectangular, with both derivative signs observed on every run. The square steady-spin ambiguity does not describe these complete records. The median paired vector gain')
cut(r'\section{Discussion}',r'\section{Conclusion}',r'''\section{Discussion}
The affine control recovers all 18 historical lower targets. Centrifugal compatibility matters most in a common rotation. Repeated orientations are dependent. Ten MIMU4444 runs share a board. Turntable errors cannot be extrapolated to flexible car mounts.

Exactly $S(\omega)=S(-\omega)$. Even a sign switch at a zero preserves the tensor, although it can break differentiability. Signed acceleration constrains changes of branch. Direction at constant spin still requires an anchor. TT1 illustrates the consequence of this symmetry, without identifying the cause of convergence to a particular branch.
''')
cut(r'\backmatter',r'\begingroup',r'''\backmatter
\section*{Declarations}
\textbf{Funding.} \confirm

\textbf{Competing interests.} \confirm

\textbf{Ethics approval and consent to participate.} Not applicable to this secondary instrument analysis. No participants were recruited. \confirm

\textbf{Data availability.} MAGF-ID \cite{mag}, CC BY 4.0, \url{https://doi.org/10.6084/m9.figshare.26927089.v1}. MIMU4444 measurements accompany the Carlsson et al. repository \cite{carl} at revision 2f2a8b1. The root MIT notice covers software. Recording rights require confirmation. \confirm

\textbf{Code availability.} Offline bundle and verification script prepared. Archive link \confirm

\textbf{Author contributions.} \confirm

\textbf{Generative AI.} OpenAI Codex (GPT-6) assisted with drafting, implementation and numerical checks. Code renders the figures deterministically from geometry and data. No generated imagery is used. Human review and responsibility \confirm
''')
s=s.replace('rad/s$^2$',r'\rss{}').replace('rad/s',r'\rs{}').replace('m/s$^2$',r'm\,s$^{-2}$').replace(r'\bibliography{sources}',r'\bibliography{references}')
s=s.replace('M1 with', 'M1 with')
s=s.replace('Accepted MAGF-ID assignments support','Accepted M1 assignments support')
s=s.replace('keeping each','keeping each')
p.write_text(s)
keys=set(x for a in re.findall(r'\\cite\{([^}]+)\}',s) for x in a.split(','))
lines=[r for r in Path('audit/ALL_VERIFIED.bib').read_text().splitlines() if r.split('{')[1].split(',')[0] in keys]
assert len(lines)==len(keys)
Path('manuscript/references.bib').write_text('\n'.join(lines)+'\n')
print(len(lines))
