"""Render aggregate ticket evidence from the active run without training."""
from pathlib import Path

from app.nlp.data import ROOT
from app.nlp.report import charts, report
from app.nlp.service import read
from app.nlp.training import save


def main():
    meta = read(ROOT / "manifest.json")
    folder = ROOT / meta["version"]
    data = read(folder / "metrics.json")
    if meta != read(folder / "manifest.json") or meta["selected"] != data["selection"]["selected"]:
        raise ValueError("Active ticket selection changed")
    out = Path("reports")
    save(out / "ticket_metrics.json", data)
    charts(data, out / "ticket_charts")
    (out / "tickets.md").write_text(report(data), encoding="utf-8")


if __name__ == "__main__":
    main()
