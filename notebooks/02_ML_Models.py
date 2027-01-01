#!/usr/bin/env python
# coding: utf-8

# # Phase 2 • Customer model review
# This notebook reads saved evaluation outputs and reuses the report module. It performs no training or model selection. The checked-in aggregate files are sufficient to run it. Row-level identifiers, model weights and per-customer predictions remain local.

# In[1]:


import json
from pathlib import Path
import sys

root = Path.cwd()
if root.name == "notebooks":
    root = root.parent
sys.path.insert(0, str(root))

from IPython.display import Image, Markdown, display
from app.ml.report import FIGURES, sections

reports = root / "reports"
metrics = json.loads((reports / "ml_metrics.json").read_text())
manifest = metrics["manifest"]
assert metrics["version"] == manifest["version"]
for task, chosen in manifest["selected"].items():
    assert metrics[task]["selected"] == chosen
text = list(sections(metrics))

def show(section):
    block = text[section].replace("](sources.json)", "](../reports/sources.json)")
    display(Markdown(block.replace("](ml_metrics.json)", "](../reports/ml_metrics.json)")))
    for name in FIGURES[section]:
        display(Image(filename=str(reports / "ml_charts" / f"{name}.png"), width=860))

show(0)
for task, spec in manifest["models"].items():
    print(task, "features in serving order", ", ".join(spec["features"]))


# ### Selection audit
# The same seeds and folds apply to competing estimators. The next check compares the saved decisions with the validation scores alone. Reserved labels and future transactions are excluded from feature construction. No Phase 1 table is regenerated.

# In[2]:


scores = metrics["churn"]["results"]
assert max(scores, key=lambda key: scores[key]["cv"]) == manifest["selected"]["churn"]
scores = metrics["revenue"]["results"]
assert min((key for key in scores if "cv" in scores[key]), key=lambda key: scores[key]["cv"]) == manifest["selected"]["revenue"]
show(1)


# ### Interpreting churn
# The decision tree relies heavily on month-to-month status. The higher AUC of the forest indicates stronger ranking across thresholds. Choosing a campaign threshold would require a cost model and independent validation. The snapshot gives no evidence about how customers would respond to outreach.

# In[3]:


show(2)
for month, (train, validation) in zip(("July", "August", "September"), metrics["revenue"]["fold_sizes"]):
    print(month, "training rows", train, "validation rows", validation)


# ### Interpreting revenue
# The vertical band at zero actual revenue shows the cost of predicting purchases for inactive customers. The upper tail makes RMSE much larger than MAE. A customer-level forecast is a planning estimate, with no guarantee of a purchase.

# In[4]:


show(3)
profiles = metrics["segment"]["profiles"]
assert sum(row["customers"] for row in profiles) == metrics["segment"]["customers"]
print("Customer shares")
for row in profiles:
    print(row["description"], f'{row["customers"] / metrics["segment"]["customers"]:.1%}')


# ## Conclusions
# The three outputs support different decisions. Use the churn label for historical review, the November forecast for a dated gross-sales estimate and RFM profiles to distinguish purchase patterns. The four-cluster solution preserves an interpretable high-frequency group and a dormant group, with moderate separation. Segment descriptions are local to this fitted version. The next evaluation would need new time periods and independent validation of business outcomes.
