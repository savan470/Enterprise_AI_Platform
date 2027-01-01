"""Refresh reports from saved evaluation outputs. Never refit."""
import json
from pathlib import Path

import numpy as np

from app.ml.registry import ROOT, digest
from app.ml.report import draw, markdown


def main():
    manifest = json.loads((ROOT / "manifest.json").read_text())
    folder = ROOT / manifest["version"]
    for name in ["metrics.json", "diagnostics.npz"]:
        if digest(folder / name) != manifest["files"][name]:
            raise ValueError("Evaluation output does not match the active version")
    metrics = json.loads((folder / "metrics.json").read_text())
    metrics["manifest"] = manifest
    reports = Path("reports")
    with np.load(folder / "diagnostics.npz") as plots:
        draw(metrics, plots, reports / "ml_charts")
    (reports / "ml_metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    (reports / "ml.md").write_text(markdown(metrics), encoding="utf-8")


if __name__ == "__main__":
    main()
