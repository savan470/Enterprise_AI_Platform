"""Freeze one representative per sampled, label-consistent template component."""
import json
from hashlib import sha256
from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold, train_test_split

from app.data.sources import HASHES
from app.ml.features import require, validate_split
from app.nlp.text import normalize

ROOT = Path("artifacts/nlp")
SEED = 42
FINGERPRINT = "3876acd69897fc9f34625307fb5041c17410ba0618216601013f532dd3ce7047"


def load(root=Path("data/processed")):
    meta = json.loads((root / "manifest.json").read_text())
    require(meta["demo"] is False and meta["seed"] == SEED and
            meta["sources"]["bitext.csv"]["sha256"] == HASHES["bitext.csv"], "Wrong source")
    rows = pd.read_csv(root / "tickets.csv", keep_default_na=False,
                       usecols=["id", "body_redacted", "category", "intent"])
    rows = rows[rows.id != "demo:ticket"].reset_index(drop=True)
    ids = pd.read_csv(root / "bitext_ids.csv", index_col="id")
    require(validate_split(rows.set_index("id"), ids).eq("candidate").all(), "Invalid candidates")
    data = rows.to_csv(index=False, lineterminator="\n").encode()
    require(sha256(data).hexdigest() == FINGERPRINT, "Ticket snapshot changed")
    return rows


def components(texts):
    # Exact equality at every length, one insertion/deletion or substitution
    # for longer patterns. Join transitively so a bridge cannot cross folds.
    parent = list(range(len(texts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}
    for i, text in enumerate(texts):
        words = tuple(text.split())
        signatures = [words]
        if len(words) >= 6:
            for j in range(len(words)):
                shorter = words[:j] + words[j+1:]
                signatures.append((j, *shorter))
        for sig in signatures:
            other = seen.setdefault(sig, i)
            parent[find(i)] = find(other)
    for i, text in enumerate(texts):
        words = tuple(text.split())
        if len(words) >= 6:
            for j in range(len(words)):
                other = seen.get(words[:j] + words[j+1:])
                if other is not None:
                    parent[find(i)] = find(other)
    return [find(i) for i in range(len(texts))]


def group(rows):
    frame = rows.copy()
    frame["text"] = frame.body_redacted.map(normalize)
    frame["group"] = components(frame.text.tolist())
    groups = frame.groupby("group")
    conflict = groups[["category", "intent"]].transform("nunique").gt(1).any(axis=1)
    good = frame[~conflict & frame.text.ne("")]
    reps = good.sort_values("id").drop_duplicates("group")
    stats = dict(total=len(frame), normalized=frame.text.nunique(), components=groups.ngroups,
                 conflicting_rows=int(conflict.sum()), eligible=len(reps))
    return reps, stats


def assign(reps, limit=1200):
    if len(reps) > limit:
        reps, _ = train_test_split(reps, train_size=limit, stratify=reps.category, random_state=SEED)
    df = reps.reset_index(drop=True)
    outer = StratifiedGroupKFold(5, shuffle=True, random_state=SEED)
    dev, test = next(outer.split(df, df.category, df.group))
    df["fold"] = -1
    inner = StratifiedGroupKFold(3, shuffle=True, random_state=SEED)
    train = df.iloc[dev]
    for k, (_, val) in enumerate(inner.split(train, train.category, train.group)):
        df.loc[dev[val], "fold"] = k
    require(df.index[df.fold == -1].equals(pd.Index(test)), "Outer partition changed")
    require(df.group.is_unique and df.id.is_unique and df.text.is_unique, "Template overlap")
    for k in range(3):
        fit = df[(df.fold >= 0) & (df.fold != k)]
        require(set(fit.category) == set(df.category) and set(fit.intent) == set(df.intent),
                "Insufficient training groups")
    return df


def freeze(root=ROOT):
    rows = load()
    reps, stats = group(rows)
    df = assign(reps)
    payload = df[["id", "group", "fold"]].to_csv(index=False, lineterminator="\n").encode()
    root.mkdir(exist_ok=True, parents=True)
    path = root / "folds.csv"
    if path.exists():
        require(path.read_bytes() == payload, "Frozen assignments changed")
    else:
        path.write_bytes(payload)
    stats["split_sha256"] = sha256(payload).hexdigest()
    stats["input_sha256"] = FINGERPRINT
    stats["counts"] = {name: {label: [int((d[name] == label).sum()) for d in
                                      (rows, df[df.fold >= 0], df[df.fold < 0])]
                              for label in sorted(rows[name].unique())}
                       for name in ("category", "intent")}
    return df, stats
