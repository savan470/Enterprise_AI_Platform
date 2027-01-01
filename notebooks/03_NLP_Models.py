#!/usr/bin/env python
# coding: utf-8

# # Support ticket intelligence
# **Can a compact local classifier triage a ticket accurately, and does supervised transformer fine-tuning improve on it?** Category and intent have targets. Priority, sentiment and entities use transparent rules. This notebook reuses measured outputs from the offline jobs. It never fits models or prints private rows.

# In[1]:


from pathlib import Path
import sys
root = Path.cwd()
if root.name == "notebooks":
    root = root.parent
sys.path.insert(0, str(root))
from IPython.display import Image, display
from app.nlp.report import NAMES, comparison, counts, errors, rows
from app.nlp.service import TicketService, read, rules

reports = root / "reports"
metrics = read(reports / "ticket_metrics.json")
data = metrics["data"]
def chart(name):
    display(Image(filename=str(reports / "ticket_charts" / (name + ".png")), width=870))
print(metrics["version"], data["split_sha256"])
print({key: data[key] for key in ("total", "normalized", "components", "conflicting_rows", "eligible")})


# ## Dataset and preprocessing
# The Bitext dataset contains synthetic support requests. Only the redacted instruction enters the models. We remove the demo ticket, normalize Unicode, mask slots, case-fold and tokenize. We link exact matches and one-word variants of longer templates, remove label conflicts and keep one representative per component. The sample of 1,200 groups is stratified by category. The first of five grouped splits reserves the final evaluation set. The other 960 examples share the same three grouped development folds.
#
# The tables compare original support against each sampled partition. Small classes have wider uncertainty. Response, flags and identifiers stay outside the model.

# In[2]:


for task in ("category", "intent"):
    frame = counts(metrics, task)
    print(task, frame.sum().to_dict())
    display(frame)
chart("support")


# ## TF-IDF and vector representations
# Unigrams and bigrams preserve specific ticket phrases. Separate category and intent logistic heads search C inside development folds. The pilot trains 32-dimensional Word2Vec skip-gram vectors with local negative sampling, and GloVe vectors with a global weighted log co-occurrence objective. We average known words and use zeros when none are available. These averages discard word order. The scores below concern one development fold only.

# In[3]:


for key in ("category", "intent"):
    m = metrics["models"][key]
    print(key, m["grid"], "chosen C", m["C"])
print(metrics["pilot"])


# ## Custom neural network and transformer
# The PyTorch network receives at most 5,000 fold-local TF-IDF features per example. A DataLoader creates dense batches for a 128-unit ReLU layer, 0.2 dropout and class logits. Adam minimizes cross entropy over three epochs. The curves average the training and validation results across folds.
#
# Each DistilBERT run starts from the same pinned base, with a new sequence-classification head, dynamic padding to at most 96 tokens, AdamW at 2e-5, batch size eight and one epoch. The development comparison includes a second schedule with training-fold inverse-frequency loss weights and constant learning rate. The validation metrics below determine which configuration advances to the final evaluation.

# In[4]:


print(metrics["selection"])
for key, m in rows(metrics):
    print(NAMES[key], "folds", [round(x, 4) for x in m["folds"]], "SD", round(m["cv_sd"], 4))
chart("mlp")
chart("transformer")


# ## Held-out evaluation and error analysis
# Precision and recall are macro averages. Times cover grouped training and refit for each configuration. Milliseconds measure mean warm single-ticket inference. Artifact size counts files loaded for prediction. Intent uses different labels and is evaluated separately. Inspect the most frequent confusion pairs below each task.

# In[5]:


display(comparison(metrics).round(4))
print("Category macro-F1 difference, transformer minus TF-IDF", round(metrics["delta"], 4))
for key, model in rows(metrics):
    print(NAMES[key], errors(model))
    chart("matrix_" + key)


# ## Inference and limitations
# Examples are independently written. The input never goes to a generation provider. Names after explicit labels are masked. Dates and amounts preserve the API representation. Priority favors critical events over urgency. Sentiment handles simple negation and neutral ties. Rules have no supervised accuracy estimate. They can miss irony, ambiguous names and indirect cues.

# In[6]:


service = TicketService(root / "artifacts" / "nlp")
assert service.ready and service.version == metrics["version"]
for text, expected in metrics["examples"].items():
    reply = service.predict(text).model_dump()
    assert reply == expected
    print(text, reply)
print(rules("Name: Demo User. Urgent refund of INR 500 by 2026-12-31."))


# ## Conclusion
# Short synthetic requests often contain an explicit topic term. A pretrained encoder has few updates to learn a new decision boundary, especially on rare classes. The measured comparison applies to this frozen sample. The application uses the highest development macro-F1 and the separately validated intent pipeline. Review ambiguous or high-impact decisions before acting.

# In[7]:


print("Deployed", NAMES[metrics["selection"]["selected"]])
print("Strict transformer improvement", "passed" if metrics["delta"] > 0 else "missed")
