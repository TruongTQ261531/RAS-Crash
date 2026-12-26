# VIBR — Updated Timing-Uncertainty-Aware Formulation (Gate U)

## 1. Extension from Nominal VIBR to Uncertain Visual Timing

Under the S0c Timing-Uncertainty Protocol Amendment (Option B), the camera-to-Applanix clock offset $\delta$ (`t_physical = t_camera + delta`) is **not** assumed known to within `5 ms`. Instead, $\delta$ lies in a predeclared admissible interval $\mathcal{D} = [\delta_{\min}, \delta_{\max}]$.

For each fixed candidate offset $\delta \in \mathcal{D}$, all camera intervals within a window shift coherently to $[\tau_{j-1} + \delta, \tau_j + \delta]$ (respecting a common offset within the window), yielding the shifted zero-order-hold operator $H(\delta)$ and the conditional feasible set:
$$\mathcal{F}(\delta) = \left\{ x \in \mathbb{R}^N \;\middle|\; |x_i - y_i| \le \eta_{\text{imu}} \; (i \in \mathcal{O}), \quad |x_{i+1}-x_i| \le L_{\max}(t_{i+1}-t_i), \quad |H_j(\delta) x - b_j| \le \varepsilon_j \; (j \in \mathcal{V}_{\text{cam}}) \right\}.$$

The admissible reconstruction set under timing uncertainty is the **union** (never the intersection) over mutually exclusive offset hypotheses:
$$\mathcal{F}_{\mathcal{D}} = \bigcup_{\delta \in \mathcal{D}} \mathcal{F}(\delta).$$

## 2. Provably Conservative Finite-Grid Continuous Enclosure

Let $\{\delta_1, \dots, \delta_K\}$ be a uniform cell-center grid covering $[\delta_{\min}, \delta_{\max}]$ with worst-case half-spacing $h/2 = (\delta_{\max} - \delta_{\min}) / (2K)$. For any continuous $\delta \in [\delta_m - h/2, \delta_m + h/2]$ and any waveform $x$ satisfying the slew-rate bound $|x(t') - x(t)| \le L_{\max} |t' - t|$:
$$\left| \int_{\tau_{j-1}+\delta}^{\tau_j+\delta} x(t)\,dt - \int_{\tau_{j-1}+\delta_m}^{\tau_j+\delta_m} x(t)\,dt \right| = \left| \int_{\tau_{j-1}+\delta_m}^{\tau_j+\delta_m} \big(x(t + \delta - \delta_m) - x(t)\big)\,dt \right| \le L_{\max}\,\Delta_j\,\frac{h}{2}.$$

Therefore, inflating each visual strip bound at grid point $\delta_m$ to $\tilde{\varepsilon}_j = \varepsilon_j + L_{\max}\Delta_j (h/2)$ produces a provably conservative outer enclosure:
$$\mathcal{F}_{\mathcal{D}} \;\subseteq\; \widetilde{\mathcal{F}}_{\mathcal{D}} = \bigcup_{m=1}^K \widetilde{\mathcal{F}}(\delta_m).$$

For any linear target $c^\top x$, exact conservative projections are computed via:
$$\ell_{\mathcal{D}}(c) = \min_{m:\,\widetilde{\mathcal{F}}(\delta_m) \neq \emptyset} \min_{x \in \widetilde{\mathcal{F}}(\delta_m)} c^\top x, \qquad u_{\mathcal{D}}(c) = \max_{m:\,\widetilde{\mathcal{F}}(\delta_m) \neq \emptyset} \max_{x \in \widetilde{\mathcal{F}}(\delta_m)} c^\top x.$$

## 3. Abstention Rules and Explicit Limitations

- **Empty-union abstention:** If $\widetilde{\mathcal{F}}(\delta_m) = \emptyset$ for all $m = 1, \dots, K$, the visual and inertial constraints are contradictory across every admissible offset; VIBR abstains.
- **Observability-width abstention:** If $u_{\mathcal{D}}(c) - \ell_{\mathcal{D}}(c) > W_{\max}$, observability is insufficient; VIBR abstains.
- **Explicit limitations:** Containment holds mathematically **only** when the true waveform satisfies the slew bound $L_{\max}$, true observation/visual errors lie within $(\eta_{\text{imu}}, \varepsilon_j)$, and true $\delta \in \mathcal{D}$. High-frequency dynamics above the 10 Hz camera Nyquist rate cannot be reconstructed from 10 Hz video alone and are bounded only by $L_{\max}$.
