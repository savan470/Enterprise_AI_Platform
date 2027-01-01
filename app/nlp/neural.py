"""Capped TF-IDF stays sparse until a minibatch is requested."""
from time import perf_counter

import joblib
import torch
from sklearn.metrics import f1_score
from torch import nn
from torch.utils.data import DataLoader, Dataset

from app.nlp.data import SEED
from app.nlp.training import save, vectorizer


class Tickets(Dataset):
    def __init__(self, features, targets):
        self.features = features
        self.targets = torch.tensor(targets, dtype=torch.long)

    def __len__(self):
        return len(self.targets)

    def __getitem__(self, index):
        x = torch.from_numpy(self.features[index].toarray()[0]).float()
        return x, self.targets[index]


class TicketMLP(nn.Module):
    def __init__(self, width, classes):
        super().__init__()
        self.layers = nn.Sequential(nn.Linear(width, 128), nn.ReLU(), nn.Dropout(0.2),
                                    nn.Linear(128, classes))

    def forward(self, x):
        return self.layers(x)


def epoch(model, batches, optimizer=None):
    model.train(optimizer is not None)
    loss_sum, truth, predictions = 0., [], []
    criterion = nn.CrossEntropyLoss()
    with torch.set_grad_enabled(optimizer is not None):
        for features, targets in batches:
            scores = model(features)
            loss = criterion(scores, targets)
            if optimizer is not None:
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
            loss_sum += loss.item() * len(targets)
            truth.extend(targets.tolist())
            predictions.extend(scores.argmax(1).tolist())
    return dict(loss=loss_sum / len(truth), f1=float(f1_score(truth, predictions, average="macro")))


def train(train, val, folder, labels):
    torch.manual_seed(SEED)
    start = perf_counter()
    tf = vectorizer(max_features=5000).fit(train.body_redacted)

    def batches(rows, shuffle=False):
        dataset = Tickets(tf.transform(rows.body_redacted), [labels.index(y) for y in rows.category])
        return DataLoader(dataset, batch_size=16, shuffle=shuffle)

    fit = batches(train, True)
    check = batches(val) if val is not None else None
    model = TicketMLP(len(tf.vocabulary_), len(labels))
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
    history = []
    for step in range(3):
        row = {"epoch": step + 1, "train": epoch(model, fit, optimizer)}
        if check is not None:
            row["validation"] = epoch(model, check)
        history.append(row)
        torch.save(model.state_dict(), folder / "state.pt")
    elapsed = perf_counter() - start
    joblib.dump(tf, folder / "vectorizer.joblib", compress=3)
    model.eval()
    with torch.no_grad():
        parity = model(torch.tensor(tf.transform(train.body_redacted[:32]).toarray(),
                                    dtype=torch.float32)).argmax(1).tolist()
    save(folder / "result.json", dict(labels=labels, history=history, seconds=elapsed,
         f1=history[-1]["validation"]["f1"] if check is not None else None,
         parity=parity, config=dict(width=128, dropout=0.2, batch=16, lr=0.001,
                                   optimizer="Adam", epochs=3, max_features=5000)))
