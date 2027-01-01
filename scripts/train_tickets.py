"""Run the approved grouped comparison, automatically resuming completed work."""
import argparse
import gc
import json
import os

from app.nlp.data import ROOT, SEED, freeze
from app.nlp.training import SNAPSHOT, WEIGHT_HASH, baseline, digest, distil, save


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, choices=[SEED], default=SEED)
    parser.add_argument("--folds", type=int, choices=[3], default=3)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    print("PID", os.getpid(), flush=True)
    df, stats = freeze()
    dev = df[df.fold >= 0].reset_index(drop=True)
    version = "tickets-" + stats["split_sha256"][:12]
    root = ROOT / version
    root.mkdir(exist_ok=True)
    if args.verify:
        from app.nlp.evaluate import verify
        verify(root, df)
        return
    save(root / "data.json", stats)

    def job(name, fn, *inputs):
        folder = root / name
        folder.mkdir(parents=True, exist_ok=True)
        receipt = folder / "result.json"
        if not receipt.exists():
            print("Starting", name, flush=True)
            fn(*inputs, folder=folder)
            gc.collect()
        result = json.loads(receipt.read_text())
        print("Complete", name, round(result["seconds"], 2), "seconds",
              result.get("folds", result.get("f1")), flush=True)

    for task in ("category", "intent"):
        job(task, baseline, dev, task)
    if not (ROOT / "manifest.json").exists():
        from app.nlp.service import TicketService, manifest
        candidate = manifest(root, "category")
        if not TicketService(ROOT, candidate).ready:
            raise RuntimeError("Baseline failed to load")
        save(ROOT / "manifest.json", candidate)
    if digest(SNAPSHOT / "model.safetensors") != WEIGHT_HASH:
        raise ValueError("Unexpected DistilBERT snapshot")
    labels = sorted(dev.category.unique())

    def train_all(name, function):
        for k in range(3):
            job(f"{name}/fold{k}", function, dev[dev.fold != k], dev[dev.fold == k])
        job(f"{name}/refit", function, dev, None)

    train_all("distilbert", lambda *a, **kw: distil(*a, labels=labels, **kw))
    from app.nlp.neural import train
    train_all("mlp", lambda *a, **kw: train(*a, labels=labels, **kw))
    from app.nlp.evaluate import evaluate
    evaluate(root, df, stats)


if __name__ == "__main__":
    run()
