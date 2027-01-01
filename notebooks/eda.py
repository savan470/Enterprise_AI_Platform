#!/usr/bin/env python
# coding: utf-8

# # Customer and support exploration
# This notebook reads the cleaned tables from the repository root. It keeps source populations separate, excludes the linked demo records, and uses only development customers for churn. Retail charts stop before the November holdout. The full import totals are used only for reconciliation.

# In[1]:


from pathlib import Path
import sys

root = Path.cwd()
if root.name == "notebooks":
    root = root.parent
sys.path.insert(0, str(root))

from app.data.report import ReportWriter, load_eda
from IPython.display import Image, Markdown, display

data = root / "data/processed"
reports = root / "reports"
telco, sales, categories = load_eda(data)
writer = ReportWriter(data, reports)
print("Retained counts", writer.manifest["counts"])
print("Reconciliation", writer.manifest["joins"])


# ## Grouping cost
# Time the monthly aggregation on the local development window. This measurement excludes file loading and plotting.

# In[2]:


history = sales[sales.sold_at < "2011-11-01"]
months = history.sold_at.dt.to_period("M")
if 'get_ipython' in globals():
    get_ipython().run_line_magic('timeit', '-r 3 -n 5 history.groupby(months).gross_pence.sum()')


# ## Distributions and source limitations
# The same report writer is called by the preparation script. Each plot shows one measure, with its unit on the axis. Category counts describe the published synthetic requests.

# In[3]:


writer.render(telco, sales, categories)
report = (reports / "eda.md").read_text(encoding="utf-8")
display(Markdown(report.split("![monthly]")[0]))
for name in ("monthly", "contract", "tenure", "charges", "categories"):
    display(Image(filename=str(reports / "charts" / f"{name}.png"), width=760))
