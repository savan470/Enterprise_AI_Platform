import numpy as np
import pandas as pd
import pytest
import torch
from transformers import (DataCollatorWithPadding, DistilBertConfig,
                          DistilBertForSequenceClassification, DistilBertTokenizerFast)

from app.nlp.data import assign, components, group
from app.nlp.embeddings import pilot
from app.nlp.evaluate import checked_predictor, measure
from app.nlp.neural import TicketMLP, train
from app.nlp.service import load_predictor, read
from app.nlp.training import encode, vectorizer


def fixture():
    return pd.DataFrame([dict(id=f"{w}{i}", text=f"{w} request case {i}",
                              body_redacted=f"{w} request case {i}", group=j*30+i,
                              category=w, intent=w, fold=i % 3)
                         for j, w in enumerate(["order", "payment"]) for i in range(30)])


def test_templates_and_conflicts():
    text = ["please give me back my refund today", "please give me back my refund",
            "please give me back a refund", "print the invoice"]
    ids = components(text)
    assert len(set(ids[:3])) == 1 and ids[0] != ids[3]
    rows = pd.DataFrame(dict(id=list("abcd"), body_redacted=[
        "Order {{Item}}", "order #123", "cancel #21", "cancel #43"],
        category=["ORDER", "ORDER", "CANCEL", "CANCEL"],
        intent=["track", "get", "cancel", "cancel"]))
    reps, stats = group(rows)
    assert stats["conflicting_rows"] == 2 and reps.id.tolist() == ["c"]


def test_group_partitions_and_vocabulary():
    df = fixture()
    frozen = assign(df, 50)
    assert set(frozen.fold) == {-1, 0, 1, 2}
    assert frozen.equals(assign(df, 50))
    assert frozen.groupby("group").fold.nunique().max() == 1
    for k in range(3):
        train_rows = frozen[(frozen.fold >= 0) & (frozen.fold != k)]
        assert not set(train_rows.id) & set(frozen[frozen.fold.isin([k, -1])].id)
    tf = vectorizer().fit(["request payment now"])
    assert "request payment" in tf.vocabulary_
    assert tf.transform(["unseen"]).nnz == 0


def test_frozen_roster_rejects_changes(tmp_path, monkeypatch):
    from hashlib import sha256
    from app.nlp import data
    from app.nlp.training import save

    rows = fixture()[["id", "body_redacted", "category", "intent"]]
    rows["body_redacted"] = [f"{task} case {chr(97+i//26)}{chr(97+i%26)}"
                              for i, task in enumerate(rows.category)]
    tickets = tmp_path / "tickets.csv"
    rows.to_csv(tickets, index=False)
    monkeypatch.setattr(data, "FINGERPRINT", sha256(tickets.read_bytes()).hexdigest())
    save(tmp_path / "manifest.json", dict(demo=False, seed=42, sources={
        "bitext.csv": {"sha256": data.HASHES["bitext.csv"]}}))
    ids = tmp_path / "bitext_ids.csv"
    rows[["id"]].assign(split="candidate").to_csv(ids, index=False)
    original = data.load
    monkeypatch.setattr(data, "load", lambda: original(tmp_path))
    df, stats = data.freeze(tmp_path)
    assert len(df) == stats["eligible"] == 60
    assert data.freeze(tmp_path)[1] == stats
    (tmp_path / "folds.csv").write_text("tampered")
    with pytest.raises(ValueError, match="assignments changed"):
        data.freeze(tmp_path)
    rows.iloc[:-1][["id"]].assign(split="candidate").to_csv(ids, index=False)
    with pytest.raises(ValueError, match="Split IDs"):
        data.load()


def test_custom_network_and_reload(tmp_path):
    df = fixture()
    labels = ["order", "payment"]
    assert TicketMLP(4, 2)(torch.ones(8, 4)).shape == (8, 2)
    folder = tmp_path / "mlp" / "refit"
    folder.mkdir(parents=True)
    train(df[:40], df[40:], folder, labels)
    rows = read(folder / "result.json")["history"]
    assert len(rows) == 3 and all(row["validation"]["loss"] >= 0 for row in rows)
    predict = checked_predictor(tmp_path, "mlp", df[:40])
    assert predict(["payment"]).item() in labels


def test_transformer_padding_inference_and_checkpoint(tmp_path):
    path = tmp_path / "distilbert" / "refit" / "model"
    path.mkdir(parents=True)
    vocab = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "order", "help", "payment"]
    (path / "vocab.txt").write_text("\n".join(vocab))
    tokenizer = DistilBertTokenizerFast(vocab_file=str(path / "vocab.txt"))
    tokenizer.save_pretrained(path)
    inputs = ["order", "payment help", "order " * 120]
    tokens = encode(tokenizer, inputs)
    assert [len(x) for x in tokens.input_ids] == [3, 4, 96]
    batch = DataCollatorWithPadding(tokenizer)([dict(input_ids=x) for x in tokens.input_ids])
    assert batch.attention_mask.sum(1).tolist() == [3, 4, 96]
    labels = ["order", "payment"]
    cfg = DistilBertConfig(vocab_size=len(vocab), dim=16, hidden_dim=32, n_layers=1,
                           n_heads=2, id2label=dict(enumerate(labels)))
    model = DistilBertForSequenceClassification(cfg).eval()
    model.save_pretrained(path)
    predict = load_predictor(tmp_path, "distilbert", labels)
    with torch.no_grad():
        expected = model(**batch).logits.argmax(1).tolist()
    assert predict(inputs).tolist() == [labels[i] for i in expected]


def test_pilot_and_metrics():
    df = fixture()
    df.loc[df.fold == 0, "text"] += " unseen"
    result = pilot(df, 1)
    assert result["oov"] >= 20 and result["vocabulary"] > 0
    assert all(0 <= result[key]["f1"] <= 1 for key in ("glove", "word2vec"))
    scores = measure(["a", "b"], ["a", "a"], ["a", "b"])
    assert scores["matrix"] == [[1, 0], [1, 0]] and np.isclose(scores["macro_f1"], 1/3)


def test_miniature_comparison_and_report(tmp_path, monkeypatch):
    """Exercise the real Trainer and scoring code with a tiny offline encoder."""
    from types import SimpleNamespace
    from app.nlp import evaluate, training
    from app.nlp.report import charts, report
    from app.nlp.service import TicketService

    source = tmp_path / "base"
    source.mkdir()
    vocab = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "order", "payment", "case"]
    (source / "vocab.txt").write_text("\n".join(vocab))
    DistilBertTokenizerFast(vocab_file=str(source / "vocab.txt")).save_pretrained(source)
    labels = ["order", "payment"]
    config = DistilBertConfig(vocab_size=len(vocab), dim=8, hidden_dim=16, n_layers=1,
                              n_heads=2, id2label=dict(enumerate(labels)))
    DistilBertForSequenceClassification(config).save_pretrained(source)
    monkeypatch.setattr(training, "SNAPSHOT", source)
    df = fixture()
    df.loc[df.index % 5 == 0, "fold"] = -1
    dev = df[df.fold >= 0]
    root = tmp_path / "tickets-000000000123"
    df[["id", "fold"]].to_csv(tmp_path / "folds.csv", index=False)
    stats = dict(split_sha256=training.digest(tmp_path / "folds.csv"),
                 total=len(df), normalized=len(df), components=len(df), conflicting_rows=0,
                 eligible=len(df), counts={k: {w: [30, 24, 6] for w in labels}
                                           for k in ("category", "intent")})
    for task in ("category", "intent"):
        folder = root / task
        folder.mkdir(parents=True)
        training.baseline(dev, task, folder)
    for name in ("mlp", "distilbert", "balanced"):
        for k in range(4):
            folder = root / name / (f"fold{k}" if k < 3 else "refit")
            folder.mkdir(parents=True)
            args = (dev[dev.fold != k], dev[dev.fold == k] if k < 3 else None, folder, labels)
            if name == "mlp":
                train(*args)
            else:
                training.distil(*args, balanced=name == "balanced")

    def verify_local(command, check):
        assert check and command[-1] == "--verify"
        evaluate.verify(root, df)

    monkeypatch.setattr(evaluate, "subprocess", SimpleNamespace(run=verify_local))
    evaluate.evaluate(root, df, stats)
    result = read(root / "metrics.json")
    assert result["selection"] == read(root / "selection.json")
    assert "DistilBERT" in report(result)
    charts(result, tmp_path / "charts")
    assert len(list((tmp_path / "charts").glob("*.png"))) == 7
    assert TicketService(tmp_path).ready
