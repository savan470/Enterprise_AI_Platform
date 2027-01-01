"""Aggregate-only analyses, shared by the executed notebook and Markdown report."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

NAMES = {"category": "TF-IDF logistic", "mlp": "PyTorch MLP",
         "distilbert": "DistilBERT", "balanced": "DistilBERT (weighted)",
         "intent": "Intent logistic"}


def rows(data):
    for key in ("category", "mlp", data["selection"]["transformer"], "intent"):
        yield key, data["models"][key]


def comparison(data):
    return pd.DataFrame([dict(Model=NAMES[key], Accuracy=r["accuracy"], Precision=r["precision"],
                              Recall=r["recall"], MacroF1=r["macro_f1"], WeightedF1=r["weighted_f1"],
                              Seconds=r["seconds"], Milliseconds=r["latency_ms"],
                              MiB=r["bytes"]/2**20) for key, r in rows(data)]).set_index("Model")


def counts(data, task):
    return pd.DataFrame.from_dict(data["data"]["counts"][task], orient="index",
                                  columns=["Clean", "Development", "Holdout"])


def errors(row):
    labels = row["labels"]
    confusions = [(int(n), labels[i], labels[j]) for (i, j), n in
                  np.ndenumerate(row["matrix"]) if i != j and n]
    return ", ".join(f"{a} → {b} ({n})" for n, a, b in sorted(confusions, reverse=True)[:3]) or "None"


def charts(data, out):
    out.mkdir(exist_ok=True)
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                         "font.size": 10, "axes.titleweight": "bold"})
    navy, green = "#254966", "#138579"

    def finish(fig, key):
        fig.tight_layout()
        fig.savefig(out / (key + ".png"), dpi=130, bbox_inches="tight")
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    counts(data, "category").iloc[:, 1:].sort_values("Development").plot.barh(
        stacked=True, color=[navy, green], ax=ax)
    ax.set(title="Category support across the frozen sample", xlabel="Template groups", ylabel="")
    finish(fig, "support")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    histories = data["models"]["mlp"]["history"]
    for ax, metric, label in zip(axes, ("loss", "f1"), ("Cross entropy", "Macro-F1")):
        for key, color in (("train", navy), ("validation", green)):
            values = np.array([[e[key][metric] for e in history] for history in histories])
            ax.plot([1, 2, 3], values.mean(0), "o-", color=color, label=key.title())
        ax.set(xlabel="Epoch", ylabel=label, xticks=[1, 2, 3], title=f"MLP  /  mean {label.lower()}")
        ax.legend()
    finish(fig, "mlp")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    variant = data["selection"]["transformer"]
    for fold, history in enumerate(data["models"][variant]["history"]):
        logs = [h for h in history if "loss" in h]
        axes[0].plot([h["step"] for h in logs], [h["loss"] for h in logs], label=f"Fold {fold+1}")
    axes[0].set(xlabel="Optimizer step", ylabel="Training loss", title=NAMES[variant])
    axes[0].legend()
    for i, (key, r) in enumerate(list(rows(data))[:3]):
        axes[1].plot([1, 2, 3], r["folds"], "o-", label=NAMES[key])
    axes[1].set(xticks=[1, 2, 3], xlabel="Validation fold", ylabel="Macro-F1",
                title="Grouped development evaluation", ylim=(-0.02, 1.04))
    axes[1].legend(loc="center left", fontsize=8)
    finish(fig, "transformer")

    for key, r in rows(data):
        n = len(r["labels"])
        size = 14 if n > 15 else 7
        fig, ax = plt.subplots(figsize=(size, size * 0.9))
        image = ax.imshow(r["matrix"], cmap="Blues", vmin=0)
        for (i, j), value in np.ndenumerate(r["matrix"]):
            if value:
                ax.text(j, i, str(value), ha="center", va="center",
                        color="white" if value > image.get_clim()[1]*0.6 else navy)
        ax.set_xticks(range(n), r["labels"], rotation=55, ha="right")
        ax.set_yticks(range(n), r["labels"])
        ax.set(title=NAMES[key] + "  /  held-out ticket counts", xlabel="Predicted", ylabel="Actual")
        finish(fig, "matrix_" + key)


def table(frame):
    cols = ["Label", *frame.columns]
    body = ["| " + " | ".join(map(str, cols)) + " |", "|---" + "|---:"*(len(cols)-1) + "|"]
    for key, row in frame.iterrows():
        body.append("| " + str(key) + " | " + " | ".join(
            str(x) if isinstance(x, int) else f"{x:.4f}" for x in row.tolist()) + " |")
    return "\n".join(body)


def report(data):
    info = data["data"]
    bert = data["selection"]["transformer"]
    chosen = data["selection"]["selected"]
    pilot = data["pilot"]
    delta = data["delta"]
    trial = data["alternative"]
    outcome = "passed" if delta > 0 else "missed"
    cv = {NAMES[k]: [*r["folds"], r["cv_mean"], r["cv_sd"]] for k, r in rows(data)}
    cv["Other DistilBERT schedule"] = [*trial["folds"], trial["cv_mean"], trial["cv_sd"]]
    lines = [f"""# Support ticket intelligence · {data['version']}

## Population and leakage controls

The [Bitext source](sources.json) is a published synthetic support dataset. Phase 1 supplied {info['total']:,} unique cleaned instructions. The isolated demo is excluded. The input is the redacted instruction alone. Category and intent are separate targets. Response, flags, identifiers, other labels and group assignments never enter the feature vectors.

Unicode normalization, case folding, masking of labelled names, placeholders, dates, money and numeric identifiers, and tokenization left {info['normalized']:,} distinct texts. Exact matches and one-word edits on longer templates (at least six words on the longer side) form {info['components']:,} connected components. Dropping conflicting components removed {info['conflicting_rows']:,} rows. We kept the lowest hashed ID in each eligible component ({info['eligible']:,} groups) before sampling 1,200 stratified by category. This deliberately changes the original mix. Short paraphrases, unlabelled names and more distant similarities may survive.

Seed 42, first of five stratified group folds held out. Three grouped folds on 960 development examples share exactly the same IDs across classifiers. The remaining 240 examples are for final scoring. Split SHA-256 `{info['split_sha256']}`. See [metrics](ticket_metrics.json) for dependencies, source fingerprint and training configuration.

![Category distribution](ticket_charts/support.png)

{table(counts(data, "category"))}

### Intent support

{table(counts(data, "intent"))}

## Development comparison

Both logistic pipelines fit word unigrams and bigrams with sublinear TF and IDF inside each training fold. C candidates were 1, 5, 20 and 100. Category chose {data['models']['category']['C']} and intent chose {data['models']['intent']['C']}. The custom PyTorch Dataset and DataLoader densify capped 5,000-feature TF-IDF batches of 16. A 128-unit ReLU layer, dropout 0.2 and linear logits train with cross entropy and Adam at 0.001 for three epochs.

DistilBERT uses cached revision `{data['revision']}`. Each fit starts from fresh base weights with a new category head. Hugging Face Trainer uses dynamic padding up to 96 tokens, AdamW at 2e-5, batch eight and one epoch. We compared linear decay to constant rate with inverse-frequency loss weights learned inside each training fold. The other schedule took {trial['seconds']:.2f} s including any completed refit. Only the better schedule by mean development macro-F1 went to holdout.

{table(pd.DataFrame.from_dict(cv, orient="index", columns=["Fold 1", "Fold 2", "Fold 3", "Mean", "Population SD"]))}

![MLP curves](ticket_charts/mlp.png)

![DistilBERT training and fold results](ticket_charts/transformer.png)

### Embedding pilot

On development fold one we trained 32-dimensional vectors locally for ten passes with a two-token window. Word2Vec skip-gram predicts nearby words using five negative samples. GloVe fits weighted log co-occurrence counts aggregated across the training text. Both average known words, use zero for empty vectors and standardize on training data. Of {pilot['tokens']} validation tokens, {pilot['oov']} were out of vocabulary. TF-IDF ignores unseen grams but preserves sparse term and phrase identity. The three logistic heads used the same category C. This fold participated in tuning and is exploratory.

|Representation|Validation macro-F1|
|---|---:|
|TF-IDF|{pilot['tfidf']:.4f}|
|Word2Vec mean|{pilot['word2vec']['f1']:.4f}|
|GloVe mean|{pilot['glove']['f1']:.4f}|

## Final evaluation

**{NAMES[chosen]}** won on validation. The intent model is a separate task. Precision and recall are macro averages. Seconds cover search or three folds plus refit for the indicated configuration. Latency is mean milliseconds per warm local prediction on the same first 50 holdout texts, excluding HTTP. MiB counts inference files including the tokenizer or vectorizer and excludes resumable training checkpoints.

{table(comparison(data))}

DistilBERT minus category TF-IDF was **{delta:+.4f} macro-F1**. The strict improvement target was **{outcome}**. Short formulaic tickets often contain the exact topic word. A single epoch gives the new neural classification head few updates and minority classes have little support. These are possible explanations. This synthetic sample cannot establish production performance.

## Errors

Rows are true classes. Columns are predictions. The most frequent off-diagonal cells are shown for each classifier.
"""]
    for key, result in rows(data):
        lines.append(f"### {NAMES[key]}\n\n{errors(result)}\n\n![Confusion counts](ticket_charts/matrix_{key}.png)\n")
    lines.append("""## Rules and local inference

There are no supervised priority, sentiment or entity labels. Critical outage or fraud overrides urgency, otherwise priority defaults to standard. Sentiment counts positive and negative terms with short negation scope and neutral ties. Labelled person spans are masked. Valid ISO dates and currency amounts retain values per the API contract. Offsets are half-open Unicode character positions. These patterns can miss indirect requests, ambiguous names, irony and obfuscation. No general rule accuracy is claimed.

Examples below are independently written prompts passed to the selected service. They are illustrative and outside the evaluation split.
""")
    for text, result in data["examples"].items():
        lines.append(f"- {text} → {result['category']} / {result['intent']} / {result['priority']} / {result['sentiment']}")
    return "\n".join(lines) + "\n"
