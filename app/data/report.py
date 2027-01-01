"""Aggregate-only outputs shared by the CLI and the notebook."""
from hashlib import sha256
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
import pandas as pd

TEAL = "#087e83"
BLUE = "#244c82"


def load_eda(folder=Path("data/processed")):
    customers = pd.read_csv(folder / "customers.csv")
    split = pd.read_csv(folder / "telco_ids.csv")
    development = split.loc[split.split == "development", "id"]
    telco = customers[customers.id.isin(development)].copy()
    sales = pd.read_csv(folder / "sales.csv", usecols=["sold_at", "quantity", "gross_pence"],
                        parse_dates=["sold_at"])
    categories = pd.read_csv(folder / "tickets.csv", usecols=["category"]).category.dropna()
    return telco, sales, categories


class ReportWriter:
    def __init__(self, data=Path("data/processed"), reports=Path("reports")):
        self.data, self.reports = data, reports
        self.charts = reports / "charts"
        self.charts.mkdir(parents=True, exist_ok=True)
        self.manifest = json.loads((data / "manifest.json").read_text())

    def plot(self, name, title, xlabel, ylabel, draw, horizontal=False):
        fig, ax = plt.subplots(figsize=(9, 5.5), layout="constrained")
        ax.set_axisbelow(True)
        ax.grid(axis="x" if horizontal else "y", color="#e2e9ee")
        ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
        ax.tick_params(length=0, pad=7)
        ax.set_title(title, loc="left", color="#153354", weight="bold", fontsize=15, pad=16)
        ax.set_xlabel(xlabel, labelpad=10)
        ax.set_ylabel(ylabel, labelpad=10)
        draw(ax)
        fig.savefig(self.charts / f"{name}.png", dpi=120)
        plt.close(fig)

    def render(self, telco, sales, categories):
        history = sales[sales.sold_at < "2011-11-01"]
        monthly = history.groupby(history.sold_at.dt.to_period("M")).gross_pence.sum() / 100
        churn = telco.groupby("contract").churn.mean() * 100
        volumes = categories.value_counts().sort_values()

        def trend(ax):
            ax.plot(monthly.index.astype(str), monthly, marker="o", color=TEAL, linewidth=2.5)
            ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
            ax.tick_params(axis="x", rotation=35)
            ax.set_ylim(bottom=0)

        def rates(ax):
            bars = ax.bar(churn.index, churn, color=BLUE, width=.6)
            ax.bar_label(bars, fmt="%.1f%%", padding=5)
            ax.margins(y=.18)

        self.plot("monthly", "Online Retail  /  monthly gross before November 2011",
                  "Local invoice month", "Gross sales (GBP)", trend)
        self.plot("contract", "Telco  /  observed churn by contract",
                  "Contract type", "Churn rate (%)", rates)
        self.plot("tenure", "Telco  /  customer tenure",
                  "Tenure (months)", "Development customers",
                  lambda ax: ax.hist(telco.tenure.dropna(), bins=18, color=TEAL, edgecolor="white"))
        self.plot("charges", "Telco  /  monthly charge by tenure",
                  "Tenure (months)", "Monthly charge (source currency)",
                  lambda ax: ax.scatter(telco.tenure, telco.monthly, s=9, alpha=.23, color=BLUE))
        self.plot("categories", "Bitext  /  support requests by category",
                  "Unique retained requests", "Category",
                  lambda ax: ax.barh(volumes.index, volumes, color=TEAL), horizontal=True)
        m = self.manifest
        counts, joins = m["counts"], m["joins"]
        total = joins["gross_pence"] / 100
        mode = "Demo fixtures" if m["demo"] else "Public snapshots"
        lines = [
            f"# Exploratory analysis · {mode}", "",
            f"Seed {m['seed']}. Counts exclude the isolated demo customer and ticket. "
            "The source populations are independent. See [snapshot metadata](sources.json).", "",
            "| Source | Input rows | Retained | Use |", "|---|---:|---:|---|",
        ]
        for name, key, description in [
            ("telco.csv", "telco", "Historical customers"),
            ("retail.xlsx", "sales", "Positive identified gross invoice lines"),
            ("hr.csv", "employees", "Synthetic staffing sample"),
            ("bitext.csv", "tickets", "Synthetic support requests"),
        ]:
            lines.append(f"| {name} | {m['sources'][name]['rows']:,} | {counts[key]:,} | {description} |")
        lines.extend([
            "", "## Reconciliation", "",
            f"Inner join retained {joins['inner_lines']:,} of {joins['input_lines']:,} lines. "
            f"Gross sales before and after were GBP {total:,.2f} and GBP {joins['inner_pence']/100:,.2f}. "
            f"The left join retained {joins['left_customers']:,} retail customers, "
            f"including {joins['zero_customers']:,} with zero qualifying activity. "
            f"Their totals sum to GBP {joins['left_pence']/100:,.2f}.",
            "", f"Outer join of the demo assignment with HR found {joins['outer']['both']} matched, "
            f"{joins['outer']['left_only']} orphan tickets and {joins['outer']['right_only']:,} unassigned staff. "
            f"Mock task status was {m['task']['status']}. It has no analytical use.",
            "", "## Cleaning", "",
            "Rule counts overlap. Quarantine uses source ordinals. Repeated invoice lines are flagged and "
            "retained. Cancelled, incomplete and nonpositive lines are excluded from gross. "
            "Invoice dates stay local. Prices use the database penny scale. Missing Telco predictors "
            "remain missing for fold-local processing.", "", "| Rule | Rows |", "|---|---:|",
        ])
        lines.extend(f"| {rule} | {count:,} |" for rule, count in m["cleaning"].items())
        lines.extend(["", "## Distributions", "",
                      f"Telco summaries use {len(telco):,} development customers. "
                      "The stratified holdout is excluded. Retail trend and distribution statistics "
                      "stop before November 2011. Reconciliation uses the entire import.",
                      "", "| Variable | Sum | Median | Missing |", "|---|---:|---:|---:|"])
        for label, series in [("Tenure (months)", telco.tenure), ("Monthly charge", telco.monthly),
                              ("Total charge", telco.total), ("Units", history.quantity),
                              ("Line gross (GBP)", history.gross_pence / 100)]:
            lines.append(f"| {label} | {series.sum():,.2f} | {series.median():,.2f} | "
                         f"{series.isna().mean():.2%} |")
        for label, series in [("Contract", telco.contract), ("Internet", telco.internet)]:
            lines.append(f"| {label} | — | — | {series.isna().mean():.2%} |")
        lines.extend([
            "", f"The highest observed development churn rate was {churn.max():.1f}% "
            f"for {churn.idxmax()} contracts. This association cannot establish future risk or causation. "
            f"The largest support category was {volumes.idxmax()} ({volumes.max():,} requests). "
            "Synthetic requests and staffing counts do not measure live workload. "
            "Gross excludes returns and cannot be interpreted as net revenue.", "",
        ])
        hashes = {}
        for chart in ("monthly", "contract", "tenure", "charges", "categories"):
            lines.extend([f"![{chart}](charts/{chart}.png)", ""])
            hashes[chart] = sha256((self.charts / f"{chart}.png").read_bytes()).hexdigest()
        (self.reports / "eda.md").write_text("\n".join(lines), encoding="utf-8")
        (self.reports / "sources.json").write_text(json.dumps(m["sources"], indent=2) + "\n")
        summary = dict(counts=counts, gross_gbp=total, hashes=hashes)
        temp = self.data / "analytics.tmp"
        temp.write_text(json.dumps(summary))
        temp.replace(self.data / "analytics.json")
