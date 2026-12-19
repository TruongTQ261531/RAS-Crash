"""Plot seed means, with absolute values for close differences."""
from pathlib import Path

from .eval import SCENARIOS


def export(results, directory="reports/qaf_sv_lite"):
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    out = Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    results.to_csv(out / "metrics.csv", index=False)
    labels = ("Clean", "Dark", "Occlusion", "Blur", "Camera dropout", "Degraded IMU")
    specs = [
        ("AP", "Average precision", "AP"),
        ("ROC", "Area under the ROC curve", "ROC"),
        ("Recall@2%", "Crash recall at the calibrated threshold", "recall_2pct"),
        ("FPR@2%", "Observed false positive rate", "fpr_2pct"),
    ]
    for metric, title, filename in specs:
        table = results.pivot_table(index="scenario", columns="model", values=metric).loc[list(SCENARIOS)]
        rate = metric == "FPR@2%"
        palette = ["#fff5e9", "#a73920"] if rate else ["#f1f7f5", "#005350"]
        cmap = LinearSegmentedColormap.from_list("scores", palette)
        fig, ax = plt.subplots(figsize=(9, 5))
        fig.subplots_adjust(left=.21, right=.98, bottom=.12, top=.73)
        fig.text(.04, .91, title, fontsize=17, weight="bold", color="#182e3c")
        subtitle = "SynSHRP2 v3   /   Mean of three splits   /   "
        subtitle += "Clean calibration target 2% FPR" if "@" in metric else "Higher is better"
        fig.text(.04, .84, subtitle, fontsize=11, color="#42596b")
        im = ax.imshow(table.values, cmap=cmap, aspect="auto", vmin=0,
                       vmax=table.values.max() if rate else 1)
        ax.set_xticks(range(len(table.columns)), table.columns)
        ax.set_yticks(range(len(labels)), labels)
        ax.xaxis.tick_top()
        ax.tick_params(length=0, pad=8)
        ax.spines[:].set_visible(False)
        for i, row in enumerate(table.values):
            for j, val in enumerate(row):
                text = f"{val:.2%}" if "@" in metric else f"{val:.4f}"
                ax.text(j, i, text, ha="center", va="center", fontsize=11,
                        color="white" if im.norm(val) > .59 else "#182e3c")
        fig.text(.04, .04, "Darker cells indicate higher values. " +
                 ("Lower is better." if rate else "Each test split contains 980 events."),
                 color="#42596b")
        fig.savefig(out / f"{filename}.png", dpi=300)
        plt.close(fig)
