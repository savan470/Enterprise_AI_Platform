"""Render aggregate evaluation evidence, without loading records or refitting."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
import numpy as np

COLORS = ["#1a4b75", "#008174", "#ad5116", "#8654a8"]


def panels(rows, cols, size):
    fig, axes = plt.subplots(rows, cols, figsize=size, layout="constrained", squeeze=False)
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(color="#dde7ec", linewidth=.6)
    return fig, list(axes.flat)


def save(fig, folder, filename):
    fig.savefig(folder / f"{filename}.png", dpi=115)
    plt.close(fig)


def draw(metrics, plots, folder):
    folder.mkdir(parents=True, exist_ok=True)
    churn, revenue, segment = (metrics[key] for key in ["churn", "revenue", "segment"])
    fig, (ax,) = panels(1, 1, (8, 5))
    for (name, row), color in zip(churn["results"].items(), COLORS):
        ax.plot(*plots[name + "_roc"], color=color, lw=2, label=f"{name}   {row['auc']:.3f}")
    ax.plot([0, 1], [0, 1], "--", color="gray", lw=1)
    ax.legend(loc="lower right", title="Model and ROC-AUC")
    ax.set(title="Churn discrimination on held-out customers", xlabel="False positive rate",
           ylabel="True positive rate", xlim=(0, 1), ylim=(0, 1.02))
    save(fig, folder, "roc")

    fig, axes = panels(2, 2, (8, 6))
    for ax, (name, row) in zip(axes, churn["results"].items()):
        ax.grid(False)
        ax.imshow(row["matrix"], cmap="Blues", vmin=0, vmax=churn["support"][0])
        for (i, j), count in np.ndenumerate(row["matrix"]):
            ax.text(j, i, f"{count:,}", ha="center", va="center", size=13,
                    color="white" if count > churn["support"][0]/2 else "#183144")
        ax.set_xticks([0, 1], ["Stay", "Leave"])
        ax.set_yticks([0, 1], ["Stay", "Leave"])
        ax.set(title=name, xlabel="Predicted", ylabel="Actual")
    fig.suptitle("Churn decisions at a 0.50 threshold  /  customers", weight="bold")
    save(fig, folder, "confusion")

    fig, axes = panels(2, 2, (12, 7))
    for ax, (name, weights) in zip(axes, churn["importance"].items()):
        keys = sorted(weights, key=lambda key: abs(weights[key]))[-6:]
        values = [weights[key] for key in keys]
        ax.barh([key.replace("_", " ") for key in keys], values,
                color=[COLORS[0] if v >= 0 else COLORS[2] for v in values])
        ax.set(title=name, xlabel="Signed coefficient" if name.startswith("Logistic") else
               "Normalized gain" if name == "XGBoost" else "Impurity importance")
    fig.suptitle("Six largest churn feature weights per estimator", weight="bold")
    save(fig, folder, "importance")

    fig, axes = panels(2, 2, (9, 7))
    top = max(plots["actual"].max(), *(plots[n + "_prediction"].max() for n in revenue["results"]))
    for ax, (name, row) in zip(axes, revenue["results"].items()):
        ax.scatter(plots["actual"], plots[name + "_prediction"], s=10, color=COLORS[0], alpha=.23)
        ax.plot([0, top], [0, top], color=COLORS[2], lw=1.4, label="Perfect forecast")
        ax.set(xscale="symlog", yscale="symlog", xlim=(0, top*1.2), ylim=(0, top*1.2),
               xlabel="Actual gross (GBP)", ylabel="Forecast (GBP)", title=f"{name}  /  MAE £{row['mae']:.2f}")
        ax.legend(loc="lower right", fontsize=8)
    fig.suptitle("November 2011  /  log axes above £2, including zero", weight="bold")
    save(fig, folder, "revenue")

    fig, axes = panels(1, 2, (10, 4))
    for ax, field, title in zip(axes, ["inertia", "silhouette"], ["Within-cluster inertia", "Mean silhouette"]):
        ax.plot([p["k"] for p in segment["candidates"]], [p[field] for p in segment["candidates"]],
                color=COLORS[0], marker="o")
        ax.axvline(segment["selected"], color=COLORS[2], ls="--", label="Selected k")
        ax.set(title=title, xlabel="Number of clusters", ylabel=title)
        ax.legend()
    save(fig, folder, "elbow")

    fig, (scatter, counts) = panels(1, 2, (11, 4.7))
    for row in segment["profiles"]:
        k = row["cluster"]
        group = plots["rfm"][plots["labels"] == k]
        color = COLORS[k % len(COLORS)]
        scatter.scatter(group[:, 0], group[:, 2], color=color, alpha=.42, s=10, label=f"C{k}")
        bar = counts.barh(f"C{k}", row["customers"], color=color)
        counts.bar_label(bar, padding=5)
    scatter.set(yscale="log", xlabel="Days since last invoice", ylabel="Gross (GBP, log scale)",
                title="RFM groups before 1 November 2011")
    scatter.legend(ncols=2)
    counts.set(xlabel="Customers", title="Customer distribution")
    counts.margins(x=.14)
    save(fig, folder, "segments")


def best(row):
    return ", ".join(f"{k.split('__')[-1]}={v}" for k, v in row["best"].items())


def sections(m):
    c, r, s = (m[key] for key in ("churn", "revenue", "segment"))
    churn = c["results"][c["selected"]]
    reg = r["results"][r["selected"]]
    naive = r["results"]["Previous month"]
    k = s["selected"]
    chosen = next(row for row in s["candidates"] if row["k"] == k)
    yield f"""# Customer models · {m['version']}

## Population and features

The [Phase 1 inputs](sources.json) provide {c['development']+c['holdout']:,} Telco customers and
397,880 qualifying retail lines. The frozen retail split contains 316,045 history,
64,531 November and 17,304 excluded December lines. The isolated demo account
is available for inference only. Customer IDs and invoice IDs identify rows and
groups. They are excluded from the feature matrix.

Each search fits its entire pipeline inside the fold. Numeric medians and
standardization, most-frequent categorical imputation and one-hot encoding
are learned from training rows. Unknown categories encode to zeros. The churn
pipeline adds log1p tenure and tenure times monthly charge to tenure, monthly
and total charge, contract and internet service. No churn reason or target
proxy is supplied. The [metrics file](ml_metrics.json) includes the grids,
per-fold scores, dependency versions and input fingerprints."""
    lines = [
        "## Churn",
        f"Three shuffled stratified folds on {c['development']:,} development customers selected "
        f"**{c['selected']}** by mean F1 ({churn['cv']:.4f}) at 0.50. "
        f"The untouched {c['holdout']:,} customers included {c['support'][0]:,} stay and "
        f"{c['support'][1]} leave labels. Grid times include refitting and exclude evaluation. "
        "The forest uses 100 trees and XGBoost uses 80. Logistic C was 0.1 or 1. "
        "Depth candidates were 4/8 for the tree, 6/12 for the forest and 3/5 for XGBoost.",
        "| Model | Best setting | Fold F1 | Mean F1 | Accuracy | Precision | Recall | Test F1 | AUC | TN / FP / FN / TP | Seconds |\n"
        "|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|",
    ]
    table = []
    for name, a in c["results"].items():
        folds = " / ".join(f"{v:.4f}" for v in a["folds"])
        matrix = " / ".join(str(x) for pair in a["matrix"] for x in pair)
        table.append(f"| {name} | {best(a)} | {folds} | {a['cv']:.4f} | {a['accuracy']:.4f} | "
                     f"{a['precision']:.4f} | {a['recall']:.4f} | {a['f1']:.4f} | {a['auc']:.4f} | "
                     f"{matrix} | {a['seconds']:.3f} |")
    lines[-1] += "\n" + "\n".join(table)
    runner = sorted(c["results"], key=lambda name: -c["results"][name]["cv"])[1]
    difference = churn["cv"] - c["results"][runner]["cv"]
    lines.append(f"The validation F1 lead over {runner} was {difference:.5f}. "
                 "The difference is small relative to the fold variation. "
                 "AUC measures ranking across thresholds. The selection criterion here "
                 "was F1 at the fixed operating point.")
    lines.append(f"The selected classifier missed {churn['matrix'][1][0]} churners and flagged "
                 f"{churn['matrix'][0][1]} customers who stayed. This is a historical association. "
                 "A risk flag warrants review. Feature weights use different scales and cannot "
                 "establish causal effects or the benefit of an intervention.")
    yield "\n\n".join(lines)

    lines = [
        "## Revenue",
        "A snapshot includes every customer seen strictly before its cutoff. The target is "
        "the calendar month starting at the cutoff, including zero purchases. Features use "
        "90-day gross and invoice count, days since the last prior purchase, latest prior country, "
        "calendar month, log1p spend and spend times frequency. Negative forecasts are floored "
        "at zero consistently. The baseline repeats the previous calendar month. "
        "Linear regression tried both intercept settings. Ridge and Lasso each tried "
        "alpha 0.1, 1 and 10.",
        "Snapshot sizes from May through November were " + ", ".join(
            f"{n:,}" for n in r["snapshots"].values()) + ". "
        "Validation advances from May–June → July to May–July → August and May–August → September. "
        f"Lowest mean fold MAE selected **{r['selected']}** (£{reg['cv']:.2f}). "
        f"Refit on {r['development']:,} May–October customer-months and evaluated on "
        f"{r['holdout']:,} November customers. Only this November cutoff is served.",
        "| Model | Best setting | Fold MAE (£) | Mean MAE (£) | Test MAE (£) | RMSE (£) | R² | Seconds |\n"
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for name, a in r["results"].items():
        folds = " / ".join(f"{v:.2f}" for v in a.get("folds", []))
        tuning = f"{best(a)} | {folds} | {a['cv']:.2f}" if folds else "— | — | —"
        elapsed = f"{a['seconds']:.3f}" if folds else "—"
        lines[-1] += (f"\n| {name} | {tuning} | {a['mae']:.2f} | {a['rmse']:.2f} | "
                      f"{a['r2']:.4f} | {elapsed} |")
    lines.append(f"The selected model reduced November MAE by "
                 f"{100*(1-reg['mae']/naive['mae']):.1f}% against the baseline. "
                 "Large individual misses remain. This is gross sales after cleaning, "
                 "with one holdout month and no basis for assuming performance in other seasons.")
    lowest = min(r["results"], key=lambda name: r["results"][name]["mae"])
    lines.append(f"{lowest} had the lowest November MAE. The choice of "
                 f"{r['selected']} was fixed before inspecting November outcomes.")
    yield "\n\n".join(lines)

    rows = ["## Segmentation",
            f"At 1 November, {s['customers']:,} customers had prior purchases. K-Means used log1p "
            "then standardized recency in days, distinct invoice frequency and monetary value "
            f"in GBP. Ten starts per k, seed 42, same {s['sample']:,} customers for each silhouette. "
            "Measure the vertical gap below the line between normalized inertia endpoints. "
            "Among candidates within 0.05 of the largest gap, maximize silhouette. "
            f"This chose **k = {k}** with silhouette **{chosen['silhouette']:.4f}**.",
            "| k | Inertia | Gap | Silhouette |\n|---:|---:|---:|---:|"]
    for a in s["candidates"]:
        rows[-1] += f"\n| {a['k']} | {a['inertia']:.2f} | {a['elbow_gap']:.4f} | {a['silhouette']:.4f} |"
    peak = max(s["candidates"], key=lambda a: a["silhouette"])
    rows.append(f"Silhouette alone peaks at k = {peak['k']} ({peak['silhouette']:.4f}). "
                "The elbow rule favors finer separation where further clusters begin to "
                "yield smaller reductions in within-group dispersion. The scatter plot "
                "omits frequency, so some overlap is expected.")
    rows.append("Inverse-transformed centroids reflect log-space centers. Arithmetic means are "
                "reported separately in the metrics file. Cluster IDs apply only to this version.")
    rows.append("| Cluster | Customers | Days | Invoices | GBP | Profile |\n|---:|---:|---:|---:|---:|---|")
    for a in s["profiles"]:
        rows[-1] += (f"\n| {a['cluster']} | {a['customers']} | {a['recency']:.1f} | "
                     f"{a['frequency']:.2f} | {a['monetary']:.2f} | {a['description']} |")
    rows.append("Frequent high spenders are candidates for service reviews. For dormant buyers, "
                "check whether occasional purchasing is normal before considering outreach. "
                "These are descriptive groups. No response or retention impact has been tested.")
    yield "\n\n".join(rows)


FIGURES = [[], ["roc", "confusion", "importance"], ["revenue"], ["elbow", "segments"]]


def markdown(metrics):
    blocks = []
    for text, names in zip(sections(metrics), FIGURES):
        blocks.append(text)
        blocks.extend(f"![{name}](ml_charts/{name}.png)" for name in names)
    return "\n\n".join(blocks) + "\n"
