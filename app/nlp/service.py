"""Trusted local artifacts. No tokenizer downloads or training in request paths."""
from importlib.metadata import version
import json
import re
from threading import Lock

import joblib
import numpy as np
from pydantic import BaseModel
from typing import Literal

from app.ml.features import require
from app.nlp.text import normalize, rules
from app.nlp.training import digest, encode


class Entity(BaseModel):
    type: Literal["person", "date", "money"]
    value: str
    start: int
    end: int


class Triage(BaseModel):
    category: str
    intent: str
    priority: Literal["standard", "urgent", "critical"]
    sentiment: Literal["negative", "neutral", "positive"]
    entities: list[Entity]
    rules: list[str]
    model_version: str


def read(path):
    return json.loads(path.read_text())


def versions():
    return {name: version(name) for name in ("numpy", "scikit-learn", "joblib", "torch",
                                            "transformers", "accelerate", "tokenizers")}


def files(root, name):
    if name in ("category", "intent"):
        return [root / name / "pipeline.joblib"]
    folder = root / name / "refit"
    if name == "mlp":
        return [folder / "vectorizer.joblib", folder / "state.pt"]
    require(name in ("distilbert", "balanced"), "Unknown ticket model")
    return sorted((folder / "model").glob("*"))


def manifest(root, selected):
    models = [selected, "intent"]
    return dict(version=root.name, selected=selected, dependencies=versions(),
                labels={name: read(root / name / "result.json")["labels"]
                        for name in ("category", "intent")},
                hashes={str(path.relative_to(root)): digest(path)
                        for name in models for path in files(root, name)})


def load_predictor(root, name, labels):
    if name in ("category", "intent"):
        pipeline = joblib.load(root / name / "pipeline.joblib")
        require(pipeline.classes_.tolist() == labels, "Unexpected classes")
        return pipeline.predict

    import torch
    folder = root / name / "refit"
    if name == "mlp":
        from app.nlp.neural import TicketMLP
        tf = joblib.load(folder / "vectorizer.joblib")
        model = TicketMLP(len(tf.vocabulary_), len(labels))
        model.load_state_dict(torch.load(folder / "state.pt", map_location="cpu", weights_only=True))

        def forward(batch):
            return model(torch.tensor(tf.transform(batch).toarray(), dtype=torch.float32))
    else:
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        source = folder / "model"
        tokenizer = AutoTokenizer.from_pretrained(source, local_files_only=True)
        model = AutoModelForSequenceClassification.from_pretrained(
            source, local_files_only=True, use_safetensors=True)
        require(model.config.id2label == dict(enumerate(labels)), "Invalid category order")

        def forward(batch):
            tokens = encode(tokenizer, map(normalize, batch))
            return model(**tokenizer.pad(tokens, padding=True, return_tensors="pt")).logits

    model.eval()

    @torch.inference_mode()
    def predict(texts):
        texts = list(texts)
        ids = [i for j in range(0, len(texts), 8)
               for i in forward(texts[j:j+8]).argmax(1).tolist()]
        return np.array(labels)[ids]
    return predict


class TicketService:
    def __init__(self, directory, candidate=None):
        self.lock = Lock()
        self.ready = False
        try:
            meta = candidate or read(directory / "manifest.json")
            self.version = meta["version"]
            require(re.fullmatch(r"tickets-[0-9a-f]{12}", self.version), "Invalid version")
            root = directory / self.version
            name = meta["selected"]
            require(name in ("category", "mlp", "distilbert", "balanced"), "Unknown selection")
            require(meta == manifest(root, name), "Incompatible bundle")
            self.category = load_predictor(root, name, meta["labels"]["category"])
            self.intent = load_predictor(root, "intent", meta["labels"]["intent"])
            self.ready = True
        except Exception:
            # Keep other capabilities available. No artifact details in HTTP errors.
            return

    def predict(self, text):
        if not self.ready:
            raise RuntimeError("Ticket artifacts unavailable")
        with self.lock:
            return Triage(category=self.category([text])[0], intent=self.intent([text])[0],
                          model_version=self.version, **rules(text))
