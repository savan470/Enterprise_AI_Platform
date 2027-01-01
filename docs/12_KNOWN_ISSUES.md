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
|R01 log, R31 · open for integration|The local branch has no published PR. Push and PR creation lacked authorization.|After authorization publish the branch, record its actual PR URL and integrate before the next phase.|

The Docker Desktop Python shell uses a private Compose hostname. A host
interpreter cannot resolve that name. Use the [container instructions](../README.md#docker-desktop-with-no-ubuntu-distribution)
for this checkout. The API smoke server has stopped. During a database outage
the service emits sanitized fallback warnings. These do not create database rows.
