# Risks and known issues

|Trigger|Action|Impact to disclose|
|---|---|---|
|No Gemini quota or unavailable model|Check configured model and rate card during setup. Keep retrieval and typed errors working.|No live analysis, generation, agent planning or judge credit until retried.|
|CPU benchmark still running at integration freeze|Use validated baseline and log unfinished folds.|DistilBERT superiority and full neural CV unproven.|
|Dataset or model host unavailable|Use verified cache, otherwise labelled synthetic fixtures for smoke tests.|No real-source metrics from substitute rows.|
|No ticket priority or sentiment labels|Use rules and independent fixture checks.|No learned priority or sentiment benchmark.|
|Limited synthetic corpus|Audit reference facts and include separate negative probes.|Results cannot establish enterprise reliability.|
|Local single worker restarts|Reload manifests and sessions. In-memory limits reset.|No distributed enforcement.|
|No GitHub access|Maintain branches and local commit history and prepare PR summaries.|Actual PR requirement remains open.|

Track new issues with affected ID, reproduction steps, severity, workaround and close evidence.

## Phase 0 · 2027-01-01 UTC

|ID and severity|Observed and reproduction|Recovery and close evidence|
|---|---|---|
|R01 · resolved|Docker Desktop was stopped and the initial loopback port was reserved by Windows. Compose failed to bind.|Started Docker Desktop and changed the local binding to 15432. `docker compose up -d --wait db` reached healthy and migration 001 passed twice including the no-op.|
|R02 · low, open|Each pytest run warns that Starlette is deprecating httpx in TestClient.|Keep the verified lock. Review the transport during the next approved dependency refresh and rerun both suites to close.|
|R01 setup, R15 and R22 · high before provider use, open|Gemini credentials, model and approved rates were absent. No two-call probe ran.|Keep calls disabled. With authorization, verify rates and bounds, run the synthetic structured and streaming probes and record the accepted model and cost before use. No Phase 1 dependency.|
|R01 log, R31 · resolved for Phase 0|The initial remote was empty.|[PR #1](https://github.com/savan470/Enterprise_AI_Platform/pull/1) merged at `2e40d7f`. Later phase PRs remain open.|

The Docker Desktop Python shell uses a private Compose hostname. A host
interpreter cannot resolve that name. Use the [container instructions](../README.md#docker-desktop-with-no-ubuntu-distribution)
for this checkout. The API smoke server has stopped. During a database outage
the service emits sanitized fallback warnings. These do not create database rows.

## Phase 1 · 2027-01-01 UTC

|ID and severity|Observed and reproduction|Recovery and close evidence|
|---|---|---|
|R03 · medium, direct host open|The [UCI ZIP](https://archive.ics.uci.edu/static/public/352/online+retail.zip) and [direct XLSX](https://archive.ics.uci.edu/ml/machine-learning-databases/00352/Online%20Retail.xlsx) were slow. Incomplete transfers were stopped.|The [pinned mirror](../reports/sources.json) supplied `data/raw/retail.xlsx`. Size, CRC32 and the first 2,735,573 bytes matched the official ZIP member. A full direct-source SHA-256 comparison remains unrun.|
|R03 · medium before redistribution|No license declared by the HR mirror. Telco repository licensing does not separately establish dataset terms.|Keep the snapshots local. Review permissions before redistributing. The two synthetic public datasets are the specified HR and Bitext inputs.|
|R04 · resolved|Four positive invoice prices rounded to zero under numeric(12,2).|Excluded sub-penny lines that round to zero before reconciliation. See `test_penny_scale_before_price_filter` and [analysis](../reports/eda.md).|
|R05 · low, local use only|The local ipykernel warned about unencrypted TCP transport during execution.|Keep the kernel confined to the local container and use aggregate outputs. Revisit transport before any shared deployment.|
