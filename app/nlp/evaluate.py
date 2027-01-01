"""Select on development folds, then evaluate all models on the same sealed split."""
import gc
from statistics import mean, pstdev
import subprocess
import sys
from time import perf_counter

from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_recall_fscore_support)

from app.ml.features import require
from app.nlp.data import SEED
from app.nlp.service import TicketService, files, load_predictor, manifest, read, versions
from app.nlp.training import REVISION, WEIGHT_HASH, digest, save


def receipt(root, name):
    folder = root / name
    if name not in ("category", "intent"):
        folder = folder / "refit"
    return read(folder / "result.json")


def summary(root, name):
    if name in ("category", "intent"):
        result = receipt(root, name)
        result.pop("parity")
    else:
        jobs = [read(root / name / f"fold{i}" / "result.json") for i in range(3)]
        final = root / name / "refit" / "result.json"
        refit = read(final) if final.exists() else {}
        result = dict(folds=[job["f1"] for job in jobs],
                      history=[job["history"] for job in jobs],
                      fold_seconds=[job["seconds"] for job in jobs],
                      refit_seconds=refit.get("seconds", 0),
                      seconds=sum(job["seconds"] for job in jobs) + refit.get("seconds", 0))
        if "config" in refit:
            result["config"] = refit["config"]
    result["cv_mean"] = mean(result["folds"])
    result["cv_sd"] = pstdev(result["folds"])
    return result


def measure(truth, pred, labels):
    p, r, f, _ = precision_recall_fscore_support(truth, pred, labels=labels,
                                                average="macro", zero_division=0)
    return dict(accuracy=float(accuracy_score(truth, pred)), precision=float(p), recall=float(r),
                macro_f1=float(f), weighted_f1=float(f1_score(truth, pred, average="weighted")),
                matrix=confusion_matrix(truth, pred, labels=labels).tolist(), labels=labels)


def checked_predictor(root, name, dev):
    meta = receipt(root, name)
    labels = meta["labels"]
    predict = load_predictor(root, name, labels)
    expected = meta["parity"]
    if name not in ("category", "intent"):
        expected = [labels[i] for i in expected]
    require(predict(dev.body_redacted.iloc[:len(expected)]).tolist() == expected,
            "Reload parity failed")
    return predict


def verify(root, df):
    report = read(root / "metrics.json")
    require(digest(root.parent / "folds.csv") == report["data"]["split_sha256"], "Split changed")
    require(versions() == report["versions"], "Environment changed")
    dev = df[df.fold >= 0]
    for name in report["models"]:
        for path in files(root, name):
            require(digest(path) == report["files"][str(path.relative_to(root))], "Model changed")
        checked_predictor(root, name, dev)
        print(name, "reload parity passed", flush=True)
        gc.collect()
    service = TicketService(root.parent, read(root / "manifest.json"))
    require(service.ready and service.version == root.name, "Serving check failed")
    for text, expected in report["examples"].items():
        require(service.predict(text).model_dump() == expected, "Example changed")


def benchmark(root, name, dev, test, result):
    predict = checked_predictor(root, name, dev)
    labels = receipt(root, name)["labels"]
    target = "intent" if name == "intent" else "category"
    inputs = test.body_redacted.tolist()
    scores = measure(test[target], predict(inputs), labels)
    # Standalone local calls, same fixed order and warm-up, excluding HTTP.
    predict(inputs[:1])
    start = perf_counter()
    for text in inputs[:50]:
        predict([text])
    ms = (perf_counter() - start) * 1000 / 50
    return {**result, **scores, "latency_ms": ms,
            "bytes": sum(p.stat().st_size for p in files(root, name))}


def evaluate(root, df, stats):
    if not (root / "metrics.json").exists():
        if not (root / "balanced" / "fold2" / "result.json").exists():
            subprocess.run([sys.executable, "-u", "-m", "scripts.tune_tickets"], check=True)
        results = {name: summary(root, name) for name in
                   ("category", "intent", "mlp", "distilbert", "balanced")}
        bert = max(("distilbert", "balanced"), key=lambda n: results[n]["cv_mean"])
        if not (root / bert / "refit" / "result.json").exists():
            subprocess.run([sys.executable, "-u", "-m", "scripts.tune_tickets"], check=True)
            results[bert] = summary(root, bert)
        chosen = max(("category", "mlp", bert), key=lambda n: results[n]["cv_mean"])
        selection = dict(selected=chosen, transformer=bert,
                         scores={key: row["cv_mean"] for key, row in results.items()})
        path = root / "selection.json"
        if path.exists():
            require(read(path) == selection, "Selection changed after freeze")
        else:
            save(path, selection)
        print("Frozen development selection", selection, flush=True)
        dev, test = df[df.fold >= 0], df[df.fold < 0]
        from app.nlp.embeddings import pilot
        if not (root / "pilot.json").exists():
            save(root / "pilot.json", pilot(dev, results["category"]["C"]))
        models = {}
        for name in ("category", "intent", "mlp", bert):
            scores = root / name / "holdout.json"
            if not scores.exists():
                save(scores, benchmark(root, name, dev, test, results[name]))
            models[name] = read(scores)
            gc.collect()
        candidate = manifest(root, chosen)
        service = TicketService(root.parent, candidate)
        examples = {text: service.predict(text).model_dump() for text in (
            "Please help me get a refund for my order.", "Where is my invoice?",
            "I am not happy. There is a service outage.")}
        save(root / "manifest.json", candidate)
        hashes = {str(path.relative_to(root)): digest(path) for name in models
                  for path in files(root, name)}
        delta = models[bert]["macro_f1"] - models["category"]["macro_f1"]
        save(root / "metrics.json", dict(version=root.name, data=stats, seed=SEED,
             versions=versions(), revision=REVISION, snapshot_sha256=WEIGHT_HASH,
             transformer_config=dict(batch_size=8, max_length=96, lr=2e-5, epochs=1,
                                     optimizer="AdamW", padding="dynamic"),
             selection=selection, models=models, delta=delta, examples=examples, files=hashes,
             pilot=read(root / "pilot.json"), alternative=results[
                 "balanced" if bert == "distilbert" else "distilbert"]))
    subprocess.run([sys.executable, "-m", "scripts.train_tickets", "--verify"], check=True)
    save(root.parent / "manifest.json", read(root / "manifest.json"))
    print("Promoted", root.name, flush=True)
