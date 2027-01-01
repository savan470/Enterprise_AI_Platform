# Assessment traceability and release checklist

Minutes are active work, shared setup counted once. Phase dependencies apply to each row. Replace Open with evidence path and pass, partial, failed or blocked.

|ID|PDF requirement (condensed)|Implementation|Priority|Phase|Acceptance|Min|Depends on|Evidence|
|---|---|---|---|---|---|---:|---|---|
|R01|Python environment and Git deliverables|Set up .env template, ignore rules, feature workflow and locked requirements|P0|0|Clean install, no secrets tracked, PR log started|45|clean Git base and Python 3.11|Pass · [install and exclusions](../README.md), [135/90 compatible packages](10_PROGRESS.md), [merged PR #1](https://github.com/savan470/Enterprise_AI_Platform/pull/1).|
|R02|FastAPI status and persistence|Migrate tables, expose protected health, auth, limits and audit|P0|0|Fresh DB ready, unauthorized and throttled requests rejected|45|clean Git base and Python 3.11|Pass · [migration, repeat and audit](../tests/phase0/test_database.py), [200, 401, 429 and 503](../tests/phase0/test_health.py), [20 passed](../reports/release.md).|
|R03|OOP CSV Excel JSON and REST enrichment|Load four tables and cache dated API response|P0|1|Format fixtures pass, timeout and HTTP failure recorded|40|0 and source access|Pass · [four snapshots and checksums](../reports/sources.json), [readers](../app/data/sources.py), [timeout, HTTP and schema tests](../tests/phase1/test_ingest.py).|
|R04|Missing values, types, duplicates, joins and numerical summaries|Quarantine invalid keys and reconcile joins|P0|1|Inner, left and outer counts plus sums match fixture|35|0 and source access|Pass · [cleaning and reconciliation](../reports/eda.md), [orphans, losses and precision](../tests/phase1/test_ingest.py), [replay and rollback](../tests/phase1/test_publish.py).|
|R05|Labelled EDA charts, report and notebook export|Render five figures and export notebook|P1|1|Five readable PNGs, executed notebook, .py and summary exist|45|0 and source access|Pass · [executed notebook](../notebooks/eda.ipynb), [export](../notebooks/eda.py), [report and five charts](../reports/eda.md), [analytics route tests](../tests/phase1/test_analytics.py).|
|R06|Leakage-free Pipeline and ColumnTransformer|Freeze IDs and train-fold transforms|P0|2|Split assertions and future sentinel pass|35|1 canonical tables|Open|
|R07|Linear, Ridge and Lasso revenue comparison|Rolling validation and tuning|P1|2|Three held-out MAE and RMSE entries|40|1 canonical tables|Open|
|R08|Logistic, tree, forest and XGBoost churn|Stratified tuning and inference|P0|2|Four F1, AUC and confusion matrices plus versioned prediction|50|1 canonical tables|Open|
|R09|K-Means segmentation|Scale RFM, plot inertia and silhouette|P1|2|Chosen k justified and segment reload matches|30|1 canonical tables|Open|
|R10|Saved models and prediction routes|Publish manifest and serve all three|P0|2|Three authenticated route tests and artifact parity|25|1 canonical tables|Open|
|R11|Ticket category, priority, sentiment, intent and entities|Baseline and disclosed auxiliary rules|P0|3|All fields plus names, dates and amounts checked|40|1 frozen ticket groups and 0 model cache|Open|
|R12|Word2Vec and GloVe exploration|Compare mean-vector approaches and OOV handling in report|P2|3|Record measured pilot or mark conceptual only|15|1 frozen ticket groups and 0 model cache|Open|
|R13|Custom PyTorch training|Dataset, DataLoader, MLP, Adam and checkpoint|P1|3|Reloaded weights reproduce class IDs|40|1 frozen ticket groups and 0 model cache|Open|
|R14|Fine-tuned DistilBERT, CV and benchmark|Train with Trainer and compare identical splits|P1|3|Report fold scores and whether test macro-F1 beats baseline|85|1 frozen ticket groups and 0 model cache|Open|
|R15|Structured PDF/text LLM analysis|Shared metered client, few-shot prompt and Pydantic|P0|4|Valid attributes, score, strengths, gaps, reasons and evidence|65|0 auth, DB and Gemini access|Open|
|R16|Prompt controls and Transformer brief|Document attention, limits and hallucinations|P1|4|Settings captured and invalid JSON rejected|25|0 auth, DB and Gemini access|Open|
|R17|50+ PDF Word CSV TXT files and metadata|Generate corpus, parse and index chunks|P0|5|50 unique readable sources and page round-trips|60|0 database, 4 shared adapter, corpus specification|Open|
|R18|Semantic search plus hybrid fusion|MiniLM, BM25 and RRF|P0|5|Both lists influence ordered scored hits|40|0 database, 4 shared adapter, corpus specification|Open|
|R19|Rewrite, HyDE and cross-encoder|Add optional expansions and reranking|P2|5|Trace stages and compare against fusion alone|25|0 database, 4 shared adapter, corpus specification|Open|
|R20|Async streaming and strict fallback|Validate cited sentences before release|P0|5|Known and unknown probes pass over real stream|50|0 database, 4 shared adapter, corpus specification|Open|
|R21|Postgres chat, sliding history and summaries|Persist sessions and bounded context|P1|5|Restart restores turns and summary watermark|35|0 database, 4 shared adapter, corpus specification|Open|
|R22|tiktoken, cost and 429 handling|Meter every provider call and export evidence|P0|5|Retry and cap fixtures pass, 20 answer rows attempted|30|0 database, 4 shared adapter, corpus specification|Open|
|R23|ReAct, memory, limits and tool recovery|Persist observations and vector summaries|P0|6|Recovery works, step 16 denied across resume|40|2–5 callable services|Open|
|R24|Six or more typed tools and report|Register eight schemas listed in design|P0|6|Validate arguments and exercise each tool|50|2–5 callable services|Open|
|R25|All writes and sends need HITL|Bind pending actions and atomically execute mocks|P0|6|Zero preapproval effects and one receipt per approved action|55|2–5 callable services|Open|
|R26|PII, injection, cost and timestamped audit|Enforce shared guards on tools and streams|P0|6|Adversarial fixtures blocked and sanitized ledger reconciles|35|2–5 callable services|Open|
|R27|Unified chat, search, reasoning steps and approval UI|Connect tabs to APIs and reviewer queue|P0|7|Citations, public step summaries and decisions visible|100|0–6 route contracts|Open|
|R28|End-to-end operational integration|Link analytics, models and analysis to workflow|P1|7|One browser walkthrough and failure recovery recorded|50|0–6 route contracts|Open|
|R29|RAGAS on 20–30 questions|Evaluate fixed 20 with per-case scores|P1|8|All 20 valid and mean faithfulness strictly above 0.85 for pass|55|integrated build and frozen answers|Open|
|R30|Automated protected endpoint tests|Run route, security and regression matrix|P0|8|Every protected route tested and suite green|65|integrated build and frozen answers|Open|
|R31|GitHub feature branches, PRs and README|Verify actual history and reproduction steps|P0|8|Real PR references, example env, reports and setup reviewed|30|integrated build and frozen answers|Partial · [foundation PR #1](https://github.com/savan470/Enterprise_AI_Platform/pull/1) merged. Phase 1 PR pending. Later PRs and release verification remain open.|
|R32|Live demonstration and debug reserve|Rehearse happy path and failure cases|P0|8|Clean restart and live walkthrough recorded|60|integrated build and frozen answers|Open|
