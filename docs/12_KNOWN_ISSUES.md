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
|R01 setup, R15 and R22 · updated in Phase 4|The initial key and rates were absent. The owner later confirmed free-only access. A minimal [structured probe](../reports/document_analysis.md) passed.|No streaming probe in Phase 4. Check tier and quota again before any later live work.|
|R01 log, R31 · resolved for Phase 0|The initial remote was empty.|[PR #1](https://github.com/savan470/Enterprise_AI_Platform/pull/1) merged at `2e40d7f`. Later phase PRs remain open.|

The Docker Desktop Python shell uses a private Compose hostname. A host
interpreter cannot resolve that name. Use the [container instructions](../README.md#docker-desktop-with-no-ubuntu-distribution)
for this checkout. The API smoke server has stopped. During a database outage
the service emits sanitized fallback warnings. These do not create database rows.

## Phase 1 · 2027-01-01 UTC

|ID and severity|Observed and reproduction|Recovery and close evidence|
|---|---|---|
|R03 · resolved in Phase 2|The direct UCI workbook transfer ended prematurely. Phase 1 used a [pinned mirror](../reports/sources.json).|The complete workbook from the [official ZIP](https://archive.ics.uci.edu/static/public/352/online+retail.zip) and `data/raw/retail.xlsx` matched by SHA-256. [Verification](../reports/release.md) closes the partial comparison.|
|R03 · medium before redistribution|No license declared by the HR mirror. Telco repository licensing does not separately establish dataset terms.|Keep the snapshots local. Review permissions before redistributing. The two synthetic public datasets are the specified HR and Bitext inputs.|
|R04 · resolved|Four positive invoice prices rounded to zero under numeric(12,2).|Excluded sub-penny lines that round to zero before reconciliation. See `test_penny_scale_before_price_filter` and [analysis](../reports/eda.md).|
|R05 · low, local use only|The local ipykernel warned about unencrypted TCP transport during execution.|Keep the kernel confined to the local container and use aggregate outputs. Revisit transport before any shared deployment.|

## Phase 2 · 2027-01-01 UTC

|ID and severity|Observation|Impact and recovery|
|---|---|---|
|R08 · medium, interpretation|Tree validation F1 exceeded XGBoost by about 0.00077. The tree missed 160 of the 374 churners in the historical holdout.|Keep the validation choice. Further selection or threshold changes need independent data and an operating cost definition.|
|R07 · medium, temporal scope|The only out-of-time result is November 2011. Lasso beat Ridge by about £0.94 MAE that month. Ridge had the lowest rolling validation MAE.|Only November is supported by this refit. Reassess with later complete periods before extending the forecast.|
|R09 · medium, descriptive use|The elbow rule picked four clusters with silhouette 0.3583. Two clusters scored 0.4178.|Treat the four profiles as descriptive. Check stability on additional snapshots before acting on them.|
|R10 · local artifact dependency|A missing or incompatible bundle produces a task-specific 503. Only aggregate evidence is tracked.|On this machine run `python -m scripts.train_ml --verify` and restart the worker. For a fresh checkout follow [setup and training](../README.md). Never load untrusted joblib files.|

The pre-existing Starlette warning and local kernel transport warning remain.
They did not prevent any tests or notebook cells from running.

## Phase 3 · 2027-01-01 UTC

|ID and severity|Observation|Impact and recovery|
|---|---|---|
|R11 · medium before real use|Bitext is synthetic. Normalization and transitive single-token grouping can merge distinct requests or miss paraphrases. The filtered group sample is not a prevalence estimate.|Keep the frozen test partition sealed for selection. Check real-world performance separately with reviewed, independently labelled examples.|
|R11 · medium for interpretation|Priority and sentiment have no ground truth. Entity detection is pattern based. Names after labels are masked and offsets refer to the original input.|Rules can miss irony, unlabelled names or indirect requests. Review critical cases. Avoid real personal data. No claim of supervised accuracy for the rules.|
|R12 · scope|The local vector pilot uses one development fold and 32 dimensions.|Treat its scores as exploratory. It does not measure pretrained vectors or a second independent test.|
|R13 and R14 · recovery|A model directory by itself need not contain a completed fit. The versioned directory and fold assignments are local only.|Use [checkpoint recovery](../README.md#phase-3--support-ticket-triage). Verify complete receipts, hashes and parity before restarting the worker.|
|R11 · medium, example failure|The supplied urgent refund with labelled name, date and amount was classified as ORDER / change_order. Urgency, masking, date and amount were correct. A shorter refund request mapped correctly.|High synthetic accuracy does not guarantee transfer to multi-entity requests. Review predictions before acting. Evaluate such requests on new independently labelled examples before changing preprocessing.|
|R14 · high, open assessment gate|The best transformer schedule reached 0.9321 category macro-F1 on the common holdout. Logistic reached 0.9929. The strict improvement requirement failed.|Keep the validation-selected baseline. Short templated requests and only one epoch limit the comparison. Any further model design needs a new independent final evaluation. Do not retune on these 240 examples.|
|R14 · scoring defect resolved|Duplicate labels during metric assembly interrupted the original job after fitting. The miniature test reproduced the exception.|Corrected the merge and reused all receipts, pilot and frozen selection. The new scoring process, fresh reload and full suites passed. See [progress](10_PROGRESS.md).|

## Phase 4 · 2027-01-01 UTC

|ID and severity|Observation|Impact and recovery|
|---|---|---|
|R15 · resolved|Initial multipart tests returned 422 on valid PDFs. The installed Starlette FormData object has no async context manager.|Explicit cleanup in finally. Valid, malformed, scan and oversize tests now pass.|
|R15 · provider scope|The owner confirmed the project tier. The live SDK and full synthetic PDF endpoint checks passed.|Reconfirm the free tier after any model, project, key or billing change. Clear confirmation when uncertain. Never enable paid fallback.|
|R15 · human review required|PII and injection detection are pattern based. A real quote can be ambiguous. Unlabelled names, indirect instructions or protected proxies may evade detection.|Use only fictional or sanitized documents. Review evidence manually. Coverage cannot support automatic hiring or rejection.|
|R15 · input limits|No OCR. Encrypted, active or malformed PDFs are rejected. Linux parsing is resource constrained. The reservation can exhaust the token cap before the text limit.|Use a shorter sanitized text excerpt or text-layer PDF. Verify the cached tokenizer and usage state before retrying.|
|R16 · provider reliability|Low temperature and JSON schema cannot guarantee factual output. One repair is permitted within budget.|After a repeated malformed reply expect a sanitized 502. Check aggregate usage by request ID without logging prompts.|

## Phase 5 · 2027-01-02 local

|Area|Limitation|Action|
|---|---|---|
|R17|All 50 files regenerated identically. Automated fact and page checks passed. Rendered human review remains open.|Review fictional policies against the manifest before demonstration. Use only synthetic or sanitized inputs. No OCR.|
|R18–R19|One embedded owner. Old points remain on disk. Reranking added about 354 ms on average without improving top-source accuracy on these 20 cases.|Stop the worker before benchmarking or export. Preserve the verified manifest and canonical sources. Rebuild through HTTP if restoration fails. Recalibrate after corpus changes.|
|R19–R20|HyDE generation and ambiguous rewrite failures were tested with doubles. Local expansion and reranking used real encoders. The rejection set is small. Pattern checks can miss indirect instructions or PII.|Leave HyDE off unless quota permits. Verify the cited sentence answers the intended question. No RAGAS score yet.|
|R21|Access is scoped to the local operator role. All holders of that key share one identity. Turn serialization is in-process.|Use one worker and keep the operator key private. A shared credential does not provide individual user isolation.|
|R22|Live export finished. Remaining daily quota is unknown. A timeout or disconnect may leave estimated usage.|Inspect reservations before retry. Preserve the ignored export and database for offline checks. Do not replay a visible generation or enable billing.|
|Testing|Existing Starlette TestClient deprecation remains.|Keep the locked environment and revisit on an approved dependency update.|

## Phase 6 · 2027-01-02 local

|Area|Observed constraint and recovery|
|---|---|
|R23|One exclusive application worker. A restart marks abandoned running work failed. Pending and resumable runs retain persisted decisions. Inspect the run before starting another. Seven-day memory expiry filters retrieval. Physical removal needs maintenance.|
|R24|The single live goal verified churn selection only. The multi-tool planner and HTTP fault injection were scripted. The existing CPU services read the real models and corpus. Sales counts are transaction lines. JSONPlaceholder represents demo tasks only.|
|R25|The seven-attempt measurement uses isolated data and simulated reviewer requests. Shared operator and reviewer roles cannot identify different people with the same key. Rejected or expired proposals require a new run. Inspect receipts on an uncertain response. No real delivery or CRM integration.|
|R26|Heuristics can miss obfuscated injection or unlabelled PII. Keep synthetic inputs. Uncertain usage can consume budget. Remaining free quota is unknown. No paid fallback.|
|Tests|An initial validation loop reached 429 and the first full collection found an overlapping Phase 2 module name. Isolated the inputs and renamed the new file. The existing TestClient warning remains.|

## Phase 7 · 2027-01-02 local

|Area|Observed constraint and recovery|
|---|---|
|Browser|Verified Chrome at four widths. Other engines, physical phones and assistive technology remain unverified. The file walkthrough exercised PDF analysis and TXT ingestion.|
|Data|Analytics omits transaction count and health has no independent NLP status. Forecasting supports November 2011. Shared keys represent roles. Use one worker and separate tabs.|
|Providers|Only one live chat ran. PDF extraction by the provider and agent planning used fixtures. Remaining free quota is unknown. Do not repeat the live test or write into the frozen index.|
|Recovery|An unrelated installed scripts package interfered with the host test driver. Use Python with `-s`. A fixture explanation failed evidence checks with 502. Corrected the fixture. A hidden duplicate status confused a test locator. Targeted the visible status and opened details explicitly. Final walkthrough passed.|
|Checks|Expected negative paths generated 401, 409 and a separate intentional Stop cancellation. No unexpected browser errors. The existing TestClient deprecation warning remains. R14 is still partial.|
