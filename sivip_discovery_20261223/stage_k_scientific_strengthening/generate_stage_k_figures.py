#!/usr/bin/env python3
"""
Stage K Figure Regeneration for manuscript_v1_2/ ONLY (preserves all v1 and v1.1 figures untouched!):
  - fig1_proposition1.pdf: Fixes Student-t consistent normalization sqrt(nu*(1/alpha - 1)) and
    y-axis label (sigma_{1,eff}), and updates Panel (b) with consistent wording.
  - fig2_real_tunnel_dropouts.pdf: Adds preprocessing-matched B4_M bar alongside native B4 and K-MRDS
    so vertical a_z preprocessing attribution is visually transparent!
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = "sivip_discovery_20261223"
OUT_G = os.path.join(ROOT, "stage_g")
OUT_J = os.path.join(ROOT, "stage_j_hardening")
FIG_K = os.path.join(ROOT, "stage_k_scientific_strengthening/manuscript_v1_2")
os.makedirs(FIG_K, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "Times New Roman"],
    "font.size": 8.5,
    "axes.titlesize": 9.0,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.8,
    "ytick.labelsize": 7.8,
    "legend.fontsize": 6.6,
    "lines.linewidth": 1.35,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "--",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

COL_KMRDS = "#005AB5"
COL_GT = "#111111"
COL_B0 = "#DC3220"
COL_B4 = "#E69F00"
COL_B4M = "#56B4E9"
COL_B5 = "#009E73"
COL_B6 = "#CC79A7"
COL_RAW = "#999999"


def make_fig1():
    df3 = pd.read_csv(os.path.join(OUT_G, "study3_ablations.csv"))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.05, 2.85), dpi=300, gridspec_kw={"width_ratios": [1.18, 1.0]})

    alphas = np.logspace(-3, np.log10(0.45), 300)
    k_h, nu_t, c_m = 1.345, 2.5, 2.5
    # Exact consistent-normalization thresholds (gamma=0.1 -> alpha_tilde = alpha/9)
    a_tilde = alphas / 9.0
    u_hub = k_h / a_tilde
    u_st = np.sqrt(nu_t * (1.0 / a_tilde - 1.0))
    u_mcc = c_m * np.sqrt(2.0 * np.log(1.0 / a_tilde))
    u_mcc_eq = c_m * np.sqrt(2.0 * np.log(1.0 / alphas))

    ax1.loglog(alphas, u_hub, color=COL_B5, ls="-.", label=r"Huber $O(\alpha^{-1})$ ($\gamma=0.1$)")
    ax1.loglog(alphas, u_st, color=COL_B6, ls="--", label=r"Student-$t$ $O(\alpha^{-1/2})$ ($\gamma=0.1$)")
    ax1.loglog(alphas, u_mcc, color=COL_KMRDS, lw=1.8, label=r"MCC $O(\sqrt{\ln\alpha^{-1}})$ ($\gamma=0.1$)")
    ax1.loglog(alphas, u_mcc_eq, color=COL_KMRDS, ls=":", lw=1.2, label=r"MCC equal-weight ($w_1=\alpha$)")
    ax1.axvspan(0.08, 0.12, color="#E69F00", alpha=0.16, label=r"Boreas-RT accel ($\alpha\approx 0.097$)")
    ax1.axvspan(0.28, 0.36, color="#56B4E9", alpha=0.18, label=r"Boreas-RT gyro ($\alpha\approx 0.33$)")
    ax1.set_xlabel(r"Heterogeneous precision ratio $\alpha = (\sigma_1 / \sigma_{2,\mathrm{eff}})^2$")
    ax1.set_ylabel(r"Local threshold $u_{\mathrm{iso}}$ ($\sigma_{1,\mathrm{eff}}$)")
    ax1.set_title(r"(a) Proposition 1 ($\gamma=0.1$, consistent $w_2(0)$)")
    ax1.set_ylim(2, 15000)
    ax1.invert_xaxis()
    ax1.legend(loc="upper left", frameon=True, framealpha=0.93, ncol=1, fontsize=6.2)

    cases = [
        ("wz", "F5_DMU_StepBiasJump", r"$\omega_z$ F5" + "\n(Jump)"),
        ("wz", "F8_DMU_Frozen", r"$\omega_z$ F8" + "\n(Frozen)"),
        ("ay", "F5_DMU_StepBiasJump", r"$a_y$ F5" + "\n(Jump)"),
    ]
    klist = [
        ("A1_Kernel_Gaussian", "Gaussian", COL_B4),
        ("A2_Kernel_Huber", "Huber", COL_B5),
        ("A3_Kernel_StudentT", "Student-$t$", COL_B6),
        ("Full_KMRDS", "MCC (K-MRDS)", COL_KMRDS),
    ]
    x = np.arange(len(cases))
    bw = 0.19
    for ki, (kkey, klbl, col) in enumerate(klist):
        vals = []
        for ch, sc, _ in cases:
            sub = df3[(df3["channel"] == ch) & (df3["scenario"] == sc) & (df3["ablation"] == kkey)]
            ref = df3[(df3["channel"] == ch) & (df3["scenario"] == sc) & (df3["ablation"] == "A1_Kernel_Gaussian")]["rmse_all"].mean()
            vals.append(100.0 * sub["rmse_all"].mean() / ref)
        ax2.bar(x + (ki - 1.5) * bw, vals, bw, color=col, label=klbl)
    ax2.axhline(100.0, color="#555555", ls=":", lw=0.8)
    ax2.set_xticks(x)
    ax2.set_xticklabels([c[2] for c in cases])
    ax2.set_ylabel("RMSE relative to Gaussian (%)")
    ax2.set_ylim(0, 132)
    ax2.set_title("(b) Locked Tunnel Kernel Ablation (N=40)")
    ax2.legend(loc="upper center", frameon=True, framealpha=0.93, ncol=2, fontsize=6.4)

    fig.tight_layout(pad=0.75)
    out = os.path.join(FIG_K, "fig1_proposition1.pdf")
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print("Saved", out)


def make_fig2():
    tr = np.load(os.path.join(OUT_G, "traces_for_figures.npz"))
    df1 = pd.read_csv(os.path.join(OUT_G, "study1_real_dropouts.csv"))
    df1_m = pd.read_csv(os.path.join(OUT_J, "phase4_matched_controls_study1.csv"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.05, 2.75), dpi=300, gridspec_kw={"width_ratios": [1.18, 1.05]})

    t = tr["real_drop_wz_t"]
    g0, g1 = tr["real_drop_wz_gap"]
    sel = (t >= g0 - 0.35) & (t <= g1 + 0.35)
    t1 = tr["real_drop_wz_t1"]; y1 = tr["real_drop_wz_y1"]
    sel1 = (t1 >= g0 - 0.35) & (t1 <= g1 + 0.35)

    ax1.axvspan(g0, g1, color="#FFD6D6", alpha=0.55, label=f"Real DMU41 dropout ({(g1-g0)*1e3:.0f} ms)")
    ax1.plot(t[sel], tr["real_drop_wz_gt"][sel], color=COL_GT, lw=1.8, label="Applanix INS (Ref.)")
    ax1.scatter(t1[sel1], y1[sel1], color=COL_RAW, s=7, alpha=0.55, zorder=2, label="Observed DMU41 (200 Hz)")
    ax1.plot(t[sel], tr["real_drop_wz_b0"][sel], color=COL_B0, ls="--", lw=1.3, label="B0 Linear interp.")
    ax1.plot(t[sel], tr["real_drop_wz_kmrds"][sel], color=COL_KMRDS, lw=1.6, label="K-MRDS")
    ax1.set_xlabel("Time relative to dropout center (s)")
    ax1.set_ylabel(r"Yaw rate $\omega_z$ (rad/s)")
    ax1.set_title("(a) Real Tunnel DMU41 Driver Dropout")
    ax1.legend(loc="lower left", frameon=True, framealpha=0.92, fontsize=6.3)

    chs = ["wx", "wy", "wz", "ax", "ay", "az"]
    red_k, red_b4, red_b4m, ci_lo, ci_hi = [], [], [], [], []
    rng = np.random.default_rng(7)
    for ch in chs:
        sub = df1[df1["channel"] == ch]
        subm = df1_m[(df1_m["channel"] == ch) & (df1_m["method"] == "B4_Matched_VibLP_QGap")]
        b0 = sub[sub["method"] == "B0_DMU_Linear"].set_index("gap_id")["rmse_gap"]
        km = sub[sub["method"] == "KMRDS_Proposed"].set_index("gap_id")["rmse_gap"].reindex(b0.index)
        b4 = sub[sub["method"] == "B4_Gauss_MR_DualRTS"].set_index("gap_id")["rmse_gap"].reindex(b0.index)
        b4m = subm.set_index("gap_id")["rmse_gap"].reindex(b0.index)
        r_k = 100.0 * (b0.mean() - km.mean()) / b0.mean()
        r_4 = 100.0 * (b0.mean() - b4.mean()) / b0.mean()
        r_4m = 100.0 * (b0.mean() - b4m.mean()) / b0.mean()
        idx = rng.integers(0, len(b0), size=(4000, len(b0)))
        br = 100.0 * (b0.values[idx].mean(axis=1) - km.values[idx].mean(axis=1)) / b0.values[idx].mean(axis=1)
        red_k.append(r_k); red_b4.append(r_4); red_b4m.append(r_4m)
        ci_lo.append(r_k - np.percentile(br, 2.5)); ci_hi.append(np.percentile(br, 97.5) - r_k)

    x = np.arange(len(chs))
    w = 0.26
    ax2.bar(x - w, red_b4, w, color=COL_B4, alpha=0.9, label="B4 Native")
    ax2.bar(x, red_b4m, w, color=COL_B4M, alpha=0.92, label=r"B4$_{\mathrm{M}}$ Matched")
    ax2.bar(x + w, red_k, w, color=COL_KMRDS, yerr=[ci_lo, ci_hi], capsize=2.0, error_kw={"lw": 0.85}, label="K-MRDS (95% CI)")
    ax2.axhline(0, color="#333333", lw=0.75)
    ax2.set_xticks(x)
    ax2.set_xticklabels([r"$\omega_x$", r"$\omega_y$", r"$\omega_z$", r"$a_x$", r"$a_y$", r"$a_z$"])
    ax2.set_ylim(-15, 86)
    ax2.set_ylabel("Gap RMSE reduction vs B0 (%)")
    ax2.set_title(f"(b) All {df1['gap_id'].nunique()} Real Dropouts (6 Axes)")
    ax2.legend(loc="upper right", frameon=True, framealpha=0.93, fontsize=6.3)

    fig.tight_layout(pad=0.75)
    out = os.path.join(FIG_K, "fig2_real_tunnel_dropouts.pdf")
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print("Saved", out)


if __name__ == "__main__":
    make_fig1()
    make_fig2()
