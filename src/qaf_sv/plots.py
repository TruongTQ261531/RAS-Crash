"""Summarize per-seed metrics from eval.metrics."""
from pathlib import Path


def export(results, directory="reports/qaf_sv_lite"):
    import matplotlib.pyplot as plt

    out = Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    results.to_csv(out / "metrics.csv", index=False)
    for metric in ("AP", "ROC", "Recall@2%", "FPR@2%"):
        table = results.pivot_table(index="scenario", columns="model", values=metric)
        ax = table.plot.bar(figsize=(10, 5), ylabel=metric, rot=20)
        ax.figure.tight_layout()
        ax.figure.savefig(out / f"{metric}.png", dpi=300)
        plt.close(ax.figure)
