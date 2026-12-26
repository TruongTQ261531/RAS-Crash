# VIBR — Mathematical Formulation & Observability-Aware Feasible-Set Reconstruction

## 1. Problem Setting and State Definition

Consider a raw, stand-alone gyroscope stream (e.g., Boreas-RT DMU41 at nominal `200.2 Hz`, median period `Δt_raw ≈ 4.995 ms`) with actual non-uniform sample timestamps $t_1 < t_2 < \dots < t_N$ (in seconds, UTC/Applanix clock).

Define the physical scalar target as the **vehicle/body vertical-axis (down-axis) angular velocity** (not an unqualified Euler-yaw derivative):
$$x_i = d_A^\top R_{AD} \omega_D(t_i) \in \mathbb{R}, \qquad i = 1, \dots, N$$
where:
- $\omega_D(t_i) \in \mathbb{R}^3$ is the raw DMU41 body angular rate in $\text{rad/s}$,
- $R_{AD} \in SO(3)$ is the static extrinsic rotation from DMU41 frame $D$ to Applanix body frame $A$ (`T_applanix_dmu.txt`),
- $d_A = [0, 0, -1]^\top$ is the vehicle/body down unit vector in the East-North-Up-aligned body frame $A$ (or equivalently $-e_3$ in $A$, matching camera $+y_C$ to within `0.918°`).

Let $\mathcal{M} \subset \{1, \dots, N\}$ denote the contiguous **missing burst** (dropout) of gyroscope samples, and $\mathcal{O} = \{1, \dots, N\} \setminus \mathcal{M}$ the **surviving observations** on both sides of the gap (two-sided offline/buffered restoration setting, e.g., $2\text{ s}$ context on either side of a $0.4\text{--}0.5\text{ s}$ burst). Real-time causal operation is a strict special case where right-boundary observations are absent.

## 2. Support Intervals and Visual Displacement Constraints

Let camera frames be captured at exposure-midpoint timestamps $\tau_0 < \tau_1 < \dots < \tau_M$. For each consecutive frame pair $(\tau_{j-1}, \tau_j)$ of duration $\Delta_j = \tau_j - \tau_{j-1} > 0$, a camera-only relative-rotation estimator computes $R_{C_j C_{j-1}} \in SO(3)$, maps it to body frame $A$ via $R_{AC} = R_{AL} R_{CL}^\top$, extracts the rotation vector $\phi_j = \mathrm{Log}(R_{AC} R_{C_j C_{j-1}} R_{AC}^\top)$, and projects onto $d_A$ to obtain the **visual down-axis angular displacement** $b_j = d_A^\top \phi_j$ (in $\text{rad}$).

Under piecewise-constant (zero-order hold) discretization of $x$ on cells $[t_i, t_{i+1})$ with intersection duration $H_{ji} = |[t_i, t_{i+1}) \cap [\tau_{j-1}, \tau_j)| \ge 0$, the exact integral operator is the linear row $H_j x = \sum_i H_{ji} x_i$.

With an admissible camera displacement error bound $\varepsilon_j \ge 0$ (which may include visual estimation error, non-commutation residual, and — under Timing-Uncertainty Mode — conservative timing-shift margin), each valid visual interval imposes a linear strip:
$$b_j - \varepsilon_j \le H_j x \le b_j + \varepsilon_j, \qquad j \in \mathcal{V}_{\text{cam}}.$$

## 3. Surviving Boundary Observations and Temporal Regularity

1. **Observed-sample bounds** (for $i \in \mathcal{O}$):
   $$|x_i - y_i| \le \eta_{\text{imu}}$$
   where $y_i$ is the observed raw gyroscope projection and $\eta_{\text{imu}} \ge 0$ is the admissible measurement noise/bias bound.
2. **Temporal regularity (bounded angular acceleration / slew rate)** across consecutive samples:
   $$|x_{i+1} - x_i| \le L_{\max} (t_{i+1} - t_i), \qquad i = 1, \dots, N-1$$
   where $L_{\max} > 0$ ($\text{rad/s}^2$) is a frozen physical/empirical slew-rate bound.

## 4. Feasible Set, Interval Projections, and Observability-Aware Abstention

The joint **VIBR feasible set** is the compact convex polytope:
$$\mathcal{F} = \left\{ x \in \mathbb{R}^N \;\middle|\; |x_i - y_i| \le \eta_{\text{imu}} \; (i \in \mathcal{O}), \quad |x_{i+1} - x_i| \le L_{\max}(t_{i+1}-t_i), \quad |H_j x - b_j| \le \varepsilon_j \; (j \in \mathcal{V}_{\text{cam}}) \right\}.$$

For any target linear functional $c^\top x$ — either a missing sample $x_k$ ($k \in \mathcal{M}$) or an interval-average rate $\bar{x}_j = H_j x / \Delta_j$:
- **Feasibility check & abstention:** If $\mathcal{F} = \emptyset$, the constraints are mutually contradictory (e.g., camera outlier, dynamic scene corruption, or timing mismatch). VIBR **abstains** rather than returning an invalid point estimate.
- **Exact interval projection:** When $\mathcal{F} \neq \emptyset$, the tightest admissible bounds are given by the two linear programs:
  $$\ell(c) = \min_{x \in \mathcal{F}} c^\top x, \qquad u(c) = \max_{x \in \mathcal{F}} c^\top x, \qquad \hat{c} = \frac{\ell(c) + u(c)}{2}.$$
- **Observability-aware width abstention:** Even when $\mathcal{F} \neq \emptyset$, if the projected width $u(c) - \ell(c)$ exceeds a predeclared observability tolerance $W_{\max}$ (e.g., camera rejected on multiple consecutive intervals), VIBR flags low observability and abstains.

## 5. When Multi-Interval Coupling Genuinely Tightens vs. When It Cannot

1. **Single-strip reduction (NO gain over scalar intersection):** If only a single camera strip $|H_j x - b_j| \le \varepsilon_j$ is added to a compact convex sensor-only set $\mathcal{F}_0$ with projected interval $[\ell_0, u_0]$ for $\bar{x}_j = H_j x / \Delta_j$, then by convexity the new projection is **identically** $[\ell_0, u_0] \cap [(b_j - \varepsilon_j)/\Delta_j, (b_j + \varepsilon_j)/\Delta_j]$. No solver is needed.
2. **When multi-interval coupling CAN genuinely tighten:** When **multiple adjacent/overlapping camera strips** $j-1, j, j+1$ are coupled through the slew-rate constraint $|x_{i+1} - x_i| \le L_{\max}\Delta t_i$, a waveform achieving the upper bound $(b_j + \varepsilon_j)/\Delta_j$ on interval $j$ may be **unable to descend fast enough** to satisfy the neighboring strip $b_{j+1} \pm \varepsilon_{j+1}$ (or boundary observation $y_i$) without violating $L_{\max}$. Thus, $\mathcal{F}$ strictly tightens the projection of interval $j$ (and of interior missing samples $x_k$) beyond both single-strip intersection and direct visual division $b_j/\Delta_j$.
3. **When multi-interval coupling CANNOT tighten:**
   - When $L_{\max} \Delta_j \gg (b_{j+1} - b_j)/\Delta_j + 2\varepsilon/\Delta_j$ (loose slew bound), neighboring strips decouple and the projection collapses to single-strip intersection.
   - When the camera error $\varepsilon_j$ is much larger than the IMU-only envelope width $u_0 - \ell_0$, camera strips are redundant.
   - **Important caveat:** Mathematical containment guarantees hold **only** under the stated admissibility assumptions ($x_{\text{true}} \in \mathcal{F}$). Empirical error envelopes estimated on development data are **not** unconditional mathematical guarantees.
