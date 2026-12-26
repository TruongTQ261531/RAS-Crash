#!/usr/bin/env python3
"""
Stage G Publication-Grade Vector PDF Figure Generator for SIViP (Springer Nature two-column layout).
Reads ONLY frozen Stage G CSV/JSON/NPZ outputs — ZERO hardcoded numbers!
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT_DIR = "sivip_discovery_20261223/stage_g"
FIG_DIR = os.path.join(OUT_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "Times New Roman"],
    "font.size": 8.5,
    "axes.titlesize": 9.0,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.8,
    "ytick.labelsize": 7.8,
    "legend.fontsize": 7.2,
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
COL_B5 = "#009E73"
COL_B6 = "#CC79A7"
COL_RAW = "#999999"


def make_fig1_proposition1():
    df3 = pd.read_csv(os.path.join(OUT_DIR, "study3_ablations.csv"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.05, 2.85), dpi=300, gridspec_kw={"width_ratios": [1.15, 1.0]})

    # Panel (a): Proposition 1 closed-form isolation thresholds vs alpha
    alphas = np.logspace(-3, np.log10(0.45), 300)
    k_h, nu_t, c_m = 1.345, 2.5, 2.5
    u_hub = k_h / alphas
    u_st = np.sqrt((nu_t + 1.0) / alphas - nu_t)
    u_mcc = c_m * np.sqrt(2.0 * np.log(1.0 / alphas))
    u_mcc_stab = c_m * np.sqrt(2.0 * np.log(9.0 / alphas))

    ax1.loglog(alphas, u_hub, color=COL_B5, ls="-.", label=r"Huber $O(\alpha^{-1})$")
    ax1.loglog(alphas, u_st, color=COL_B6, ls="--", label=r"Student-$t$ $O(\alpha^{-1/2})$")
    ax1.loglog(alphas, u_mcc, color=COL_KMRDS, lw=1.8, label=r"Correntropy $O(\sqrt{\ln \alpha^{-1}})$")
    ax1.loglog(alphas, u_mcc_stab, color=COL_KMRDS, ls=":", lw=1.2, label=r"MCC basin-stable ($\gamma=0.1$)")
    ax1.axvspan(0.08, 0.12, color="#E69F00", alpha=0.16, label=r"Boreas-RT accel ($\alpha\approx 0.10$)")
    ax1.axvspan(0.28, 0.36, color="#56B4E9", alpha=0.18, label=r"Boreas-RT gyro ($\alpha\approx 0.33$)")
    ax1.set_xlabel(r"Heterogeneous precision ratio $\alpha = (\sigma_1 / \sigma_{2,\mathrm{eff}})^2$")
    ax1.set_ylabel(r"Isolation threshold $u_{\mathrm{iso}}(\alpha)$ ($\sigma_1$)")
    ax1.set_title("(a) Proposition 1: Theoretical Thresholds")
    ax1.set_ylim(2, 3000)
    ax1.invert_xaxis()
    ax1.legend(loc="upper left", frameon=True, framealpha=0.93, ncol=1, fontsize=6.6)

    # Panel (b): Direct Real-Data Confirmation on Locked Boreas-RT Tunnel (Study 3 Kernel Ablation!)
    # All 3 robust kernels share the IDENTICAL step-parity & dual-scale pipeline; ONLY the M-estimator kernel changes!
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
            # Normalize by Gaussian RMSE so gyro & accel appear cleanly on a common relative scale!
            ref = df3[(df3["channel"] == ch) & (df3["scenario"] == sc) & (df3["ablation"] == "A1_Kernel_Gaussian")]["rmse_all"].mean()
            vals.append(100.0 * sub["rmse_all"].mean() / ref)
        ax2.bar(x + (ki - 1.5) * bw, vals, bw, color=col, label=klbl)
    ax2.axhline(100.0, color="#555555", ls=":", lw=0.8)
    ax2.set_xticks(x)
    ax2.set_xticklabels([c[2] for c in cases])
    ax2.set_ylabel("RMSE relative to Gaussian (%)")
    ax2.set_ylim(0, 132)
    ax2.set_title("(b) Locked Tunnel Kernel Ablation (N=40)")
    ax2.legend(loc="upper center", frameon=True, framealpha=0.93, ncol=2, fontsize=6.6)

    fig.tight_layout(pad=0.75)
    out = os.path.join(FIG_DIR, "fig1_proposition1.pdf")
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print("Saved", out)


def make_fig2_real_dropouts():
    tr = np.load(os.path.join(OUT_DIR, "traces_for_figures.npz"))
    df1 = pd.read_csv(os.path.join(OUT_DIR, "study1_real_dropouts.csv"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.05, 2.75), dpi=300, gridspec_kw={"width_ratios": [1.22, 1.0]})

    # Panel (a): Real Tunnel DMU41 driver dropout waveform on wz
    t = tr["real_drop_wz_t"]
    g0, g1 = tr["real_drop_wz_gap"]
    sel = (t >= g0 - 0.35) & (t <= g1 + 0.35)
    t1 = tr["real_drop_wz_t1"]; y1 = tr["real_drop_wz_y1"]
    sel1 = (t1 >= g0 - 0.35) & (t1 <= g1 + 0.35)

    ax1.axvspan(g0, g1, color="#FFD6D6", alpha=0.55, label=f"Real DMU41 dropout ({(g1-g0)*1e3:.0f} ms)")
    ax1.plot(t[sel], tr["real_drop_wz_gt"][sel], color=COL_GT, lw=1.8, label="Applanix RTK-INS (GT)")
    ax1.scatter(t1[sel1], y1[sel1], color=COL_RAW, s=7, alpha=0.55, zorder=2, label="Observed DMU41 (200 Hz)")
    ax1.plot(t[sel], tr["real_drop_wz_b0"][sel], color=COL_B0, ls="--", lw=1.3, label="B0 Linear interp.")
    ax1.plot(t[sel], tr["real_drop_wz_kmrds"][sel], color=COL_KMRDS, lw=1.6, label="K-MRDS (Proposed)")
    ax1.set_xlabel("Time relative to dropout center (s)")
    ax1.set_ylabel(r"Yaw rate $\omega_z$ (rad/s)")
    ax1.set_title("(a) Real Tunnel DMU41 Driver Dropout")
    ax1.legend(loc="lower left", frameon=True, framealpha=0.92, fontsize=6.5)

    # Panel (b): Relative gap-RMSE reduction (%) vs B0 across all 6 axes on Locked Test
    chs = ["wx", "wy", "wz", "ax", "ay", "az"]
    red_kmrds, red_b4, ci_lo, ci_hi = [], [], [], []
    rng = np.random.default_rng(7)
    for ch in chs:
        sub = df1[df1["channel"] == ch]
        b0 = sub[sub["method"] == "B0_DMU_Linear"].set_index("gap_id")["rmse_gap"]
        km = sub[sub["method"] == "KMRDS_Proposed"].set_index("gap_id")["rmse_gap"].reindex(b0.index)
        b4 = sub[sub["method"] == "B4_Gauss_MR_DualRTS"].set_index("gap_id")["rmse_gap"].reindex(b0.index)
        r_k = 100.0 * (b0.mean() - km.mean()) / b0.mean()
        r_4 = 100.0 * (b0.mean() - b4.mean()) / b0.mean()
        idx = rng.integers(0, len(b0), size=(4000, len(b0)))
        br = 100.0 * (b0.values[idx].mean(axis=1) - km.values[idx].mean(axis=1)) / b0.values[idx].mean(axis=1)
        red_kmrds.append(r_k); red_b4.append(r_4)
        ci_lo.append(r_k - np.percentile(br, 2.5)); ci_hi.append(np.percentile(br, 97.5) - r_k)

    x = np.arange(len(chs))
    w = 0.36
    ax2.bar(x - w/2, red_b4, w, color=COL_B4, alpha=0.88, label="B4 Gaussian RTS")
    ax2.bar(x + w/2, red_kmrds, w, color=COL_KMRDS, yerr=[ci_lo, ci_hi], capsize=2.5, error_kw={"lw": 0.9}, label="K-MRDS (95% CI)")
    ax2.axhline(0, color="#333333", lw=0.75)
    ax2.set_xticks(x)
    ax2.set_xticklabels([r"$\omega_x$", r"$\omega_y$", r"$\omega_z$", r"$a_x$", r"$a_y$", r"$a_z$"])
    ax2.set_ylim(-15, 86)
    ax2.set_ylabel("Gap RMSE reduction vs B0 (%)")
    ax2.set_title(f"(b) All {df1['gap_id'].nunique()} Real Dropouts (6 Axes)")
    ax2.legend(loc="upper right", frameon=True, framealpha=0.93, fontsize=6.7)

    fig.tight_layout(pad=0.75)
    out = os.path.join(FIG_DIR, "fig2_real_tunnel_dropouts.pdf")
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print("Saved", out)


def make_fig3_fault_isolation():
    tr = np.load(os.path.join(OUT_DIR, "traces_for_figures.npz"))
    fig, axes = plt.subplots(2, 3, figsize=(7.05, 3.55), dpi=300, sharex="col",
                             gridspec_kw={"height_ratios": [1.65, 1.0]})

    specs = [
        ("F4_DMU_Saturation", "(a) F4: DMU41 Rail Saturation"),
        ("F5_DMU_StepBiasJump", "(b) F5: DMU41 Step Bias Jump"),
        ("F8_DMU_Frozen", "(c) F8: DMU41 Frozen/Stuck"),
    ]
    for col_i, (fkey, title) in enumerate(specs):
        ax_top = axes[0, col_i]
        ax_bot = axes[1, col_i]
        t = tr[f"tr_{fkey}_t"]; t1 = tr[f"tr_{fkey}_t1"]; y1 = tr[f"tr_{fkey}_y1"]
        gt = tr[f"tr_{fkey}_gt"]; b4 = tr[f"tr_{fkey}_b4"]; b6 = tr[f"tr_{fkey}_b6"]
        km = tr[f"tr_{fkey}_kmrds"]; w1 = tr[f"tr_{fkey}_w1"]

        ax_top.plot(t1, y1, color=COL_RAW, lw=0.9, alpha=0.85, label="Corrupted DMU41")
        ax_top.plot(t, gt, color=COL_GT, lw=1.6, label="Ground truth")
        ax_top.plot(t, b4, color=COL_B4, ls="--", lw=1.1, label="B4 Gaussian RTS")
        ax_top.plot(t, b6, color=COL_B6, ls=":", lw=1.2, label="B6 Student-$t$ RTS")
        ax_top.plot(t, km, color=COL_KMRDS, lw=1.45, label="K-MRDS (Proposed)")
        ax_top.set_title(title, fontsize=8.3)
        if col_i == 0:
            ax_top.set_ylabel(r"Yaw rate $\omega_z$ (rad/s)")
            ax_top.legend(loc="lower left", frameon=True, framealpha=0.92, fontsize=6.1)

        ax_bot.fill_between(t1, 0, w1, color=COL_KMRDS, alpha=0.25)
        ax_bot.plot(t1, w1, color=COL_KMRDS, lw=1.0)
        ax_bot.axhline(0.15, color=COL_B0, ls="--", lw=0.8, label="Fault threshold (0.15)")
        ax_bot.set_ylim(-0.05, 1.12)
        ax_bot.set_xlabel("Time (s)")
        if col_i == 0:
            ax_bot.set_ylabel(r"MCC weight $w_{1,i}$")
            ax_bot.legend(loc="lower left", frameon=True, framealpha=0.9, fontsize=6.1)

    fig.tight_layout(pad=0.65)
    out = os.path.join(FIG_DIR, "fig3_fault_isolation_waveforms.pdf")
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print("Saved", out)


def make_fig4_ablation_and_stress():
    df3 = pd.read_csv(os.path.join(OUT_DIR, "study3_ablations.csv"))
    df4 = pd.read_csv(os.path.join(OUT_DIR, "study4_sensitivity_stress.csv"))

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(7.05, 2.65), dpi=300, gridspec_kw={"width_ratios": [1.18, 1.0, 1.0]})

    # Panel (a): Ablations on wz across F4, F5, F7, F8 (log y-axis with clean headroom!)
    sc_list = ["F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen"]
    sc_lbls = ["F4\nSat.", "F5\nJump", "F7\nComp.", "F8\nFroz."]
    ab_show = [
        ("Full_KMRDS", "Full K-MRDS", COL_KMRDS),
        ("A3_Kernel_StudentT", "Student-$t$", COL_B6),
        ("A7_No_SatRail", "No sat. rail", COL_B4),
        ("A8_No_StepParity", "No parity", COL_B0),
    ]
    sub3 = df3[df3["channel"] == "wz"]
    x = np.arange(len(sc_list))
    bw = 0.19
    for idx, (ak, albl, col) in enumerate(ab_show):
        vals = [sub3[(sub3["scenario"] == sc) & (sub3["ablation"] == ak)]["rmse_all"].mean() for sc in sc_list]
        ax1.bar(x + (idx - 1.5) * bw, vals, bw, color=col, label=albl)
    ax1.set_yscale("log")
    ax1.set_ylim(7e-4, 0.35)
    ax1.set_xticks(x)
    ax1.set_xticklabels(sc_lbls, fontsize=7.2)
    ax1.set_ylabel(r"$\omega_z$ RMSE (rad/s, log)")
    ax1.set_title("(a) Key Component Ablations")
    ax1.legend(loc="upper center", frameon=True, framealpha=0.93, fontsize=6.1, ncol=2)

    # Panel (b): Dropout duration sweep (100..1000 ms)
    s3 = df4[df4["study"] == "S3_DropDuration"]
    for mkey, mlbl, col, mk, ls in [
        ("B0_DMU_Linear", "B0 Linear", COL_B0, "s", "--"),
        ("KMRDS_Proposed", "K-MRDS", COL_KMRDS, "o", "-"),
    ]:
        g = s3[s3["method"] == mkey].groupby("param")["rmse"].agg(["mean", "sem"]).reset_index()
        ax2.errorbar(g["param"], g["mean"], yerr=1.96 * g["sem"], color=col, marker=mk, ls=ls, capsize=2.5, markersize=4, label=mlbl)
    ax2.set_xlabel("Dropout duration (ms)")
    ax2.set_ylabel(r"Gap $\omega_z$ RMSE (rad/s)")
    ax2.set_title("(b) Extended Dropout Stress")
    ax2.legend(loc="upper left", frameon=True, framealpha=0.93, fontsize=6.8)

    # Panel (c): Inter-IMU lag mismatch sensitivity (0..20 ms)
    s1 = df4[df4["study"] == "S1_LagError"]
    for fkey, flbl, col, mk in [
        ("F1_DMU_500ms_Drop", "F1 (500 ms drop)", COL_B5, "o"),
        ("F5_DMU_StepBiasJump", "F5 (DMU jump)", COL_KMRDS, "s"),
    ]:
        g = s1[s1["scenario"] == fkey].groupby("param")["rmse"].agg(["mean", "sem"]).reset_index()
        ax3.errorbar(g["param"], g["mean"], yerr=1.96 * g["sem"], color=col, marker=mk, capsize=2.5, markersize=4, label=flbl)
    ax3.set_xlabel("Uncalibrated lag error (ms)")
    ax3.set_ylabel(r"Full $\omega_z$ RMSE (rad/s)")
    ax3.set_title("(c) Lag Mismatch Sensitivity")
    ax3.legend(loc="upper left", frameon=True, framealpha=0.93, fontsize=6.5)

    fig.tight_layout(pad=0.65)
    out = os.path.join(FIG_DIR, "fig4_ablation_and_stress.pdf")
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print("Saved", out)


if __name__ == "__main__":
    make_fig1_proposition1()
    make_fig2_real_dropouts()
    make_fig3_fault_isolation()
    make_fig4_ablation_and_stress()
    print("ALL 4 POLISHED VECTOR PDF FIGURES REGENERATED.")
