# Phase 2 — Independent Mathematical Soundness Audit (K-MRDS v1)

**Audited Files:** `kmrds/solver.py`, `stage_g/MATHEMATICAL_FORMULATION.md`, `manuscript/main.tex` (Section 3), `stage_g/run_studies_2_to_5.py` (Study 4 `S4_AlphaSweep_Prop1`).  
**Verification Script & JSON Receipt:** `stage_j_hardening/run_phase2_math_audit.py` and `stage_j_hardening/phase2_math_audit.json`.

---

## 1. Independent Re-Derivation of Proposition 1

### 1.1 Exact Algebraic Setup & Hidden Assumptions
In `kmrds/solver.py` (lines 321, 418–448), for unsaturated observations at a single matched sample instant:
- Physical precision ratio: $\alpha = (\sigma_{1,\mathrm{nom}} / \sigma_{2,\mathrm{eff}})^2 \in (0, 1)$, where for accelerometers with Hampel-safe 12 Hz LP enabled, $\sigma_{2,\mathrm{eff}} = \max(0.55 \sigma_{2,\mathrm{nom}}, 0.15) = 0.1925\,\mathrm{m/s^2}$, yielding exact $\alpha_{\mathrm{accel}} = (0.06 / 0.1925)^2 = 0.097166$ (and for gyroscopes, $\alpha_{\mathrm{gyro}} = (0.002 / 0.0035)^2 = 0.326531$).
- Actual normalized residuals entering `_m_estimator_weight(u, cfg)`:
  $$u_1 = \frac{y_1 - \hat{x}_1}{\sigma_{1,\mathrm{vec}}}, \qquad u_2 = \frac{\tilde{y}_2 - \hat{x}_2}{\sigma_{2,\mathrm{vec}}}.$$
- IRLS weights assigned to the normal equations: $w_1 = w(u_1)$ and $w_2 = \alpha \, w(u_2)$.

Comparing the local pull of IMU 1 against healthy IMU 2 at a single grid point therefore requires:
$$w(u_1) < \alpha \, w(u_2) \quad\text{(exact condition)},$$
and for bounded fractional pull $\frac{w(u_1)}{w(u_1) + \alpha w(u_2)} \le \gamma \in (0, 1)$:
$$w(u_1) \le \tilde{\alpha} \, w(u_2), \qquad \tilde{\alpha} = \frac{\gamma}{1 - \gamma}\,\alpha.$$

### 1.2 Five Crucial Mathematical Nuances & Discrepancies Identified

1. **ARITHMETIC BUG IN MANUSCRIPT PROSE (`manuscript/main.tex` L102 & `MATHEMATICAL_FORMULATION.md` L56):**  
   The proof correctly states $\tilde{\alpha} = \frac{\gamma}{1-\gamma}\alpha = \alpha/9$ for $\gamma=0.1$ (and `generate_figures.py` correctly plots `9.0 / alphas` in Fig. 1a). However, the prose in `main.tex` L102 and `MATHEMATICAL_FORMULATION.md` L56 accidentally substituted $\gamma\alpha = \alpha/10$ instead of $\frac{\gamma}{1-\gamma}\alpha = \alpha/9$, AND `MATHEMATICAL_FORMULATION.md` L56 also miscomputed the extreme $\alpha=0.01$ MCC value as `10.7` instead of `9.22` (`9.29` under $\alpha/10$):

| Case ($k=1.345,\nu=2.5,c=2.5,\gamma=0.1$) | Huber (exact $\alpha/9$) | Student-$t$ ($w_2=1$, $\alpha/9$) | Student-$t$ (exact `solver.py` $w_2=1.4$, $\alpha/9$) | MCC (exact $\alpha/9$) | Manuscript v1 prose (buggy $\alpha/10$) |
|---|---:|---:|---:|---:|---|
| Accel exact $\alpha=0.09717$ | **124.60** | **17.94** | **15.14** | **7.52** | `139`, `18.9`, `7.6` |
| Accel rounded $\alpha=0.10$ | **121.05** | **17.68** | **14.92** | **7.50** | `139`, `18.9`, `7.6` |
| Extreme $\alpha=0.01$ | **1210.50** | **56.10** | **47.41** | **9.22** | `1345`, `59`, `10.7` *(MCC wrong even for $\alpha/10$!)* |
| Gyro exact $\alpha=0.3265$ | **37.07** | **9.69** | **8.15** | **6.44** | *(not printed)* |

2. **UNNORMALIZED STUDENT-$t$ WEIGHT AT $u=0$ (`kmrds/solver.py` L118):**  
   For Huber ($w(0)=1$) and Welsch/MCC ($w(0)=1$), a healthy secondary IMU ($u_2 = 0$) indeed has weight $\alpha \cdot 1 = \alpha$. However, `solver.py` L118 implements $w_{\mathrm{St-}t}(u) = \frac{\nu+1}{\nu+u^2}$, whose value at $u=0$ is $w_{\mathrm{St-}t}(0) = \frac{\nu+1}{\nu} = \mathbf{1.4} \ne 1.0$. Therefore, the exact equal-weight threshold $w_1(u) = \alpha w_2(0)$ for the implemented Student-$t$ kernel is:
   $$u_{\mathrm{iso}}^{\mathrm{St-}t,\mathrm{exact}}(\alpha) = \sqrt{\nu\!\left(\frac{1}{\alpha} - 1\right)} \quad (\text{15.14 vs.\ 17.94 at }\alpha=0.09717,\gamma=0.1),$$
   rather than $\sqrt{\frac{\nu+1}{\alpha}-\nu}$. The asymptotic order $O(\alpha^{-1/2})$ is preserved, and MCC ($7.52$) still outperforms Student-$t$ ($15.14$), but Proposition 1 must explicitly state the normalization $w(0)=1$ (or normalize Student-$t$ to $\nu/(\nu+u^2)$ when stating the theorem).

3. **RESIDUAL NORMALIZATION SCALE MISSTATEMENT (`main.tex` L102 writes $\sigma_1$ instead of $\sigma_{1,\mathrm{eff}}$):**  
   Inside `solver.py` (L403–405), $u_1$ is normalized by `sig1_vec`, NOT `sig1_nom` ($\sigma_1$):
   - Outside parity-flagged segments: $\sigma_{1,\mathrm{vec}} = \sigma_{1,\mathrm{rob}} = \max(\sigma_{1,\mathrm{nom}}, 3\,\mathrm{MAD}(\Delta^2 y_1)/\sqrt{6})$.
   - Inside parity-flagged segments: $\sigma_{1,\mathrm{vec}} = \min(\sigma_{1,\mathrm{rob}}, \sigma_{\mathrm{lf}})$, where $\sigma_{\mathrm{lf}} = \sqrt{\sigma_{1,\mathrm{nom}}^2 + \sigma_{2,\mathrm{eff}}^2}$.  
   For Boreas-RT accelerometers, $\sigma_{\mathrm{lf}} = \sqrt{0.06^2 + 0.1925^2} = 0.2016\,\mathrm{m/s^2} = \mathbf{3.36\,\sigma_1}$. Consequently, `main.tex` L102 must report thresholds in units of $\sigma_{1,\mathrm{eff}}$ (NOT $\sigma_1$).

4. **MULTI-RATE SAMPLING DENSITY FACTOR ($f_2/f_1 \approx 0.5$):**  
   In the multi-rate normal equations $\mathbf{H}_1^\top \mathbf{W}_1 \mathbf{H}_1 + \mathbf{H}_2^\top \mathbf{W}_2 \mathbf{H}_2$, IMU 1 operates at $f_1 = 200.2\,\mathrm{Hz}$ ($\approx 1$ observation per 5 ms grid node) while IMU 2 operates at $f_2 = 100\,\mathrm{Hz}$ ($\approx 0.5$ observations per grid node). Per unit time, the effective precision ratio is $\alpha_{\mathrm{eff}} = (f_2/f_1)\alpha \approx 0.5\alpha$. Under $\alpha_{\mathrm{eff}} = 0.5\alpha$ ($\alpha=0.09717, \gamma=0.1$), exact thresholds become Huber $249.2$, Student-$t$ ($w_2=1.4$) $21.52$, and MCC $7.96$ — further widening MCC's separation while reinforcing that Proposition 1 is a single-sample local condition unless $(f_2/f_1)$ is noted.

5. **SCOPE OF PROPOSITION 1 (LOCAL WEIGHT DOMINANCE ONLY, NOT GLOBAL CONVERGENCE):**  
   Proposition 1 establishes a **necessary and sufficient local single-sample weight-dominance condition** ($w_1(u) < \alpha w_2(0)$) and **local fixed-point basin-retention scaling** assuming fixed scale $\sigma_{1,\mathrm{eff}}$, healthy IMU 2 ($r_2 \approx 0$), and initialization inside the healthy IMU-2 basin. It does **NOT** prove global convergence, uniqueness of stationary points, or guaranteed fault isolation from an arbitrary initialization.  
   - **Independent Closed-Loop Fixed-Point Verification ($\alpha=0.04$, initialized at healthy $x^{(0)}=0$, $y_1=u$, $y_2=0$):**
     - **Huber:** snaps back to faulty IMU 1 ($x^*/u \in [0.989, 0.999]$) for ALL $u \in \{5, 10, 15, 25, 50\}$ because the first step moves $x$ far enough to collapse $w_2(|x|)$.
     - **Student-$t$:** snaps back ($x^*/u \in [0.996, 1.000]$) for ALL $u \in \{5, 10, 15, 25, 50\}$.
     - **MCC:** snaps back at $u=5$ (below basin threshold), then cleanly locks into the healthy IMU-2 basin ($x^*/u = 0.010$ at $u=10$; $0.000$ for $u \ge 15$).
   - **Link to Initialization & Study 4 `S4_AlphaSweep_Prop1` Defect:** In `stage_g/run_studies_2_to_5.py` L333, `S4_AlphaSweep_Prop1` has BOTH a coding confound (`enable_step_fault=(kname=="correntropy")`) AND a design failure: the injected $10\sigma_1$ step ($0.040$) is below the parity detector's $4\sigma_{\mathrm{diff}}$ trigger at $\alpha \le 0.10$, so `enable_step_fault` never triggers and **all four kernels (including MCC) remain trapped in the faulty IMU-1 basin** (`RMSE = 0.0203–0.0220` regardless of `enable_step_fault=True/False`). This confirms that real-world isolation of sustained faults relies jointly on (i) the $M=2$ parity initializer entering the healthy basin AND (ii) Proposition 1's MCC exponential decay keeping IRLS locked there (as demonstrated cleanly in Study 3 `A2/A3` on real Tunnel $a_y$ F5 where all kernels share identical parity initialization).

---

## 2. Variational Objective, IRLS KKT Optimality & Saturation Defect

1. **Exact KKT Optimality (Unsaturated Case):**  
   Differentiating Eq. (3) of `main.tex`, the factor $\sigma_{m,i}^2$ cancels with $1/\sigma_{m,i}^2$ from the chain rule on $\rho_c((y_{m,i}-\hat{x}_i)/\sigma_{m,i})$, yielding exact gradient agreement with `solver.py` L455–460. Independent numerical KKT check at converged $(\mathbf{x}^*, \mathbf{b}^*)$ gives:
   $$\|\nabla_{\mathbf{x}} \mathcal{J}\|_\infty = 1.033 \times 10^{-14}, \qquad \|\nabla_{\mathbf{b}} \mathcal{J}\|_\infty = 1.746 \times 10^{-12}.$$
2. **Monotonic Descent Qualification (`main.tex` L132):**  
   - On unsaturated data post-warm-start (`it >= 4`), standard half-quadratic majorization-minimization (`nikolova2005hq`, `he2011mcc`) guarantees non-increasing $\mathcal{J}(\mathbf{x}^{(t)}, \mathbf{b}^{(t)})$.
   - On saturated data (`sat1` active), $\phi_{\mathrm{sat}}$ is $C^1$ at $\hat{x}_i = \pm\tau_1$, and empirical testing showed monotonic convergence (`max_increase = 9.96e-15`, machine noise). However, rigorously, setting $w_1 = 0$ when $\hat{x}_i^{(t)} \ge \tau_1$ yields a zero quadratic surrogate that does **not** globally majorize $\phi_{\mathrm{sat}}$ if an update crosses back below $\tau_1$; hence monotonic descent across active-set rail switches is an active-set IRLS property rather than an unconditional global MM guarantee.
3. **IMPLEMENTATION DEFECT CAUGHT IN `solver.py` L427–459 (`rhs` uses `y1` instead of `±tau1`):**  
   At saturated indices `sat1_pos` ($y_{1,i} \ge \tau_1$) where $\hat{x}_i < \tau_1$, the exact gradient of $\phi_{\mathrm{sat}}$ yields a pseudo-observation at **`+tau1`** (`-tau1` for `sat1_neg`). However, `solver.py` L459 forms `rhs = H1tW1 @ y1 + ...`, pulling $\hat{x}_i$ toward `y1[i]` rather than `±tau1`:
   - For exact hard-clipped saturation ($y_{1,i} = \pm\tau_1$, as in Study 2 F4 and F7), `y1[i] == ±tau1` identically, so **zero v1 confirmatory results are corrupted by this bug**.
   - If an **unclipped** outlier ever exceeds $\tau_1$ (e.g., $y_{1,10} = 10.0$ while $\tau_1 = 0.20, x_{\mathrm{true}} = 0.067$), `sat1_pos` triggers and pulls $\hat{x}_{10}$ to `1.939 rad/s` (`max_err = 1.874 rad/s`).
   - Even for a **hard-clipped isolated 1-sample spike** ($y_{1,10} = +\tau_1 = 0.20$ at $x_{\mathrm{true}} = 0.067$), `sat_sc1 = max(0.20*tau1, 3*sig1_rob) = 0.04` yields $v_{1,p}/\sigma_{\mathrm{sat}} = 3.33$, giving $w_{\mathrm{MCC}} \approx 0.41$ and pulling $\hat{x}_{10}$ to `0.181 rad/s` (`max_err = 0.115 rad/s`). This **mechanistically explains KITTI F7's failure** (`0.0404` vs. Student-$t$ `0.0147`).

---

## 3. Rigid-Body SE(3) Chain, Lever Arm, Operators, Bias Model & Complexity

| Component | Independent Verification Result | Status |
|---|---|---|
| **SE(3) Calibration Chain** (`data_io.py` L152) | `T_app_aev = T_app_lid @ inv(T_aev_lid) @ inv(T_imu_aev)` follows Boreas `T_a_b` (`b -> a`) convention exactly. $\det(\mathbf{R}_d)=1.000001$, $\|\mathbf{R}_d^\top\mathbf{R}_d-\mathbf{I}\|=1.35\times 10^{-6}$; $\det(\mathbf{R}_a)=1.000000$, $\|\mathbf{R}_a^\top\mathbf{R}_a-\mathbf{I}\|=1.55\times 10^{-6}$. | **VERIFIED** |
| **3D Lever-Arm Sign & Accuracy** (`solver.py` L76–101) | $\mathbf{r}_{2|1} = \mathbf{p}_2 - \mathbf{p}_1 = [-0.3988, +0.3311, +0.0294]^\top\,\mathrm{m}$ ($\|\mathbf{r}_{2|1}\|_2 = 0.5192\,\mathrm{m}$). Rigid-body transport $\mathbf{f}_2^{\mathrm{tr}} = \mathbf{f}_2 - (\dot{\boldsymbol{\omega}}\times\mathbf{r}_{2|1} + \boldsymbol{\omega}\times(\boldsymbol{\omega}\times\mathbf{r}_{2|1}))$ verified against exact analytic rotating body to $2.30\times 10^{-6}\,\mathrm{m/s^2}$. | **VERIFIED** |
| **Asynchronous Operators $\mathbf{H}_1, \mathbf{H}_2$** | Exact 2-nonzero piecewise-linear row weights summing to 1; timestamps clipped to $[0, N-1-10^{-12}]$ to keep `idx0+1` in-bounds. | **VERIFIED** |
| **Relative Bias Model** | First-difference random walk $q_b \|\mathbf{D}_1 \mathbf{b}\|_2^2 + 10^{-4}\|\mathbf{b} - b_0\mathbf{1}\|_2^2 + 10^{-8}\|\mathbf{b}\|_2^2$ (note tiny $10^{-8}\|\mathbf{b}\|_2^2$ ridge in `Pb` line 326 slightly distinct from Gaussian branch's $10^{-6}\mathbf{I}$ anchor toward 0). | **VERIFIED (minor notation note)** |
| **Computational Complexity** | Block matrix $\mathbf{A} \in \mathbb{R}^{2N\times 2N}$ has constant-bandwidth blocks (pentadiagonal $\mathbf{P}_x$, tridiagonal $\mathbf{M}_m, \mathbf{P}_b$). Empirical SuperLU benchmark over $N \in [250, 8000]$: $4.60, 5.77, 8.63, 13.29, 18.85, 33.06\,\mathrm{ms/iter}$ (log-log slope $0.631$ for $N\ge 1000$, confirming $\mathcal{O}(N)$ sparse scaling plus constant overhead). | **VERIFIED** |
| **"Cramér–Rao Efficiency Edge" Wording** (`main.tex` L171) | **UNSUPPORTED MATHEMATICAL CLAIM.** No Cramér–Rao Lower Bound (CRLB) or Asymptotic Relative Efficiency (ARE) derivation is provided—and moreover B4 Gaussian differs from K-MRDS in both `q_d2_gap` and `enable_mems_vib_lp` (see Phase 4). Must replace with factual statement of empirical clean-gap RMSE difference (1.3%–6.8% on $\omega$, 13.0%–17.2% on $a_x, a_y$). | **FAIL — MUST REVISE TEXT** |

---

## 4. Phase 2 Verdict

- **Phase 2 Gate Status:** **`PARTIAL`**
- Core mathematical formulation (variational objective, KKT optimality, SE(3) chain, lever-arm transport, asynchronous $\mathbf{H}_1,\mathbf{H}_2$, $\mathcal{O}(N)$ complexity, and the core logarithmic vs. polynomial scaling of Proposition 1) is **sound and numerically verified**.
- **Required Manuscript Corrections (no algorithmic change required to keep v1 valid, though bug #3 should be documented):**
  1. Fix Proposition 1 prose arithmetic in `main.tex` L102 (`139/18.9/7.6` $\to$ exact $\alpha/9$ values `124.6/17.9/7.52` or at $\alpha=0.10$: `121.1/17.7/7.50`, and clarify units are $\sigma_{1,\mathrm{eff}}$ not $\sigma_1$).
  2. State explicitly the local assumptions of Proposition 1 ($w(0)=1$, healthy IMU 2 $r_2\approx 0$, fixed scale $\sigma_{1,\mathrm{eff}}$, single-sample / same-rate ratio, local basin retention — not global convergence) and note the $f_2/f_1$ multi-rate density factor and Student-$t$ $w(0)=(\nu+1)/\nu$ normalization.
  3. Remove the unsupported `"Cramér–Rao efficiency edge"` phrasing (`main.tex` L171) and report empirical RMSE differences directly.
  4. Qualify monotonic descent post-warm-start as exact for unsaturated observations and active-set IRLS across rail boundaries, and document that `solver.py` assumes rail-clipped observations $|y_{1,i}|=\tau_1$ at saturated indices.
