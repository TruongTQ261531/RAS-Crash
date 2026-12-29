# Changes from kmr_technical

The unified diffs show the original and final line ranges. Only the active article and supplement sources are included. No publisher class, style, legacy table, or figure was edited.

## Editorial decisions

* The original [1] and [9] DOI strings and PDF link targets were correct. Keep both and render each entire DOI in a single clickable box. Both S1 axes were already correct. The added sentence identifies the unchanged field column condition.
* The screen-only pre-veto comparison is separate from Gated-B2 after veto. The new S3 table uses the stored matched trials. Repeated rotations, conditional errors and the additional Dual errors remain explicit.
* The seven declarations are centralized. Author verification, third-party permissions and public deposit are still open.
* Legacy unused fragments, stale compiled files and logs from the source workspace are excluded from the upload. The archive contains only active sources, bibliography files and three vector figures. All split and packaging changes are outside the frozen directory.

## manuscript/main.tex

~~~~diff
--- kmr_technical/manuscript/main.tex
+++ kmr_submission_ready/manuscript/main.tex
@@ -6,3 +6,3 @@
 \input{numbers.tex}
-\newcommand{\confirm}{\texttt{[AUTHOR\_CONFIRM]}}
+\input{author_config.tex}
 \newcommand{\rs}{\ensuremath{\mathrm{rad\,s^{-1}}}}
@@ -13,4 +13,4 @@
 \title[Skew and trace in a permuted array]{When angular acceleration appears in the trace of an accelerometer array}
-\author{\fnm{Author information} \sur{withheld for review}}
-\abstract{A common quarter-turn of two rectangular accelerometer faces can preserve an affine fit while transferring angular acceleration from skew to trace. We derive this transfer for all 24 corner assignments and compare affine and centrifugal constraints under matched rejection rules. Both selective tensor rules resolve all 112 controlled joint rotations on 28 recordings where affine scores tie. In 16,200 new simulations the translation veto removes seven erroneous decisions at a cost of 916 correct ones. Combining lower-face and full-array costs recovers 68 correct decisions without observed additional errors in this design. A gated affine alternative makes one error. Continuous pitch exposes residual sensitivity even within the assumed mounting tolerance. Ten recordings on one MIMU4444 board retain their nominal assignments. On six synchronized turntable recordings, registration improves median angular acceleration error but one rate estimate converges to the opposite sign. A retrospective two-start check reduces pooled vector rate error from 0.531 to 0.141 rad/s. The results distinguish geometry, excitation and branch choice as separate limits on rate recovery.}
+\PaperAuthors
+\abstract{A common quarter-turn of two rectangular accelerometer faces can preserve an affine fit while transferring angular acceleration from skew to trace. We derive this transfer for all 24 corner assignments and compare affine and centrifugal constraints under matched rejection rules. Both selective tensor rules resolve all 112 controlled joint rotations on 28 recordings where affine scores tie. In 16,200 new simulations the translation veto removes seven erroneous decisions at a cost of 916 correct ones. Combining lower-face and full-array costs recovers 68 correct decisions without observed additional errors in this design. A gated affine alternative makes one error. Continuous pitch exposes residual sensitivity even within the assumed mounting tolerance. Ten recordings on one MIMU4444 board retain their nominal assignments. On six synchronized turntable recordings, registration improves median angular acceleration error but one rate estimate converges to the opposite sign. A retrospective two-start check reduces pooled vector rate error from 0.531 to 0.141~\rs{}. The results distinguish geometry, excitation and branch choice as separate limits on rate recovery.}
 \keywords{Inertial sensor arrays, angular acceleration, discrete registration, selective decisions}
@@ -95,3 +95,3 @@
 
-The horizontal negative-semidefinite cone is closed and convex. Clipping eigenvalues $\gamma_1\ge\gamma_2$ at zero gives $d_-^2=[\gamma_1]_+^2+[\gamma_2]_+^2$. For clipped eigenvalues $a\ge b$, take $\omega_z^2=-a$ and horizontal squared norm $a-b$ along the leading axis to realize the projected block.
+The horizontal negative-semidefinite cone is closed and convex. Clipping eigenvalues $\gamma_1\ge\gamma_2$ at zero gives $d_{-}^2=[\gamma_1]_+^2+[\gamma_2]_+^2$. For clipped eigenvalues $a\ge b$, take $\omega_z^2=-a$ and horizontal squared norm $a-b$ along the leading axis to realize the projected block.
 
@@ -107,3 +107,3 @@
 
-B1 uses the isolated 13--19 s shake and affine residual. B2 uses the selected full-record samples and affine residual only. B3 uses just four lower accelerometers and $d_-$. M1 uses all eight corners and $d_{\mathcal C}$. B1 and B2 take the minimum except for ties or empty support. The selective methods withhold ambiguous labels. B3 computes its own excitation from the four allowed channels. All decisions exclude gyro and external reference measurements.
+B1 uses the isolated 13--19 s shake and affine residual. B2 uses the selected full-record samples and affine residual only. B3 uses just four lower accelerometers and $d_{-}$. M1 uses all eight corners and $d_{\mathcal C}$. B1 and B2 take the minimum except for ties or empty support. The selective methods withhold ambiguous labels. B3 computes its own excitation from the four allowed channels. All decisions exclude gyro and external reference measurements.
 
@@ -137,3 +137,3 @@
 
-For lower-face checks the historical comparator is cycle 17 on exposed MAGF-ID and identity on ten recordings of the eight corners of one MIMU4444 board \cite{carl}. The original replay tested all 24 lower orders. New methods score the recording once and check equivariance under an additional permutation. For joint checks we reindex both faces in each of four common orientations after applying the comparator. These transformations preserve the affine column space. Count one success per recording only if all four are recovered.
+Lower-face targets are cycle 17 on exposed MAGF-ID and identity on ten runs using eight corners of one MIMU4444 board \cite{carl}. The original replay tested all 24 lower orders. New methods score the recording once and check equivariance under an additional permutation. For joint checks we reindex both faces in each of four common orientations after applying the comparator. These transformations preserve the affine column space. Count one success per recording only if all four are recovered.
 
@@ -148,3 +148,3 @@
 \begin{table*}[t]
-\caption{Counts in the order identity / cycle 17 / index 1 / withheld. The robot C1 analysis is exploratory. MIMU4444 has no designated initialization shake.}\label{counts}
+\caption{Counts in the order identity / cycle 17 / index 1 / withheld. This table covers the four core rules across cohorts, while Table~\ref{inj} compares GB2, Dual, location LS and spectral matching by recording. The robot C1 analysis is exploratory. MIMU4444 has no designated initialization shake.}\label{counts}
 \centering\begin{tabular}{lrrrrr}\toprule
@@ -201,8 +201,10 @@
 \subsection{Selective error and tilt}
-The veto followed five observed errors. Replaying those draws removed all five but lost 900 correct decisions (S3). We froze the rules before generating fresh draws from the same factorial design (seed 8149913 with aspect index). M1 lost 916 correct decisions to remove seven errors. Dual recovered 68 without a new observed error (Table~\ref{mon}). Gated-B2 made one error versus zero for M1 (one discordance, exact two-sided sign $p=1$). Thus much of the apparent safety gain over B2 comes from withholding. Zero in 16,200 gives an illustrative two-sided 95\% exact upper limit of 0.023\% under iid sampling. The fixed grid gives no such field guarantee.
-
-Across seven angles, random axes or opposite vertical rotations by side and three attitudes, Dual made 88 errors versus 75 for M1 in 9,072 matched trials. With a fixed $10^\circ$ tilt after an omitted transition, paired errors of $2.5^\circ$ let 212/216 through the veto but none through Dual. Random axes gave six false releases at $5^\circ$ (Fig.~\ref{risk}). Continuous pitch from zero to $10^\circ$ and back at 0.5 Hz includes changing gravity and true rotational terms. Even at $2^\circ$ on random axes, Dual misassigned 13 of 18 acceptances in 216 attempts, versus 11 of 14 for M1. Equation (3) addresses pure translation only.
+Designed after five errors, the veto removed them at a cost of 900 correct decisions in replay (S3). On fresh draws after locking the rules (seed 8149913 with aspect index), M1 lost 916 correct decisions to eliminate seven errors. Dual recovered 68 without observed errors (Table~\ref{mon}). Gated-B2 made one error versus zero for M1 (one discordance, exact two-sided sign $p=1$). Thus much of the apparent safety gain over B2 comes from withholding. Zero in 16,200 gives an illustrative two-sided 95\% exact upper limit of 0.023\% under iid sampling. The fixed grid gives no such field guarantee.
+
+Three contrasts isolate the role of centrifugal compatibility. M1 resolved 28/28 joint challenges by recording versus 0/28 for Gated-B2 (affine ties), and before the veto the screened affine rule made 114 errors versus 7 for M1 ($16.3\times$). On 9,072 matched stress trials, Gated-B2 made 254 errors (49 level, 60 held tilt, 145 pitch), $3.4\times$ the 75 for M1 and $2.9\times$ the 88 for Dual (S3).
+
+Mount errors spanned $1^\circ$--$5^\circ$ about random axes or opposite vertical directions by side. With a fixed $10^\circ$ tilt after an omitted transition, paired errors of $2.5^\circ$ let 212/216 through the veto but none through Dual. Random axes gave six false releases at $5^\circ$ (Fig.~\ref{risk}). Continuous pitch from zero to $10^\circ$ and back at 0.5 Hz includes changing gravity and true rotational terms. Even at $2^\circ$ on random axes, Dual misassigned 13 of 18 acceptances in 216 attempts, versus 11 of 14 for M1. Equation (3) addresses pure translation only.
 
 \subsection{Recovering compressed margins}
-Adding $c_0$ to both leading B3 costs predicts $r_* = 1+(r_3-1)/(1+c_0/J_{(1)}^{(4)})$. Estimate $c_0$ by the winning cost difference. The runners-up actually change on all four examples, even on intersected sample sets. On CH4 the horizontal affine residual accounts for 36.22 of 43.11 in $10^{-3}$ m$^2$ s$^{-4}$. Dual restores CH4, D3 and CN0. CB0 already passes M1 (Table~\ref{parts}). Different runners-up mean $r_G$ need not equal $\sqrt{r_3 r_M}$.
+Adding $c_0$ to both leading B3 costs predicts $r_{*} = 1+(r_3-1)/(1+c_0/J_{(1)}^{(4)})$. Estimate $c_0$ by the winning cost difference. The runners-up actually change on all four examples, even on intersected sample sets. On CH4 the horizontal affine residual accounts for 36.22 of 43.11 in $10^{-3}\,\mathrm{m^2\,s^{-4}}$. Dual restores CH4, D3 and CN0. CB0 already passes M1 (Table~\ref{parts}). Different runners-up mean $r_G$ need not equal $\sqrt{r_3 r_M}$.
 \begin{table}[t]
@@ -211,3 +213,3 @@
 \begin{tabular}{lrrrrr}\toprule
-ID&$r_3$&$r_M$&$r_*$&$r_G$&Label\\\midrule
+ID&$r_3$&$r_M$&$r_{*}$&$r_G$&Label\\\midrule
 \readtable{rescue.tex}
@@ -217,8 +219,11 @@
 \subsection{Does registration improve angular rate?}
-For both layouts on each synchronized run, four reweightings estimate the field, with noise covariance from rest. A banded Huber solver couples rate differences to signed skew and rate products to the symmetric field. Optimize independently from a Rauch--Tung--Striebel (RTS) trajectory and its negative. All 24 fits attained scaled gradient below $10^{-5}$ and a positive definite Hessian within 240 iterations. To select without gyros, define
-\[
- d_t=\hat\omega_t-\Delta t\sum_{i<t}\hat\alpha_i,\quad
- L=\operatorname{mean}_{t,h}\|d_{t+h}-d_t\|^2 ,
-\]
-averaging first over valid times then equally over 60, 240 and 960 samples. Prefer the original unless $L$ decreases by more than $10^{-12}$. We locked both trajectories before scoring at 4 Hz on synchronized support after reference rest subtraction.
+For each layout, four reweightings estimate the field with rest covariance. A banded Huber solver links rate increments to signed skew and products to the symmetric field. We start from both signs of a Rauch--Tung--Striebel (RTS) trajectory. All 24 fits attained scaled gradient below $10^{-5}$ and a positive definite Hessian within 240 iterations. To select without gyros, define
+\[
+ \begin{aligned}
+ d_t &= \hat\omega_t-\Delta t\sum_{i=0}^{t-1}\hat\alpha_i,\\
+ L &= \frac{1}{3}\sum_{h\in\mathcal H}\frac{1}{N-h}
+       \sum_{t=0}^{N-h-1}\|d_{t+h}-d_t\|_2^2 ,
+ \end{aligned}
+\]
+where $N$ counts samples and $\mathcal H=\{60,240,960\}$ gives the lags. Prefer the original unless $L$ decreases by more than $10^{-12}$. We locked both trajectories before scoring at 4 Hz on synchronized support after reference rest subtraction.
 
@@ -247,17 +252,19 @@
 \section*{Declarations}
-\textbf{Funding.} \confirm
-
-\textbf{Competing interests.} \confirm
-
-\textbf{Ethics approval and consent to participate.} Not applicable to this secondary instrument analysis. No participants were recruited. \confirm
-
-\textbf{Data availability.} MAGF-ID \cite{mag}, CC BY 4.0, \url{https://doi.org/10.6084/m9.figshare.26927089.v1}. MIMU4444 measurements are in the \href{https://github.com/hcarlsso/Self-Calibration-Inertial-Sensor-Arrays-BCD.jl/tree/2f2a8b179882f05b2343e1be6e861af50d583b3d/experimental_data/calibration}{calibration directory} of Carlsson et al. \cite{carl} at revision 2f2a8b1 (experiments 1--10). The root MIT notice covers software. Recording rights require confirmation. \confirm
-
-\textbf{Code availability.} Offline bundle and verification script prepared. Archive link \confirm
-
-\textbf{Author contributions.} \confirm
-
-\textbf{Generative AI.} OpenAI Codex (GPT-6) assisted with drafting, implementation and numerical checks. Code renders the figures deterministically from geometry and data. No generated imagery is used. Human review and responsibility \confirm
-
-\providecommand{\burl}[1]{\url{#1}}\begingroup\setlength{\bibsep}{.25em}\small\bibliography{references}\endgroup
+\textbf{Funding.} \AuthorFunding
+
+\textbf{Competing interests.} \AuthorCompetingInterests
+
+\textbf{Ethics approval and consent to participate.} \AuthorEthics
+
+\textbf{Data availability.} \AuthorDataAvailability
+
+\textbf{Code availability.} \AuthorCodeAvailability
+
+\textbf{Author contributions.} \AuthorContributions
+
+\textbf{Generative AI.} \AuthorAIDisclosure
+
+\providecommand{\burl}[1]{\url{#1}}
+\providecommand{\doiurl}[1]{\mbox{\href{https://doi.org/#1}{\nolinkurl{#1}}}}
+\begingroup\setlength{\bibsep}{.18em}\small\bibliography{references}\endgroup
 \end{document}
~~~~

## supplement/supplement.tex

~~~~diff
--- kmr_technical/supplement/supplement.tex
+++ kmr_submission_ready/supplement/supplement.tex
@@ -30,3 +30,3 @@
 
-\textbf{Nonplanar boundary.} Check both $\mathrm{tr}\le0$ and $\det\ge0$ on the symmetric block. Index 17 has diagonal $((h-u)/\rho,\rho(h+u))$ and off-diagonal $(q/\rho-\rho p)/2$. Reflections across the $y$ and $x$ axes survive respectively for pure $x$ and $y$ rates with $h=0$. The diagonal reflections have determinant $u^2-h^2-(\rho p+q/\rho)^2/4\le0$. Equality requires $h=\omega_z=0$ and $X|\omega_y|=Y|\omega_x|$. Select the reflection with nonpositive trace. The half-turn passes only at zero rate. For a square and $(1,1,0)$, row 0132 gives eigenvalues $-2,0$ in the declared slot order. These are instantaneous tests, subject to trajectory consistency.
+\textbf{Nonplanar boundary.} Check both $\mathrm{tr}\le0$ and $\det\ge0$ on the symmetric block. Index 17 has diagonal $((h-u)/\rho,\rho(h+u))$ and off-diagonal $(q/\rho-\rho p)/2$. Reflections across the $y$ and $x$ axes survive respectively for pure $x$ and $y$ rates with $h=0$. Each flips the zero column of the horizontal field. The diagonal reflections have determinant $u^2-h^2-(\rho p+q/\rho)^2/4\le0$. Equality requires $h=\omega_z=0$ and $X|\omega_y|=Y|\omega_x|$. Select the reflection with nonpositive trace. The half-turn passes only at zero rate. For a square and $(1,1,0)$, row 0132 gives eigenvalues $-2,0$ in the declared slot order. These are instantaneous tests, subject to trajectory consistency.
 
@@ -51,3 +51,3 @@
 \heading{S3\quad Original replay and translation sensitivity}
-The simulation rotates each perturbed triad measurement $f+\alpha\times r_i+\omega\times(\omega\times r_i)$ by an independent isotropic mounting rotation and adds Gaussian noise. Use 2 s rest then 4 s motion at 40 Hz, sinusoidal translation and signed squared-sine rates. Cross 24 lower permutations with five aspect ratios (0.5, 0.75, 1, 1.5, 2), three noise SDs (0.005, 0.03, 0.10 m\,s$^{-2}$), three angles (0, 1, 2 degrees), three offsets (0, 1.5, 3 mm) and five rate scales (0, 0.003, 0.04, 0.2, 0.8 rad\,s$^{-1}$). SNR is per-component rotational RMS divided by noise SD. Bins include the upper endpoint.
+The simulation rotates each perturbed triad measurement $f+\alpha\times r_i+\omega\times(\omega\times r_i)$ by an independent isotropic mounting rotation and adds Gaussian noise. Use 2 s rest then 4 s motion at 40 Hz, sinusoidal translation and signed squared-sine rates. Cross 24 lower permutations with five aspect ratios (0.5, 0.75, 1, 1.5, 2), three noise SDs (0.005, 0.03, 0.10 $\mathrm{m\,s^{-2}}$), three angles (0, 1, 2 degrees), three offsets (0, 1.5, 3 mm) and five rate scales (0, 0.003, 0.04, 0.2, 0.8 $\mathrm{rad\,s^{-1}}$). SNR is per-component rotational RMS divided by noise SD. Bins include the upper endpoint.
 \begin{center}\small
@@ -59,12 +59,16 @@
 
-\textbf{Ablation on identical draws.} The first row omits the translation veto. The threshold, scores and ranks are identical. The final column counts decisions under pure translation, where every acceptance is erroneous.
-\begin{center}\small
-\begin{tabular}{lrrrrr}\toprule
-Rule & Accepted & Wrong & Coverage (\%) & Risk (\%) & Translation\\\midrule
+\textbf{Left, original replay.} Fixed scores, ranks and threshold. Any translation acceptance is erroneous. \textbf{Right, separate stress grid.} Wrong releases in 3,024 matched trials per attitude across seven mounting angles. Held tilt is $10^\circ$. Pitch cycles from zero to $10^\circ$ and back at 0.5 Hz.
+\begin{center}\small\setlength{\tabcolsep}{3pt}
+\begin{tabular}{@{}lrrrrr@{}}\toprule
+Rule & Accept & Wrong & Cover (\%) & Risk (\%) & Translation\\\midrule
 \readtable{ablation.tex}
+\bottomrule\end{tabular}\hfill
+\begin{tabular}{@{}lrrr@{}}\toprule
+Attitude & Gated-B2 & M1 & Dual\\\midrule
+\readtable{tilt.tex}
 \bottomrule\end{tabular}
 \end{center}
-The main article uses fresh draws on this grid. The counts here use the original draws. Before the veto, under the simulated angles through $2^\circ$ and rest subtraction, the error per attempt was $5/16200=0.0309\%$, conditional error $5/7854=0.0637\%$ and translation error $2/3240=0.0617\%$. Above SNR 1, zero errors occurred among 7316 original and 6793 revised acceptances. The replay is retrospective. With 1.5 m\,s$^{-2}$ orthogonal to gravity, retaining static gravity raises the per-sensor chord bound from 0.0524 to 0.3463 m\,s$^{-2}$. In the veto the equivalent contrast is measured about the array mean, hence the tangent in (3).
+In the original replay before the veto, the error per attempt was $5/16200=0.0309\%$, conditional error $5/7854=0.0637\%$ and translation error $2/3240=0.0617\%$. Above SNR 1, zero errors occurred among 7316 original and 6793 revised acceptances. The replay is retrospective. With 1.5 $\mathrm{m\,s^{-2}}$ orthogonal to gravity, retaining static gravity raises the per-sensor chord bound from 0.0524 to 0.3463 $\mathrm{m\,s^{-2}}$. In the veto the equivalent contrast is measured about the array mean, hence the tangent in (3).
 
-\textbf{Separate sensitivity check.} Entries count instantaneous crossings per 4096 draws at 3 m\,s$^{-2}$ with per-axis noise SD 0.00912 m\,s$^{-2}$ and a separate rest cutoff. Each triplet uses angle caps of 2, 2.5 and 3 degrees, from left to right. These are contrast tests, not recording decisions. At $2.1^\circ$, opposite rotations exceed the $2^\circ$ slope in every noiseless draw. Adding noise and the empirical rest cutoff gives zero crossings in this cell.
+\textbf{Separate sensitivity check.} Entries count instantaneous crossings per 4096 draws at 3 $\mathrm{m\,s^{-2}}$ with per-axis noise SD 0.00912 $\mathrm{m\,s^{-2}}$ and a separate rest cutoff. Each triplet uses angle caps of 2, 2.5 and 3 degrees, from left to right. These are contrast tests, not recording decisions. At $2.1^\circ$, opposite rotations exceed the $2^\circ$ slope in every noiseless draw. Adding noise and the empirical rest cutoff gives zero crossings in this cell.
 \begin{center}\small
@@ -107,3 +111,3 @@
 \]
-A fixed rotation through at most $5^\circ$ perturbs each vector by at most twice that sine times its norm. Triangle inequalities and the skew factor $1/2$ give the displayed allowance. Noise and position errors have no certified bound here. On new matched draws (seed 3617003, 1.5 mm offsets, 2, 2.5, 3 and 5 degrees), Dual made 5, 4 and 22 errors in 576 attempts each at level, held tilt and pitch only. The check withheld all three sets and kept 576/576 correct with added yaw peaking at 1.2 rad/s. It also withheld CH4, D3, CB0 and CN0. This diagnostic does not replace Dual.
+A fixed rotation through at most $5^\circ$ perturbs each vector by at most twice that sine times its norm. Triangle inequalities and the skew factor $1/2$ give the displayed allowance. Noise and position errors have no certified bound here. On new matched draws (seed 3617003, 1.5 mm offsets, 2, 2.5, 3 and 5 degrees), Dual made 5, 4 and 22 errors in 576 attempts each at level, held tilt and pitch only. The check withheld all three sets and kept 576/576 correct with added yaw peaking at 1.2 $\mathrm{rad\,s^{-1}}$. It also withheld CH4, D3, CB0 and CN0. This diagnostic does not replace Dual.
 
~~~~

## manuscript/references.bib

~~~~diff
--- kmr_technical/manuscript/references.bib
+++ kmr_submission_ready/manuscript/references.bib
@@ -2,5 +2,5 @@
 @article{smimu, author={Libero, Yaakov and Klein, Itzik}, title={{Attitude and Heading Estimation in Symmetrical Inertial Arrays}}, year={2026}, volume={75}, pages={1--11}, doi={10.1109/TIM.2026.3676210}, journal={IEEE Transactions on Instrumentation and Measurement}}
-@article{skog, author={Skog, Isaac and Nilsson, John-Olof and Handel, Peter and Nehorai, Arye}, title={{Inertial Sensor Arrays, Maximum Likelihood, and Cram\'{e}r--Rao Bound}}, year={2016}, volume={64}, number={16}, pages={4218--4227}, doi={10.1109/tsp.2016.2560136}, journal={IEEE Transactions on Signal Processing}}
+@article{skog, author={Skog, Isaac and Nilsson, John-Olof and H\"{a}ndel, Peter and Nehorai, Arye}, title={{Inertial Sensor Arrays, Maximum Likelihood, and Cram\'{e}r--Rao Bound}}, year={2016}, volume={64}, number={16}, pages={4218--4227}, doi={10.1109/tsp.2016.2560136}, journal={IEEE Transactions on Signal Processing}}
 @article{naa, author={Maynard, Michael and Vikas, Vishesh}, title={{Angular Velocity Estimation Using Non-Coplanar Accelerometer Array}}, year={2021}, volume={21}, number={20}, pages={23452--23459}, doi={10.1109/jsen.2021.3107470}, journal={IEEE Sensors Journal}}
-@article{unc, author={Carlsson, Hakan and Skog, Isaac and Schon, Thomas B. and Jalden, Joakim}, title={{Quantifying the Uncertainty of the Relative Geometry in Inertial Sensors Arrays}}, year={2021}, volume={21}, number={17}, pages={19362--19373}, doi={10.1109/jsen.2021.3090273}, journal={IEEE Sensors Journal}}
+@article{unc, author={Carlsson, H{\aa}kan and Skog, Isaac and Sch\"{o}n, Thomas B. and Jald\'{e}n, Joakim}, title={{Quantifying the Uncertainty of the Relative Geometry in Inertial Sensors Arrays}}, year={2021}, volume={21}, number={17}, pages={19362--19373}, doi={10.1109/jsen.2021.3090273}, journal={IEEE Sensors Journal}}
 @article{unlab, author={Unnikrishnan, Jayakrishnan and Haghighatshoar, Saeid and Vetterli, Martin}, title={{Unlabeled Sensing With Random Linear Measurements}}, year={2018}, volume={64}, number={5}, pages={3237--3253}, doi={10.1109/tit.2018.2809002}, journal={IEEE Transactions on Information Theory}}
@@ -8,3 +8,3 @@
 @article{lu, author={Lu, Kewen and Yang, Jie and Wang, Xinlong and Nie, Guanghao}, title={{An innovative high-precision gyroscope-free strapdown inertial navigation scheme}}, year={2025}, volume={36}, number={10}, pages={106309}, doi={10.1088/1361-6501/ae131d}, journal={Measurement Science and Technology}}
-@article{carl, author={Carlsson, Hakan and Skog, Isaac and Jalden, Joakim}, title={{Self-Calibration of Inertial Sensor Arrays}}, year={2021}, volume={21}, number={6}, pages={8451--8463}, doi={10.1109/jsen.2021.3050010}, journal={IEEE Sensors Journal}}
+@article{carl, author={Carlsson, H{\aa}kan and Skog, Isaac and Jald\'{e}n, Joakim}, title={{Self-Calibration of Inertial Sensor Arrays}}, year={2021}, volume={21}, number={6}, pages={8451--8463}, doi={10.1109/jsen.2021.3050010}, journal={IEEE Sensors Journal}}
 @article{chang, author={Chang, Guobin and Ye, Yingtong and Gong, Shibo and Yuan, Yusong}, title={{General measurement model of distributed accelerometers for inertial navigation}}, year={2025}, volume={36}, number={5}, pages={056204}, doi={10.1088/1361-6501/adc9cf}, journal={Measurement Science and Technology}}
@@ -18,4 +18,4 @@
 @article{peng, author={Peng, Liangzu and Tsakiris, Manolis C.}, title={{Linear Regression Without Correspondences via Concave Minimization}}, year={2020}, volume={27}, pages={1580--1584}, doi={10.1109/lsp.2020.3019693}, journal={IEEE Signal Processing Letters}}
-@inproceedings{toepl, author={Hong, Xin and Tsakiris, Manolis C.}, title={{Toeplitz Unlabeled Sensing}}, year={2026}, pages={31--35}, doi={10.1109/icassp55912.2026.11462693}, booktitle={ICASSP 2026 - 2026 IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP)}}
-@inproceedings{cross, author={Koka, Taulant and Tsakiris, Manolis C. and B\'{e}jar Haro, Benjam\'{i}n and Muma, Michael}, title={{Cross-Channel Unlabeled Sensing over a Union of Signal Subspaces}}, year={2025}, pages={1--5}, doi={10.1109/icassp49660.2025.10888212}, booktitle={ICASSP 2025 - 2025 IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP)}}
+@inproceedings{toepl, author={Hong, Xin and Tsakiris, Manolis C.}, title={{Toeplitz Unlabeled Sensing}}, year={2026}, pages={31--35}, doi={10.1109/icassp55912.2026.11462693}, booktitle={IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP)}}
+@inproceedings{cross, author={Koka, Taulant and Tsakiris, Manolis C. and B\'{e}jar Haro, Benjam\'{i}n and Muma, Michael}, title={{Cross-Channel Unlabeled Sensing over a Union of Signal Subspaces}}, year={2025}, pages={1--5}, doi={10.1109/icassp49660.2025.10888212}, booktitle={IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP)}}
 @article{spectral, author={Liu, Hang and Scaglione, Anna}, title={{Shuffled Linear Regression via Spectral Matching}}, year={2025}, volume={73}, pages={3014--3028}, doi={10.1109/tsp.2025.3590466}, journal={IEEE Transactions on Signal Processing}}
@@ -29,2 +29,2 @@
 @inproceedings{icml, author={Liangzu Peng and Boshi Wang and Manolis Tsakiris}, title={{Homomorphic Sensing: Sparsity and Noise}}, year={2021}, volume={139}, pages={8464--8475}, booktitle={Proceedings of the 38th International Conference on Machine Learning}, url={https://proceedings.mlr.press/v139/peng21a.html}}
-@article{upca, author={Yunzhen Yao and Liangzu Peng and Manolis C. Tsakiris}, title={{Unlabeled Principal Component Analysis and Matrix Completion}}, year={2024}, volume={25}, number={77}, pages={1--38}, journal={Journal of Machine Learning Research}, url={https://www.jmlr.org/papers/v25/22-0816.html}}
+@article{upca, author={Yunzhen Yao and Liangzu Peng and Manolis C. Tsakiris}, title={{Unlabeled Principal Component Analysis and Matrix Completion}}, year={2024}, volume={25}, number={77}, pages={1--38}, journal={Journal of Machine Learning Research}, url={https://jmlr.org/papers/v25/22-0816.html}, note={\url{https://jmlr.org/papers/v25/22-0816.html}}}
~~~~

## manuscript/author_config.tex

~~~~diff
--- /dev/null
+++ kmr_submission_ready/manuscript/author_config.tex
@@ -0,0 +1,35 @@
+% Review defaults. See submission_packet/AUTHOR_SIGN_OFF.md before upload.
+% Do not put identifying information even in comments of a blinded archive.
+\newif\ifblinded
+\blindedtrue
+\ifblinded
+  \newcommand{\PaperAuthors}{\author{\fnm{Author information} \sur{withheld for review}}}
+\else
+  % Template only. Replace by the approved author list, affiliations and email.
+  % \author*[1]{\fnm{Given name} \sur{Family name}}\email{Corresponding address}
+  % \affil*[1]{\orgname{Institution}, \orgaddress{\city{City}, \country{Country}}}
+  \newcommand{\PaperAuthors}{\author{\fnm{Author details} \sur{pending confirmation}}}
+\fi
+% 1. Replace with applicable wording after checking all support.
+% The authors received no funding for this work.
+% This work was supported by [funder] under grant [number].
+\newcommand{\AuthorFunding}{Funding information awaits author confirmation.}
+% 2. If true, use "The authors declare no competing interests."
+% Otherwise disclose the relevant financial and non-financial interests.
+\newcommand{\AuthorCompetingInterests}{The authors' declarations are pending.}
+% 3. Confirm institutional requirements for this secondary analysis.
+\newcommand{\AuthorEthics}{This secondary analysis used publicly accessible instrument recordings. No participants were recruited and no intervention was performed.}
+% 4. Verify the recording licence separately from software. Update the last sentence accordingly.
+\newcommand{\AuthorDataAvailability}{MAGF-ID \cite{mag} is available under CC BY 4.0 at \url{https://doi.org/10.6084/m9.figshare.26927089.v1}. MIMU4444 experiments 1--10 are in the \href{https://github.com/hcarlsso/Self-Calibration-Inertial-Sensor-Arrays-BCD.jl/tree/2f2a8b179882f05b2343e1be6e861af50d583b3d/experimental_data/calibration}{calibration directory} of Carlsson et al. \cite{carl}, revision 2f2a8b1. The MIT software notice does not establish recording reuse rights. These require confirmation.}
+% 5. Once a rights-cleared, anonymized artifact is attached and public deposit approved:
+% The offline verification bundle and scripts accompany this submission.
+% The public archive will be available at \url{https://doi.org/[Zenodo or Figshare DOI]}.
+\newcommand{\AuthorCodeAvailability}{An offline verification bundle and scripts are prepared for review. Public archiving awaits author approval.}
+% 6. Repeat per author with their actual CRediT roles, for example
+% [Initials] contributed to conceptualization, methodology and analysis.
+% [Initials] wrote the software and validated the results.
+\newcommand{\AuthorContributions}{Individual CRediT roles await author approval.}
+% 7. Verify tool name, version, actual tasks and journal-required placement.
+% Append only after sign-off: The authors verified the mathematics, code,
+% experimental results and text and take full responsibility for this work.
+\newcommand{\AuthorAIDisclosure}{OpenAI Codex assisted with drafting, implementation and numerical checks. The tool has no authorship role. Deterministic code produced all figures from geometry and data without generative imagery. The authors are responsible for the content.}
~~~~

## supplement/tilt.tex

~~~~diff
--- /dev/null
+++ kmr_submission_ready/supplement/tilt.tex
@@ -0,0 +1,4 @@
+Level & 49 & 2 & 2 \\
+Held tilt & 60 & 11 & 15 \\
+Continuous pitch & 145 & 62 & 71 \\
+Total & 254 & 75 & 88 \\
~~~~
