# Stage K — Phase 3: Theory & Confound-Free Mechanism Audit (`THEORY_AUDIT.md`)

**Verification Script & Receipts:** `run_phase3_theory_audit.py`, `phase3_theory_numbers.json`, `phase3b_local_basin_retention.csv`, `CONFOUND_FREE_ALPHA_SWEEP.csv`.

---

## 1. Phase 3A — Corrected Proposition 1 (Exact Normalized Single-Sample & Multi-Rate Density Thresholds)

Consider a single observation instant with primary residual $u_1 = (y_1 - \hat{x}_1)/\sigma_{1,\mathrm{eff}}$, healthy secondary observation ($u_2 \approx 0$), physical precision ratio $\alpha = (\sigma_{1,\mathrm{nom}} / \sigma_{2,\mathrm{eff}})^2 \in (0, 1)$, and bounded primary fractional weight pull:
$$\frac{w_1(u_1)}{w_1(u_1) + \alpha_{\mathrm{eff}}\, w_2(0)} \le \gamma \;\Longleftrightarrow\; w_1(u_1) \le \tilde{\alpha}\, w_2(0), \qquad \tilde{\alpha} = \frac{\gamma}{1 - \gamma}\,\alpha_{\mathrm{eff}}.$$

### 1.1 Exact Normalization Consistency
- For **Huber** ($w(u) = \min(1, k/|u|)$) and **MCC/Welsch** ($w(u) = \exp(-u^2/(2c^2))$), $w(0) = 1$.
- For **Student-$t$**, whether implemented normalized as $w(u) = \nu / (\nu + u^2)$ ($w(0)=1$) **or** unnormalized as $w(u) = (\nu+1)/(\nu+u^2)$ ($w(0)=(\nu+1)/\nu$, as in `kmrds/solver.py` L118), applying the same kernel consistently to both sensors cancels the factor $(\nu+1)/\nu$ in $w_1(u_1)/w_2(0) = \nu/(\nu+u_1^2)$, giving the **exact consistent threshold**:
  $$u_{\mathrm{iso}}^{\mathrm{Huber}} = \frac{k}{\tilde{\alpha}}, \qquad u_{\mathrm{iso}}^{\mathrm{St-}t} = \sqrt{\nu\!\left(\frac{1}{\tilde{\alpha}} - 1\right)}, \qquad u_{\mathrm{iso}}^{\mathrm{MCC}} = c\sqrt{2\ln\!\left(\frac{1}{\tilde{\alpha}}\right)}.$$
  *(Note: the earlier Stage J expression $\sqrt{(\nu+1)/\tilde{\alpha} - \nu} = 17.9353$ mixed unnormalized $w_1(u)$ with $w_2(0)=1$ instead of $w_2(0)=(\nu+1)/\nu$; consistent normalization yields $15.1345$.)*

### 1.2 Verified Numerical Reference Table ($\gamma = 0.1 \Rightarrow \frac{\gamma}{1-\gamma} = \frac{1}{9}$, $\nu = 2.5$, $c = 2.5$, $k = 1.345$)

| Regime | $\alpha$ | Density Factor $f_2/f_1$ | $\alpha_{\mathrm{eff}}$ | $\tilde{\alpha}$ | **Huber** ($\sigma_{1,\mathrm{eff}}$) | **Student-$t$** (consistent $w_2(0)$) | **MCC / Welsch** ($\sigma_{1,\mathrm{eff}}$) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Accel (single-sample)** | `0.09717` | `1.0` | `0.09717` | `0.010797` | **`124.5755`** | **`15.1345`** | **`7.5237`** |
| **Accel (illustrative half-rate)** | `0.09717` | `0.5` | `0.048585` | `0.005398` | **`249.1510`** | **`21.4617`** | **`8.0790`** |
| **Gyro (single-sample)** | `0.32653` | `1.0` | `0.32653` | `0.036281` | **`37.0716`** | **`8.1490`** | **`6.4386`** |
| **Gyro (illustrative half-rate)** | `0.32653` | `0.5` | `0.163265` | `0.018141` | **`74.1431`** | **`11.6324`** | **`7.0796`** |

**Explicit Scope Clarification on Multi-Rate Density Factor:** Replacing $\alpha$ by $(f_2/f_1)\alpha = 0.5\alpha$ is an **illustrative local observation-density approximation** assuming uniform temporal smoothness across two consecutive primary samples per secondary sample; it is **NOT** a universal exact substitute for the full sparse banded normal equations $\mathbf{H}_1^\top \mathbf{W}_1 \mathbf{H}_1 + \mathbf{H}_2^\top \mathbf{W}_2 \mathbf{H}_2 + \mathbf{P}_x$.

---

## 2. Phase 3B — Local IRLS Basin Retention, Invariant-Interval Theorem & Counterexamples

We strictly separate four distinct mathematical properties of the scalar single-sample IRLS iteration around a healthy secondary reading $y_2 = 0$ and a faulty primary reading $y_1 = u \sigma_1$ ($u > 0$, secondary scale $\sigma_2 = \sigma_1 / \sqrt{\alpha}$, normalized weights $w_m(0) = 1$):
$$x^{(t+1)} = T(x^{(t)}) := \frac{w_1\!\left(\frac{y_1 - x^{(t)}}{\sigma_1}\right)\, y_1}{w_1\!\left(\frac{y_1 - x^{(t)}}{\sigma_1}\right) + \alpha\, w_2\!\left(\frac{x^{(t)}}{\sigma_2}\right)}.$$

### 2.1 Four Explicitly Separated Properties
1. **First-step weight dominance (Proposition 1):** At $x^{(0)} = 0$, $x^{(1)}/y_1 \le \gamma \iff w_1(u) \le \tilde{\alpha}$. Note that for **fixed $\alpha > 0$**:
   - **Huber:** $x^{(1)} = \frac{k u}{k + \alpha u}\,\sigma_1 \xrightarrow{u\to\infty} \frac{k}{\alpha}\sigma_1 > 0$ (bounded away from 0!).
   - **Normalized Student-$t$:** $x^{(1)} = \frac{\nu u}{\nu + \alpha(\nu + u^2)}\,\sigma_1 \sim \frac{\nu}{\alpha u}\sigma_1 \xrightarrow{u\to\infty} 0$!
   - **MCC:** $x^{(1)} = \frac{u e^{-u^2/(2c^2)}}{e^{-u^2/(2c^2)} + \alpha}\,\sigma_1 \xrightarrow{u\to\infty} 0$ super-exponentially.
2. **Sufficient Invariant-Interval Condition (Proposition 2 — Partial Basin-Retention Theorem):**
   Fix any healthy-neighborhood radius $r = \delta \sigma_1 > 0$ (or $r = \beta \sigma_2 = \beta\sigma_1/\sqrt{\alpha}$) such that $w_2(r/\sigma_2) > 0$. Since $T(x) \ge 0$ on $[0, r]$ and $w_1(\cdot), w_2(\cdot)$ are non-increasing on $[0, \infty)$:
   $$T([0, r]) \subseteq [0, r] \quad\Longleftarrow\quad u > \frac{r}{\sigma_1} \;\;\text{and}\;\; w_1\!\left(u - \frac{r}{\sigma_1}\right)\!\left(\frac{y_1}{r} - 1\right) \le \alpha\, w_2\!\left(\frac{r}{\sigma_2}\right).$$
   By Brouwer's fixed-point theorem, $T$ then possesses at least one fixed point $x^* \in [0, r]$, and starting from any $x^{(0)} \in [0, r]$, **every IRLS iterate $x^{(t)}$ remains permanently trapped inside the healthy neighborhood $[0, r]$**.
   - **Huber fails unconditionally for small $\alpha$:** With $r = \beta \sigma_2$, $\lim_{u\to\infty} w_1(u - \beta/\sqrt{\alpha})(u\sqrt{\alpha}/\beta - 1) = k\sqrt{\alpha}/\beta$. For $\alpha < (k/(\beta w_2(\beta)))^2$, Huber violates the invariant condition for ALL $u > 0$, and numerically escapes to $x^*/y_1 \ge 0.916$ across all $u \in [5, 500]$ (`phase3b_local_basin_retention.csv`).
   - **Student-$t$ DOES retain the healthy basin for sufficiently large $u$ (explicit counterexample to overly broad claims!):** Because $w_1(u-\delta)(u/\delta - 1) \sim \nu/(\delta u) \to 0$, normalized Student-$t$ satisfies BOTH $T([0,r]) \subseteq [0,r]$ and local contraction $|T'(x^*)| < 1$ once $u$ is sufficiently large. In `phase3b_local_basin_retention.csv` (physical scale $\sigma_2 = \sigma_1/\sqrt{\alpha}$):
     - At $\alpha = 0.09717$: Student-$t$ escapes at $u=10$ ($x^*/y_1 = 0.980$) and $u=15$ ($0.170$), **but retains the healthy basin at $u=25$** ($x^*/y_1 = 0.0450$, $|T'(x^*)|=0.179 < 1$) and $u=50$ ($0.0105$, $|T'(x^*)|=0.042 < 1$).
     - At $\alpha = 0.01$: Student-$t$ escapes for $u \le 25$ ($0.997$), **but retains the healthy basin at $u=100$** ($0.0264$, $|T'(x^*)|=0.106 < 1$) and $u=500$ ($0.0010$, $|T'(x^*)|=0.004 < 1$).
     - **Therefore, one MUST NOT claim that Student-$t$ always snaps back to the faulty sensor!** Its genuine limitation relative to MCC is its **polynomially wider intermediate breakdown band** ($u \in [10, 20]$ at $\alpha=0.09717$; $u \in [15, 50]$ at $\alpha=0.01$) where realistic automotive IMU faults occur.
   - **MCC/Welsch:** Achieves invariant-interval retention AND extreme local contraction ($|T'(x^*)| < 10^{-4}$) already by $u=10$ at $\alpha=0.09717$ ($x^*/y_1 = 0.00365, |T'|=0.058$) and $u=15$ at $\alpha=0.01$ ($x^*/y_1 = 2\times 10^{-6}, |T'|=5.5\times 10^{-5}$).
3. **Local convergence:** Where $T([0,r]) \subseteq [0,r]$ and $\sup_{x\in[0,r]} |T'(x)| < 1$, Banach's contraction theorem guarantees unique local geometric convergence to $x^* \in [0,r]$ from any $x^{(0)} \in [0,r]$.
4. **Global convergence of the full nonconvex multi-rate smoother:** **NOT PROVED AND FALSE IN GENERAL.** Because the MCC objective is nonconvex, initializing near the faulty primary sensor leaves MCC trapped at the faulty local minimum (verified directly in Phase 3C `Parity_OFF_All`).

---

## 3. Phase 3C — Confound-Free Multi-Rate $\alpha$-Sweep (`CONFOUND_FREE_ALPHA_SWEEP.csv`)

Replacing the confounded v1 `S4_AlphaSweep_Prop1` (`enable_step_fault=(kname=="correntropy")` at a single sub-threshold $10\sigma_1$ jump), we evaluated **Gaussian, Huber, Student-$t$ (Unnormalized), Student-$t$ (Normalized), and MCC** under **100% identical initialization and identical parity settings** across $\alpha \in \{0.25, 0.10, 0.04, 0.01\}$ and fault magnitudes $A/\sigma_1 \in \{3, 6, 10, 15, 25, 50\}$ (5 Monte Carlo trials each, 200.2 Hz / 100 Hz asynchronous multi-rate smoother):

### 3.1 Summary of Fault-Span RMSE (rad/s) Under Identical Parity Settings

| Regime & $\alpha$ | $A/\sigma_1$ | $A/\sigma_{\mathrm{diff}}$ | Gaussian | Huber | Stud-$t$ (Unnorm) | Stud-$t$ (Norm) | **MCC** | Mechanistic Interpretation |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **`Parity_OFF_All` (ANY $\alpha$, ANY $A$)** | `3..50` | `0.3..22.4` | `0.011–0.199` | `0.011–0.198` | `0.011–0.199` | `0.011–0.199` | **`0.011–0.199`** | **ALL kernels (including MCC) fail completely without parity init!** |
| **`Parity_ON_All`, $\alpha=0.25$** | `25` | `11.18` | `0.0921` | `0.0963` | `0.0983` | `0.0982` | `0.0973` | **Below jump-asymmetry/edge detector margin — ALL kernels fail.** |
| **`Parity_ON_All`, $\alpha=0.25$** | `50` | `22.36` | `0.1841` | `0.1948` | **`0.0161`** | **`0.0160`** | **`0.0031`** | **Both Student-$t$ & MCC succeed** (confirms 3B counterexample!); Huber snaps back. |
| **`Parity_ON_All`, $\alpha=0.10$** | `50` | `15.08` | `0.1927` | `0.1963` | `0.1967` | `0.1966` | **`0.0040`** | **MCC-only isolation regime:** Huber & both Student-$t$ variants snap back! |
| **`Parity_ON_All`, $\alpha=0.04$** | `50` | `9.81` | `0.1967` | `0.1973` | `0.1973` | `0.1972` | **`0.0064`** | **MCC-only isolation regime:** Huber & both Student-$t$ variants snap back! |
| **`Parity_ON_All`, $\alpha=0.01$** | `50` | `4.98` | `0.1987` | `0.1986` | `0.1987` | `0.1986` | `0.0806` | Near detector threshold (`4.98 sigma_diff`): MCC succeeds on 3/5 trials; others fail 5/5. |

**Key Takeaways:**
1. **Confound Completely Eliminated:** With identical parity enabled on all kernels, MCC's advantage over Huber and both normalized/unnormalized Student-$t$ is **real and mechanistically matches Proposition 1 + Proposition 2**, appearing precisely in the intermediate asymmetric-precision regime ($\alpha \le 0.10$) once the $M=2$ parity initializer enters the healthy basin!
2. **Honest Failure Regimes Exposed:** (i) Without parity initialization (`Parity_OFF_All`), MCC fails identically to Gaussian/Huber/Student-$t$ across all tested sustained steps; (ii) below the parity detector's edge-trigger margin ($A/\sigma_{\mathrm{diff}} \lesssim 5$–$11$ under strong underlying motion), ALL kernels including MCC fail; (iii) at moderate precision asymmetry ($\alpha = 0.25$) and very large fault ($A/\sigma_1 = 50$), Student-$t$ ALSO recovers (though with 5× higher residual error `0.0160` vs MCC `0.0031`).
3. **Descent & Stationarity Qualification:** Exact half-quadratic MM monotonicity holds strictly post-warm-start (`it >= 4`) on unsaturated observations; across active-set rail switches ($\hat{x}_i$ crossing $\pm\tau_1$), monotonic descent is verified empirically as an active-set IRLS property rather than an unconditional global MM guarantee.
