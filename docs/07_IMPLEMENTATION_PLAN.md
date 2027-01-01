# Two days • 24 active hours

Critical path — infrastructure → data → models and tickets → common LLM service → retrieval → agent → browser → release. Use separate offline processes for neural training during phases 4–5 and frozen answer generation during 6–7. Limit CPU threads and pause training during latency checks. Start RAGAS in phase 8 while checking routes. Never parallelize edits to shared files.

## Phase 0 · Bootstrap a protected local service

Day 1, elapsed 00:00–01:30 (90 minutes). Requires clean Git base and Python 3.11.

**Files and outputs** — app/main.py app/config.py app/api/health.py app/db/ migrations/001.sql app/security/ compose.yaml .env.example .gitignore requirements.txt README.md. Add tests/phase0/ and reuse shared helpers.

**API** — GET /health.

- [ ] R01 · P0 · 45 min — Python environment and Git deliverables. Set up .env template, ignore rules, feature workflow and locked requirements. Verify — Clean install, no secrets tracked, PR log started.
- [ ] R02 · P0 · 45 min — FastAPI status and persistence. Migrate tables, expose protected health, auth, limits and audit. Verify — Fresh DB ready, unauthorized and throttled requests rejected.

Create scripts/migrate.py. Install both environments using doc 03. Start model cache downloads with pinned revisions. Probe the configured model with synthetic input only if credential and budget permit. Define shared request IDs, redaction and API error models now. Record one real PR or its pending state at every handoff.

**Test cases** — missing key, unavailable DB, repeat migration, 429. Run against isolated fixtures and include at least one success case per route.

```bash
docker compose up -d db && python -m scripts.migrate
python -m pytest -q tests/phase0
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. Use one worker and a single initial migration. Start model downloads now.

## Phase 1 · Prepare reproducible snapshots and exploration

Day 1, elapsed 01:30–03:30 (120 minutes). Requires 0 and source access.

**Files and outputs** — app/data/ scripts/prepare.py notebooks/eda.ipynb notebooks/eda.py reports/eda.md reports/charts/ app/api/analytics.py. Add tests/phase1/ and reuse shared helpers.

**API** — GET /analytics.

- [ ] R03 · P0 · 40 min — OOP CSV Excel JSON and REST enrichment. Load four tables and cache dated API response. Verify — Format fixtures pass, timeout and HTTP failure recorded.
- [ ] R04 · P0 · 35 min — Missing values, types, duplicates, joins and numerical summaries. Quarantine invalid keys and reconcile joins. Verify — Inner, left and outer counts plus sums match fixture.
- [ ] R05 · P1 · 45 min — Labelled EDA charts, report and notebook export. Render five figures and export notebook. Verify — Five readable PNGs, executed notebook, .py and summary exist.

Use the five-step scripts.prepare specification in doc 04. Execute the notebook before exporting. Include chart_png_base64 for the browser, avoiding new unprotected static report paths. Seed an isolated demo customer with predictors and CRM record.

**Test cases** — bad numeric, duplicate IDs, orphan joins, timeout and 500. Run against isolated fixtures and include at least one success case per route.

```bash
python -m scripts.prepare --seed 42 && jupyter nbconvert --to python notebooks/eda.ipynb
python -m pytest -q tests/phase1
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. Use cached inputs or flagged deterministic fixtures. Keep all formats and chart types.

## Phase 2 · Compare and serve three prediction tasks

Day 1, elapsed 03:30–06:30 (180 minutes). Requires 1 canonical tables.

**Files and outputs** — app/ml/ scripts/train_ml.py app/api/predict.py artifacts/ml/ reports/ml.md. Add tests/phase2/ and reuse shared helpers.

**API** — POST /predict/churn, /predict/revenue, /predict/segment.

- [ ] R06 · P0 · 35 min — Leakage-free Pipeline and ColumnTransformer. Freeze IDs and train-fold transforms. Verify — Split assertions and future sentinel pass.
- [ ] R07 · P1 · 40 min — Linear, Ridge and Lasso revenue comparison. Rolling validation and tuning. Verify — Three held-out MAE and RMSE entries.
- [ ] R08 · P0 · 50 min — Logistic, tree, forest and XGBoost churn. Stratified tuning and inference. Verify — Four F1, AUC and confusion matrices plus versioned prediction.
- [ ] R09 · P1 · 30 min — K-Means segmentation. Scale RFM, plot inertia and silhouette. Verify — Chosen k justified and segment reload matches.
- [ ] R10 · P0 · 25 min — Saved models and prediction routes. Publish manifest and serve all three. Verify — Three authenticated route tests and artifact parity.

Publish fold IDs, validation selection, test metrics, inertia and silhouette plots. Test all loaders in a fresh process. For reproducibility store feature order, data hash and library versions beside each model.

**Test cases** — unseen category, disjoint folds, future data sentinel, reload parity. Run against isolated fixtures and include at least one success case per route.

```bash
python -m scripts.train_ml --seed 42
python -m pytest -q tests/phase2
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. Shrink grids and rows before dropping algorithms. Record exclusions.

## Phase 3 · Train and compare ticket models

Day 1, elapsed 06:30–09:30 (180 minutes). Requires 1 frozen ticket groups and 0 model cache.

**Files and outputs** — app/nlp/ scripts/train_tickets.py app/api/ticket.py artifacts/nlp/ reports/tickets.md. Add tests/phase3/ and reuse shared helpers.

**API** — POST /predict/ticket.

- [ ] R11 · P0 · 40 min — Ticket category, priority, sentiment, intent and entities. Baseline and disclosed auxiliary rules. Verify — All fields plus names, dates and amounts checked.
- [ ] R12 · P2 · 15 min — Word2Vec and GloVe exploration. Compare mean-vector approaches and OOV handling in report. Verify — Record measured pilot or mark conceptual only.
- [ ] R13 · P1 · 40 min — Custom PyTorch training. Dataset, DataLoader, MLP, Adam and checkpoint. Verify — Reloaded weights reproduce class IDs.
- [ ] R14 · P1 · 85 min — Fine-tuned DistilBERT, CV and benchmark. Train with Trainer and compare identical splits. Verify — Report fold scores and whether test macro-F1 beats baseline.

Start the long job early and redirect its output to an ignored training log. Verify baseline independently. Recheck completion at phase 8. A smoke batch cannot count as fine-tuning or cross-validation.

**Test cases** — entity spans, conflicting cues, padding, fold overlap, checkpoint parity. Run against isolated fixtures and include at least one success case per route.

```bash
python -m scripts.train_tickets --seed 42 --folds 3
python -m pytest -q tests/phase3
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. Launch baseline first. Keep it live while neural jobs run. One real fine-tune plus holdout is partial if CV cannot finish.

## Phase 4 · Extract grounded fields from evaluation text

Day 1, elapsed 09:30–11:00 (90 minutes). Requires 0 auth, DB and Gemini access.

**Files and outputs** — app/llm/ app/api/document.py reports/transformer.md. Add tests/phase4/ and reuse shared helpers.

**API** — POST /analyze/document.

- [ ] R15 · P0 · 65 min — Structured PDF/text LLM analysis. Shared metered client, few-shot prompt and Pydantic. Verify — Valid attributes, score, strengths, gaps, reasons and evidence.
- [ ] R16 · P1 · 25 min — Prompt controls and Transformer brief. Document attention, limits and hallucinations. Verify — Settings captured and invalid JSON rejected.

Implement shared redaction, usage reservation, retry and provider interfaces now for this endpoint. Use docs 08 scoring and evidence policy. Expose no private reasoning. Check the structured response and schema repair against fixtures.

**Test cases** — malformed JSON, unsupported claim, injection, oversize PDF, quota. Run against isolated fixtures and include at least one success case per route.

```bash
python -m pytest -q tests/phase4 -k document
python -m pytest -q tests/phase4
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. One schema, two tiny examples and text-layer PDFs only. No OCR.

## Phase 5 · Deliver indexed evidence and streaming chat

Day 1, elapsed 11:00–12:00 for corpus and indexing, then day 2, 00:00–03:00 (240 minutes). Requires 0 database, 4 shared adapter, corpus specification.

**Files and outputs** — app/rag/ app/api/knowledge.py app/api/stream.py scripts/build_corpus.py scripts/index_corpus.py scripts/export_answers.py reports/retrieval.md. Add tests/phase5/ and reuse shared helpers.

**API** — POST /documents/ingest, /search, /chat and GET /sessions/{session_id}/messages.

- [ ] R17 · P0 · 60 min — 50+ PDF Word CSV TXT files and metadata. Generate corpus, parse and index chunks. Verify — 50 unique readable sources and page round-trips.
- [ ] R18 · P0 · 40 min — Semantic search plus hybrid fusion. MiniLM, BM25 and RRF. Verify — Both lists influence ordered scored hits.
- [ ] R19 · P2 · 25 min — Rewrite, HyDE and cross-encoder. Add optional expansions and reranking. Verify — Trace stages and compare against fusion alone.
- [ ] R20 · P0 · 50 min — Async streaming and strict fallback. Validate cited sentences before release. Verify — Known and unknown probes pass over real stream.
- [ ] R21 · P1 · 35 min — Postgres chat, sliding history and summaries. Persist sessions and bounded context. Verify — Restart restores turns and summary watermark.
- [ ] R22 · P0 · 30 min — tiktoken, cost and 429 handling. Meter every provider call and export evidence. Verify — Retry and cap fixtures pass, 20 answer rows attempted.

Use docs/CORPUS.md and golden.csv. Stop the first day after corpus construction and initial indexing. scripts.index_corpus submits files via authenticated HTTP to a running server, never opens a second local Qdrant client. Start uvicorn after building sources and before indexing. Export real answers asynchronously once settings are frozen.

**Test cases** — duplicate ingest, bad citation, split SSE frame, refusal, 429, resume session. Run against isolated fixtures and include at least one success case per route.

```bash
python -m scripts.build_corpus && python -m scripts.index_corpus && python -m scripts.export_answers
python -m pytest -q tests/phase5
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. Keep dense plus BM25, RRF, persistence and citations. Disable HyDE then reranking only if blocked. Freeze and export answers now.

## Phase 6 · Execute bounded multi-tool runs with approval

Day 2, elapsed 03:00–06:00 (180 minutes). Requires 2–5 callable services.

**Files and outputs** — app/agent/ app/api/agent.py tests/phase6/. Add tests/phase6/ and reuse shared helpers.

**API** — POST /agent/run, /agent/approve/{action_id} and GET /agent/actions, /agent/runs/{run_id}.

- [ ] R23 · P0 · 40 min — ReAct, memory, limits and tool recovery. Persist observations and vector summaries. Verify — Recovery works, step 16 denied across resume.
- [ ] R24 · P0 · 50 min — Six or more typed tools and report. Register eight schemas listed in design. Verify — Validate arguments and exercise each tool.
- [ ] R25 · P0 · 55 min — All writes and sends need HITL. Bind pending actions and atomically execute mocks. Verify — Zero preapproval effects and one receipt per approved action.
- [ ] R26 · P0 · 35 min — PII, injection, cost and timestamped audit. Enforce shared guards on tools and streams. Verify — Adversarial fixtures blocked and sanitized ledger reconciles.

Test tool access at the executor boundary, including direct calls. Approval must commit a mock effect before resume. Include public purpose and receipt in the run report. Never expose raw model deliberation.

**Test cases** — forced send, rejection, expired approval, double submit, step 16, exhausted budget. Run against isolated fixtures and include at least one success case per route.

```bash
python -m pytest -q tests/phase6 -k approval
python -m pytest -q tests/phase6
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. One pending action per run. Keep every effect gated. Use compact report text.

## Phase 7 · Connect a unified browser to actual services

Day 2, elapsed 06:00–08:30 (150 minutes). Requires 0–6 route contracts.

**Files and outputs** — frontend/index.html frontend/app.js frontend/styles.css frontend/vendor/ app/main.py reports/walkthrough.md. Add tests/phase7/ and reuse shared helpers.

**API** — GET / static shell and all existing APIs.

- [ ] R27 · P0 · 100 min — Unified chat, search, reasoning steps and approval UI. Connect tabs to APIs and reviewer queue. Verify — Citations, public step summaries and decisions visible.
- [ ] R28 · P1 · 50 min — End-to-end operational integration. Link analytics, models and analysis to workflow. Verify — One browser walkthrough and failure recovery recorded.

Build a responsive overview with KPI counts and five charts. Add prediction forms with separate retail and Telco selectors or ID fields, ticket input, PDF/text analysis, search, session chat and a run timeline. Use a second reviewer tab with fresh credentials. Show loading, empty, degraded, rejected and expired states. Disable repeat approvals. Test in a browser against the running service.

**Test cases** — missing key, streamed fragments, reload history, separate reviewer, disabled repeat click. Run against isolated fixtures and include at least one success case per route.

```bash
python -m pytest -q tests/phase7
python -m pytest -q tests/phase7
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. Use Bootstrap tabs and tables. Cut styling first. No hard-coded responses.

## Phase 8 · Collect measured evidence and rehearse

Day 2, elapsed 08:30–12:00 (210 minutes). Requires integrated build and frozen answers.

**Files and outputs** — scripts/evaluate.py tests/phase8/ reports/ragas.md reports/release.md README.md docs/. Add tests/phase8/ and reuse shared helpers.

**API** — verify every protected route.

- [ ] R29 · P1 · 55 min — RAGAS on 20–30 questions. Evaluate fixed 20 with per-case scores. Verify — All 20 valid and mean faithfulness strictly above 0.85 for pass.
- [ ] R30 · P0 · 65 min — Automated protected endpoint tests. Run route, security and regression matrix. Verify — Every protected route tested and suite green.
- [ ] R31 · P0 · 30 min — GitHub feature branches, PRs and README. Verify actual history and reproduction steps. Verify — Real PR references, example env, reports and setup reviewed.
- [ ] R32 · P0 · 60 min — Live demonstration and debug reserve. Rehearse happy path and failure cases. Verify — Clean restart and live walkthrough recorded.

Read docs/DEMO.md. Check outstanding training and answer export jobs first. Run the judge in the isolated environment. Preserve unscored rows. Verify the README on a clean clone, reconcile every ID and rehearse the seven-minute demo.

**Test cases** — fresh installation, route matrix, quota, cross-owner access, demo replay. Run against isolated fixtures and include at least one success case per route.

```bash
.eval/bin/python -m scripts.evaluate && python -m pytest -q --cov=app --cov-report=term-missing
python -m pytest -q tests/phase8
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. Start evaluation first, reserve final hour for fixes and rehearsal. Publish incomplete counts honestly.
