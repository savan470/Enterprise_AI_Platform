"""Fold-local ticket training. Each job writes a completion receipt last."""
import json
from pathlib import Path
from time import perf_counter

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import GridSearchCV, PredefinedSplit
from sklearn.pipeline import Pipeline

from app.nlp.data import SEED
from app.nlp.text import normalize

REVISION = "12040accade4e8a0f71eabdb258fecc2e7e948be"
SNAPSHOT = Path("artifacts/hub/models--distilbert--distilbert-base-uncased/snapshots") / REVISION
WEIGHT_HASH = "5e3f1108e3cb34ee048634875d8482665b65ac713291a7e32396fb18f6ff0063"


def save(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n")
    temp.replace(path)


def digest(path):
    with path.open("rb") as handle:
        from hashlib import file_digest
        return file_digest(handle, "sha256").hexdigest()


def vectorizer(**kwargs):
    return TfidfVectorizer(ngram_range=(1, 2), preprocessor=normalize, lowercase=False,
                           sublinear_tf=True, **kwargs)


def baseline(dev, task, folder):
    model = Pipeline([("tfidf", vectorizer()),
                      ("classifier", LogisticRegression(max_iter=500, random_state=SEED))])
    start = perf_counter()
    cv = GridSearchCV(model, {"classifier__C": [1, 5, 20, 100]},
                      scoring="f1_macro", cv=PredefinedSplit(dev.fold), error_score="raise")
    cv.fit(dev.body_redacted, dev[task])
    elapsed = perf_counter() - start
    fitted = cv.best_estimator_
    joblib.dump(fitted, folder / "pipeline.joblib", compress=3)
    folds = [float(cv.cv_results_[f"split{i}_test_score"][cv.best_index_]) for i in range(3)]
    save(folder / "result.json", dict(labels=fitted.classes_.tolist(), seconds=elapsed,
         folds=folds, C=cv.best_params_["classifier__C"],
         grid=dict(zip(["1", "5", "20", "100"], cv.cv_results_["mean_test_score"].tolist())),
         parity=fitted.predict(dev.body_redacted).tolist()))


def encode(tokenizer, texts):
    return tokenizer(list(texts), truncation=True, max_length=96, padding=False)


def distil(train, val, folder, labels, balanced=False):
    import torch
    from transformers import (AutoModelForSequenceClassification, AutoTokenizer,
                              DataCollatorWithPadding, Trainer, TrainingArguments, set_seed)
    from transformers.trainer_utils import get_last_checkpoint
    set_seed(SEED)
    start = perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(SNAPSHOT, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        SNAPSHOT, local_files_only=True, num_labels=len(labels),
        label2id={label: i for i, label in enumerate(labels)}, id2label=dict(enumerate(labels)))

    def dataset(rows):
        tokens = encode(tokenizer, rows.text)
        return [{**{key: values[i] for key, values in tokens.items()}, "labels": labels.index(y)}
                for i, y in enumerate(rows.category)]

    def metrics(output):
        return {"macro_f1": f1_score(output.label_ids, output.predictions.argmax(1), average="macro")}

    checkpoints = folder / "checkpoints"
    trainer_class = Trainer
    if balanced:
        counts = train.category.value_counts().reindex(labels)
        weights = torch.tensor(len(train) / (len(labels) * counts.values), dtype=torch.float32)

        class BalancedTrainer(Trainer):
            def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
                targets = inputs.pop("labels")
                output = model(**inputs)
                loss = torch.nn.functional.cross_entropy(
                    output.logits, targets, weight=weights.to(targets.device))
                return (loss, output) if return_outputs else loss

        trainer_class = BalancedTrainer
    args = TrainingArguments(
        output_dir=str(checkpoints), use_cpu=not torch.cuda.is_available(),
        num_train_epochs=1, per_device_train_batch_size=8, per_device_eval_batch_size=8,
        learning_rate=2e-5, optim="adamw_torch", seed=SEED, data_seed=SEED,
        lr_scheduler_type="constant" if balanced else "linear",
        eval_strategy="epoch" if val is not None else "no", save_strategy="steps",
        save_steps=40, save_total_limit=1, logging_steps=10, disable_tqdm=True,
        dataloader_pin_memory=False, report_to=[], save_safetensors=True)
    trainer = trainer_class(model=model, args=args, train_dataset=dataset(train),
                            eval_dataset=dataset(val) if val is not None else None,
                            processing_class=tokenizer, data_collator=DataCollatorWithPadding(tokenizer),
                            compute_metrics=metrics)
    resume = get_last_checkpoint(str(checkpoints)) if checkpoints.exists() else None
    result = trainer.train(resume_from_checkpoint=resume)
    elapsed = perf_counter() - start
    history = trainer.state.log_history
    row = dict(seconds=elapsed, steps=result.global_step, resumed=bool(resume),
               loss=result.training_loss, labels=labels, history=history)
    if val is not None:
        evaluation = next(r for r in reversed(history) if "eval_macro_f1" in r)
        row.update(f1=evaluation["eval_macro_f1"], val_loss=evaluation["eval_loss"])
    else:
        trainer.save_model(str(folder / "model"))
        row["parity"] = trainer.predict(dataset(train.iloc[:32])).predictions.argmax(1).tolist()
    save(folder / "result.json", row)
