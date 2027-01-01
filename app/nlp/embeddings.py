"""Small, local Word2Vec skip-gram and GloVe experiments on development fold zero."""
from collections import Counter
from time import perf_counter

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.preprocessing import StandardScaler
import torch
from torch import nn
from torch.nn import functional as F

from app.nlp.data import SEED
from app.nlp.training import vectorizer


def pilot(dev, c):
    train, val = dev[dev.fold != 0], dev[dev.fold == 0]
    counts = Counter(w for text in train.text for w in text.split())
    vocab = {word: i for i, word in enumerate(sorted(counts))}

    def ids(text):
        return [vocab[w] for w in text.split() if w in vocab]

    pairs = [(word, context, abs(i-j)) for words in map(ids, train.text)
             for i, word in enumerate(words) for j, context in enumerate(words)
             if 0 < abs(i-j) <= 2]
    total = sum(len(text.split()) for text in val.text)
    unknown = total - sum(len(ids(text)) for text in val.text)
    report = dict(oov=unknown, tokens=total, vocabulary=len(vocab), pairs=len(pairs))
    noise = torch.tensor([counts[w] for w in vocab], dtype=torch.float32).pow(0.75)

    def score(features, validation):
        clf = LogisticRegression(C=c, max_iter=500).fit(features, train.category)
        return float(f1_score(val.category, clf.predict(validation), average="macro"))

    tf = vectorizer()
    report["tfidf"] = score(tf.fit_transform(train.body_redacted), tf.transform(val.body_redacted))
    cooccurrence = Counter()
    for word, context, distance in pairs:
        cooccurrence[word, context] += 1 / distance
    for method in ("word2vec", "glove"):
        torch.manual_seed(SEED)
        start = perf_counter()
        local = method == "word2vec"
        rows = pairs if local else [(a, b, n) for (a, b), n in cooccurrence.items()]
        examples = torch.tensor(rows)
        word = nn.Embedding(len(vocab), 32)
        ctx = nn.Embedding(len(vocab), 32)
        biases = nn.Embedding(len(vocab), 2)
        nn.init.zeros_(biases.weight)
        for table in (word, ctx):
            nn.init.normal_(table.weight, std=0.1)
        opt = torch.optim.Adam([word.weight, ctx.weight, biases.weight], lr=0.025)
        for _ in range(10):
            for idx in torch.randperm(len(rows)).split(512):
                a, b, n = examples[idx].T
                a, b = a.long(), b.long()
                dots = (word(a) * ctx(b)).sum(1)
                if local:
                    negatives = torch.multinomial(noise, len(idx)*5, replacement=True).view(-1, 5)
                    negative = (word(a)[:, None] * ctx(negatives)).sum(2)
                    loss = -(F.logsigmoid(dots) + F.logsigmoid(-negative).sum(1)).mean()
                else:
                    diff = dots + biases(a)[:, 0] + biases(b)[:, 1] - n.log()
                    loss = (torch.clamp((n/10)**0.75, max=1) * diff.square()).mean()
                opt.zero_grad()
                loss.backward()
                opt.step()
        vectors = (word.weight if local else word.weight + ctx.weight).detach().numpy()

        def average(text):
            known = ids(text)
            return vectors[known].mean(0) if known else np.zeros(32)

        scaler = StandardScaler()
        result = score(scaler.fit_transform(list(map(average, train.text))),
                       scaler.transform(list(map(average, val.text))))
        report[method] = dict(f1=result, seconds=perf_counter() - start)
    return report
