"""Second development-only DistilBERT configuration in an isolated Trainer process."""
from os import getpid
from statistics import mean

from app.nlp.data import ROOT, freeze
from app.nlp.service import read
from app.nlp.training import distil


def main():
    print("Tuning PID", getpid(), flush=True)
    df, stats = freeze()
    dev = df[df.fold >= 0].reset_index(drop=True)
    root = ROOT / ("tickets-" + stats["split_sha256"][:12])
    labels = sorted(dev.category.unique())
    base = [read(root / "distilbert" / f"fold{i}" / "result.json")["f1"] for i in range(3)]
    alternative = []
    for k in range(4):
        if k == 3 and mean(alternative) <= mean(base):
            break
        name = f"fold{k}" if k < 3 else "refit"
        folder = root / "balanced" / name
        folder.mkdir(exist_ok=True, parents=True)
        receipt = folder / "result.json"
        if not receipt.exists():
            print("Starting balanced", name, flush=True)
            distil(dev[dev.fold != k], dev[dev.fold == k] if k < 3 else None,
                   folder, labels, balanced=True)
        if k < 3:
            alternative.append(read(receipt)["f1"])
            print("Balanced", name, alternative[-1], flush=True)


if __name__ == "__main__":
    main()
