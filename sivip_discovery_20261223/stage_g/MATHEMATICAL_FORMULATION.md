# K-MRDS — Mathematical Formulation, Theoretical Properties, and Complexity Analysis

## 1. Signal Model and Asynchronous Multi-Rate Rigid-Body Kinematics

Consider a ground vehicle instrumented with a heterogeneous dual-IMU suite rigidly mounted on the vehicle body frame $\mathcal{B}$:
1. **Primary tactical-grade IMU ($\mathcal{I}_1$, e.g., Silicon Sensing DMU41)** sampled asynchronously at nominal rate $f_1 \approx 200.2\text{ Hz}$ at timestamps $\{t_{1,i}\}_{i=1}^{M_1}$, with nominal noise standard deviation $\sigma_1$ and full-scale saturation rail $\pm \tau_1$.
2. **Secondary automotive MEMS IMU ($\mathcal{I}_2$, e.g., InvenSense IAM-20680HP)** sampled asynchronously at lower rate $f_2 \approx 100\text{ Hz}$ at hardware-delay-aligned timestamps $\{t_{2,j}\}_{j=1}^{M_2}$ (where $t_{2,j} = t_{2,j}^{\text{raw}} + \Delta t_{2\to 1}$ with calibrated constant inter-IMU group delay $\Delta t_{2\to 1}$), nominal noise $\sigma_2 > \sigma_1$, slowly drifting relative bias $b(t)$, and roof-mount structural vibration.

Let $\mathbf{T}_{\mathcal{B}\mathcal{I}_1} = (\mathbf{R}_1, \mathbf{p}_1) \in \mathrm{SE}(3)$ and $\mathbf{T}_{\mathcal{B}\mathcal{I}_2} = (\mathbf{R}_2, \mathbf{p}_2) \in \mathrm{SE}(3)$ denote the calibrated 3D extrinsics into the common reference frame $\mathcal{B}$, with relative 3D lever arm $\mathbf{r}_{2|1} = \mathbf{p}_2 - \mathbf{p}_1 \in \mathbb{R}^3$ (for Boreas-RT, $\mathbf{r}_{2|1} = [-0.3988, +0.3311, +0.0294]^\top\text{ m}$, $\|\mathbf{r}_{2|1}\|_2 = 0.5192\text{ m}$). Under rigid-body kinematics, the rotated angular velocities and specific forces satisfy:
$$\boldsymbol{\omega}_1(t) = \boldsymbol{\omega}(t) + \boldsymbol{\epsilon}_{\omega,1}(t), \qquad \boldsymbol{\omega}_2(t) = \boldsymbol{\omega}(t) + \mathbf{b}_{\omega}(t) + \boldsymbol{\epsilon}_{\omega,2}(t),$$
$$\mathbf{f}_2(t) - \underbrace{\Big[\dot{\boldsymbol{\omega}}(t) \times \mathbf{r}_{2|1} + \boldsymbol{\omega}(t) \times \big(\boldsymbol{\omega}(t) \times \mathbf{r}_{2|1}\big)\Big]}_{\boldsymbol{\Delta a}_{\text{lever}}(t)} = \mathbf{f}_1(t) + \mathbf{b}_a(t) + \boldsymbol{\epsilon}_{a,2}(t) - \boldsymbol{\epsilon}_{a,1}(t).$$
To avoid differentiating noisy gyro rates, $\boldsymbol{\Delta a}_{\text{lever}}(t)$ is evaluated from zero-phase 4th-order Butterworth low-pass filtered angular rates ($f_c = 10\text{ Hz}$, capturing rigid-body vehicle yaw/pitch/roll dynamics while rejecting $>15\text{ Hz}$ sensor noise) followed by central finite differences on the uniform $200\text{ Hz}$ state grid $\mathcal{T} = \{t_k\}_{k=1}^N$ ($\Delta t = 5\text{ ms}$).

For each restored scalar motion axis $x(t)$ (an angular-rate component or lever-arm-transported specific-force component), let $\mathbf{x} \in \mathbb{R}^N$ denote the unknown clean primary-referenced signal on $\mathcal{T}$ and $\mathbf{b} \in \mathbb{R}^N$ denote the slowly varying relative MEMS bias. Exact sub-millisecond asynchronous sampling is represented via sparse piecewise-linear interpolation operators $\mathbf{H}_1 \in \mathbb{R}^{M_1 \times N}$ and $\mathbf{H}_2 \in \mathbb{R}^{M_2 \times N}$ (at most 2 non-zeros per row, eliminating nearest-bin timing jitter of $\pm 2.5\text{ ms}$):
$$y_{1,i} = (\mathbf{H}_1 \mathbf{x})_i + \epsilon_{1,i} + \eta_{1,i}, \qquad y_{2,j} = (\mathbf{H}_2 (\mathbf{x} + \mathbf{b}))_j + \epsilon_{2,j} + \eta_{2,j},$$
where $\eta_{1,i}, \eta_{2,j}$ model non-Gaussian faults (packet dropouts, impulsive spikes, one-sided rail saturation, sustained step bias jumps, or frozen/stuck samples).

---

## 2. Variational Objective: Maximum-Correntropy Multi-Rate Joint Smoother

Define the physical sensor precision ratio
$$\alpha = \left(\frac{\sigma_1}{\sigma_{2,\text{eff}}}\right)^2 \in (0, 1),$$
strictly determined by nominal sensor noise specifications (after Hampel-safe out-of-band $12\text{ Hz}$ low-pass suppression of roof-rack structural vibration on secondary MEMS accelerometers, which preserves impulsive spike locations for explicit outlier rejection). Crucially, $\alpha$ is decoupled from broadband signal roughness $\sigma_{1,\text{rob}} = \max(\sigma_1, 3.0\,\text{MAD}(\Delta^2 \mathbf{y}_1)/\sqrt{6})$ so sharp legitimate road shocks on tactical IMU 1 never invert the sensor precision hierarchy.

Let $\rho_c(u) = c^2 \left(1 - \exp\!\left(-\frac{u^2}{2c^2}\right)\right)$ denote the Welsch / Maximum Correntropy Criterion (MCC) redescending loss with bandwidth $c > 0$ and half-quadratic weight $w_{\text{MCC}}(u) = \frac{1}{u}\rho_c'(u) = \exp\!\left(-\frac{u^2}{2c^2}\right)$. K-MRDS minimizes the joint non-convex regularized energy:
$$\mathcal{J}(\mathbf{x}, \mathbf{b}) = \sum_{i \notin \mathcal{S}_1} \sigma_{1,i}^2\,\rho_c\!\left(\frac{y_{1,i} - (\mathbf{H}_1 \mathbf{x})_i}{\sigma_{1,i}}\right) + \sum_{i \in \mathcal{S}_1} \phi_{\text{sat}}\!\big(y_{1,i}, (\mathbf{H}_1 \mathbf{x})_i; \tau_1\big) + \alpha \sum_{j \notin \mathcal{S}_2} \sigma_{2,j}^2\,\rho_c\!\left(\frac{\tilde{y}_{2,j} - (\mathbf{H}_2 (\mathbf{x}+\mathbf{b}))_j}{\sigma_{2,j}}\right) + \frac{1}{2}\mathbf{x}^\top \mathbf{D}_2^\top \mathbf{Q}_x \mathbf{D}_2 \mathbf{x} + \frac{q_b}{2}\|\mathbf{D}_1 \mathbf{b}\|_2^2 + \frac{\varepsilon_b}{2}\|\mathbf{b} - b_0 \mathbf{1}\|_2^2,$$
where:
- $\mathbf{D}_1 \in \mathbb{R}^{(N-1)\times N}$ and $\mathbf{D}_2 \in \mathbb{R}^{(N-2)\times N}$ are first- and second-order finite-difference operators;
- $\mathbf{Q}_x = \mathrm{diag}(q_{d2,k})$ adapts smoothly between light regularization $q_{\text{obs}}$ where primary IMU 1 is healthy (preserving full $200\text{ Hz}$ tactical bandwidth) and stronger smoothness $q_{\text{gap}}$ across primary dropouts or isolated primary faults;
- $\mathcal{S}_1 = \{i : |y_{1,i}| \ge \tau_1 (1 - 10^{-5})\}$ denotes datasheet rail-clipped observations, handled via the **outlier-tolerant one-sided saturation potential**:
  $$\phi_{\text{sat}}(y_{1,i}, \hat{x}_i; \tau_1) = \begin{cases} \sigma_{\text{sat}}^2\,\rho_c\!\big(\max(0, \tau_1 - \hat{x}_i)/\sigma_{\text{sat}}\big), & y_{1,i} \ge +\tau_1, \\ \sigma_{\text{sat}}^2\,\rho_c\!\big(\max(0, \hat{x}_i + \tau_1)/\sigma_{\text{sat}}\big), & y_{1,i} \le -\tau_1, \end{cases}$$
  which applies zero penalty when the secondary IMU pulls $\hat{x}_i$ legitimately beyond the rail $|\hat{x}_i| > \tau_1$, enforces the physical rail boundary if $|\hat{x}_i| < \tau_1$, and automatically rejects isolated rail-clipped impulsive spikes via redescending MCC decay!

---

## 3. Theoretical Result — Proposition 1 (Heterogeneous Two-Sensor Fault Isolation Threshold)

**Proposition 1 (Logarithmic Breakdown Scaling of Maximum Correntropy under Heterogeneous Sensor Precision).**  
*Consider a heterogeneous dual-IMU system with precision ratio $\alpha = (\sigma_1 / \sigma_2)^2 \in (0, 1)$, where primary IMU 1 suffers a sustained unflagged fault of normalized magnitude $u = |r_1|/\sigma_{1,\text{eff}} > 0$ while secondary IMU 2 remains healthy ($r_2 \approx 0$). In any half-quadratic IRLS smoother, healthy IMU 2 strictly dominates the corrupted IMU 1 observation ($w_1(u) < \alpha$) if and only if $u > u_{\text{iso}}(\alpha)$, where:*
1. **Huber M-estimator** ($w(u) = \min(1, k/|u|)$):
   $$u_{\text{iso}}^{\text{Huber}}(\alpha) = \frac{k}{\alpha} = \mathcal{O}\!\left(\alpha^{-1}\right).$$
2. **Student-$t$ M-estimator** ($w(u) = (\nu+1)/(\nu + u^2)$):
   $$u_{\text{iso}}^{\text{St-}t}(\alpha) = \sqrt{\frac{\nu + 1}{\alpha} - \nu} = \mathcal{O}\!\left(\alpha^{-1/2}\right).$$
3. **Maximum Correntropy / Welsch** ($w(u) = \exp(-u^2/(2c^2))$):
   $$u_{\text{iso}}^{\text{MCC}}(\alpha) = c \sqrt{2 \ln\!\left(\frac{1}{\alpha}\right)} = \mathcal{O}\!\left(\sqrt{\ln \alpha^{-1}}\right).$$

*Moreover, for closed-loop IRLS basin stability requiring residual fault pull $w_1(u) / (w_1(u) + \alpha) \le \gamma$ (i.e., $w_1(u) \le \frac{\gamma}{1-\gamma}\alpha$ with $\gamma \ll 1$), Huber multiplies $u_{\text{iso}}$ by $\gamma^{-1}$, Student-$t$ by $\gamma^{-1/2}$, whereas Correntropy grows only by $\sqrt{1 + \frac{\ln(\gamma^{-1})}{\ln(\alpha^{-1})}}$.*

**Proof.** Set $w(u) = \alpha$ and solve monotonically for $u > 0$ on the tail domain of each strictly decreasing positive weight function:
- For Huber ($u > k$): $k/u = \alpha \implies u = k/\alpha$.
- For Student-$t$: $(\nu+1)/(\nu+u^2) = \alpha \implies u^2 = (\nu+1)/\alpha - \nu \implies u = \sqrt{(\nu+1)/\alpha - \nu}$.
- For Correntropy: $\exp(-u^2/(2c^2)) = \alpha \implies u^2/(2c^2) = \ln(1/\alpha) \implies u = c\sqrt{2\ln(1/\alpha)}$.
Replacing $\alpha$ by $\tilde{\alpha} = \frac{\gamma}{1-\gamma}\alpha$ yields the basin-stability scaling immediately. $\square$

**Concrete Automotive Implication.** For Boreas-RT accelerometer fusion ($\sigma_1 = 0.06$, $\sigma_{2,\text{eff}} = 0.1925$, $\alpha \approx 0.097$, $k=1.345$, $\nu=2.5$, $c=2.5$) with stability margin $\gamma = 0.1$: Huber requires $u > 139\sigma$ (impossible to trigger on realistic faults), Student-$t$ requires $u > 18.9\sigma$, whereas Correntropy achieves clean isolation at $u > 7.6\sigma$ — and at $\alpha = 0.01$ (tactical vs cheap smartphone MEMS), Huber needs $1345\sigma$, Student-$t$ needs $59\sigma$, while Correntropy needs only $10.7\sigma$!

---

## 4. Breaking Two-Sensor ($M=2$) Parity Symmetry & Self-Healing Dual-Scale Normalization

With only $M=2$ IMUs, an instantaneous disagreement $|y_1(t) - (y_2(t) - b_0)| \gg 0$ is algebraically symmetric: without additional structure, a non-convex Correntropy smoother initialized at $\mathbf{x}^{(0)} = \mathbf{y}_1$ remains trapped in the wrong basin when IMU 1 undergoes a sustained step bias jump or freezes. K-MRDS breaks $M=2$ parity symmetry using **temporal kinematic signatures** in a low-pass filtered ($6\text{ Hz}$) vibration-immune space:
1. **Interior Variance Collapse (Frozen/Stuck Sensor)**: Over any sustained disagreement interval $[t_a, t_b]$ (trimmed by 6 samples at each edge to exclude filter ringing), if $\mathrm{std}(\tilde{y}_m) < 0.08\,\max(\mathrm{std}(\tilde{y}_{m'}), \sigma_{\text{diff}})$ while $\mathrm{std}(\tilde{y}_{m'}) > 1.5\,\sigma_{\text{diff}}$, sensor $m$ is flagged as frozen.
2. **Edge-Transition Asymmetry (Step Bias Jump)**: Over $60\text{ ms}$ spans straddling the start/end transitions $\{t_a, t_b\}$, let $J_m = \max |\tilde{y}_m^{\text{LP}}(t + \delta) - \tilde{y}_m^{\text{LP}}(t - \delta)|$. A true vehicle maneuver excites both sensors ($J_1 \approx J_2$), whereas an internal step fault on sensor $m$ produces asymmetric transition energy $J_m > 1.6\,J_{m'}$ and $J_m > 3.0\,\sigma_{\text{diff}}$.
3. **Self-Healing Dual-Scale Normalization**: Outside flagged parity intervals, residuals are normalized by the broadband roughness scale $\sigma_{m,\text{rob}}$ (preventing false rejection of genuine $20\text{--}100\text{ Hz}$ road bumps). Inside flagged sustained-fault intervals, residuals are normalized by the low-frequency nominal parity scale $\sigma_{\text{lf}} = \sqrt{\sigma_1^2 + \sigma_{2,\text{eff}}^2}$, combined with a 4-iteration warm-start basin guide ($10^{-5}$ factor). Because the warm-start releases after iteration 4, **any false alarm automatically self-heals**: if sensor $m$ actually agrees with $\mathbf{x}$ ($|r_m| \approx 0$), $w_{\text{MCC}}(0) = 1.0$ restores full nominal weight; if it truly suffered a sustained fault, Proposition 1 locks $w_{\text{MCC}} \ll \alpha$ permanently.

---

## 5. Half-Quadratic Optimization, Complexity, and Limiting Cases

At IRLS iteration $t$, holding weights $\mathbf{W}_1^{(t)} = \mathrm{diag}(\mathbf{w}_1^{(t)})$, $\mathbf{W}_2^{(t)} = \mathrm{diag}(\mathbf{w}_2^{(t)})$ fixed yields the strictly positive-definite $2N \times 2N$ sparse block linear system:
$$\begin{bmatrix} \mathbf{H}_1^\top \mathbf{W}_1^{(t)} \mathbf{H}_1 + \mathbf{H}_2^\top \mathbf{W}_2^{(t)} \mathbf{H}_2 + \mathbf{P}_x + \epsilon_x \mathbf{I} & \mathbf{H}_2^\top \mathbf{W}_2^{(t)} \mathbf{H}_2 \\ \mathbf{H}_2^\top \mathbf{W}_2^{(t)} \mathbf{H}_2 & \mathbf{H}_2^\top \mathbf{W}_2^{(t)} \mathbf{H}_2 + \mathbf{P}_b + \varepsilon_b \mathbf{I} \end{bmatrix} \begin{bmatrix} \mathbf{x}^{(t+1)} \\ \mathbf{b}^{(t+1)} \end{bmatrix} = \begin{bmatrix} \mathbf{H}_1^\top \mathbf{W}_1^{(t)} \mathbf{y}_1 + \mathbf{H}_2^\top \mathbf{W}_2^{(t)} \tilde{\mathbf{y}}_2 \\ \mathbf{H}_2^\top \mathbf{W}_2^{(t)} \tilde{\mathbf{y}}_2 + \varepsilon_b b_0 \mathbf{1} \end{bmatrix}.$$

- **Convergence**: By half-quadratic majorization-minimization (Nikolova & Ng 2005; He et al. 2011), after the 4 warm-start iterations, every IRLS update strictly decreases the continuous surrogate objective $\mathcal{J}(\mathbf{x}, \mathbf{b})$ bounded below by $0$, guaranteeing convergence to a stationary point (empirically within $7\text{--}12$ iterations to relative tolerance $10^{-6}$).
- **Computational Complexity**: Each block is pentadiagonal ($\mathbf{P}_x$) or tridiagonal ($\mathbf{H}_m^\top \mathbf{W}_m \mathbf{H}_m$, $\mathbf{P}_b$) with constant bandwidth $O(1)$. Sparse LU factorization via SuperLU (`scipy.sparse.linalg.spsolve`) costs **$\mathcal{O}(N)$** time and **$\mathcal{O}(N)$** memory per iteration. On a single x86-64 CPU thread in Python/SciPy, a full 15-iteration solve over a $5\text{ s}$ window ($N = 1000$ grid points, $2000 \times 2000$ coupled block system) executes in **220.5 ms mean / 200.9 ms median** ($22.7\times$ faster than real time; comparable to Student-$t$ dual-RTS at 234.7 ms and Huber dual-RTS at 205.1 ms).
- **Limiting Cases & Failure Boundaries**:
  1. *Gaussian limit ($c \to \infty$, no saturation/parity flags)*: Reduces exactly to the MAP asynchronous multi-rate dual-IMU RTS smoother (verified to $8.42\times 10^{-14}$ against a dense solver).
  2. *Secondary sensor offline ($M_2 = 0$)*: Gracefully reduces to a single-IMU robust Correntropy smoother on $\mathbf{y}_1$.
  3. *Simultaneous identical dual-IMU fault ($M=2$ unidentifiability limit)*: If both IMUs experience an identical sustained step bias simultaneously ($\eta_1(t) \equiv \eta_2(t)$), inter-sensor parity $\mathbf{y}_1 - \mathbf{y}_2$ vanishes identically; isolating such common-mode faults requires $M \ge 3$ sensors or an independent external kinematic reference (explicitly tested in Study 4).
  4. *Severe uncalibrated inter-IMU latency ($|\delta t_{\text{err}}| > 15\text{ ms}$)*: During rapid vehicle transients, phase lag creates artificial inter-sensor disagreement, degrading accelerometer fusion and potentially triggering spurious parity flags (quantified in Study 4).
