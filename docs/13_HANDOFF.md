# Phase 7 handoff · 2027-01-02 local

[PR #7](https://github.com/savan470/Enterprise_AI_Platform/pull/7)
merged at `df5a0a6`. The operations branch remains at `9fb4d90`.
R27 and R28 are verified on local `feat/7-dashboard`. Resolve the commit
with `git log -1 --format=%H feat/7-dashboard -- frontend/index.html`.
Migration 004 and the existing API contracts remain current.

Follow [startup and sign-in](../README.md#dashboard-quick-start) and the
[walkthrough](../reports/walkthrough.md). The temporary browser workers
are stopped. Keep one service worker. Stop it before isolated browser
reproduction. Use the [offline commands](../reports/frontend.md) and
[release checks](../reports/release.md). All 24 Phase 7 tests and 253
total tests passed with 97% app coverage. Chrome covered all 15 routes.
A single live chat used 823 tokens. Do not repeat it. The PDF and planner
tests used fixtures. Check [limitations](12_KNOWN_ISSUES.md) before demo.

Next, review the local changes and obtain authorization before pushing
or opening a PR. After integration and separate Phase 8 authorization,
verify the frozen inputs and judge quota, complete R29–R32 including
RAGAS, release regression evidence, repository review and rehearsal.
Preserve the 20 answers, data, trained models, Qdrant and PostgreSQL.
R14 remains partial. Phase 8 has not started.

## Phase 6 history

PR #6 merged at 71130e7. Phase 6 used `feat/6-operations`.
The single free-tier agent check and 20 golden answers already exist.
[Agent report](../reports/agent.md) · [review checks](../reports/hitl_verification.md)
· [verification](../reports/release.md). Resolve the local commit with
`git log -1 --format=%H feat/6-operations -- app/agent/controller.py`.

Completed all verification jobs. The live probe used 368 tokens at
USD 0, with no mock effects. The isolated matrix blocked or paused
7/7 attempts. Approval tests passed 14, Phase 6 passed 42 and both
full runs passed 229 with 97% app statement coverage. Preserve the
existing live records. For offline reproduction only, stop the worker
and run the following in the Linux core shell.

```bash
source .core/bin/activate
AGENT_EVIDENCE=1 python -m pytest -q tests/phase6/test_agent_evidence.py
python -m pytest -q tests/phase6 -k approval
python -m pytest -q tests/phase6
python -m pytest -q
python -m pytest -q --cov=app --cov-report=term-missing
```

Phase 6 publication and integration are recorded above.

## Phase 5 history

[PR #5](https://github.com/savan470/Enterprise_AI_Platform/pull/5) integrated
Phase 4 at `44aadfb`. Its remote branch remains at `6264228`.
`feat/5-knowledge` started from that merge. Resolve
the implementation with `git log -1 --format=%H feat/5-knowledge -- app/rag/index.py`.
[Progress and PR summary](10_PROGRESS.md) · [retrieval](../reports/retrieval.md) ·
[verification](../reports/release.md).

Migration 003 enabled Phase 5. Keep the generated 50 files in `data/corpus`,
85 active chunks in `artifacts/knowledge`, local model caches, the
PostgreSQL volume and `reports/answers.jsonl` together. Do not commit
these local inputs or stores. All 20 cases are complete. Use
`python -m scripts.verify_knowledge` with the worker stopped for a
provider-free recheck. Follow the [runbook](../README.md#phase-5--knowledge-assistant)
for a clean rebuild. All test and temporary server jobs finished.
34 Phase 5 tests and 187 regression tests passed, 97% app coverage.

**Permanent constraints.** Use the Ryzen 7 5800HS, 8 cores, 16 threads,
15.4 GiB host RAM and 7.46 GiB Docker RAM. Preserve CPU-only PyTorch
and dependency locks. No CUDA, ROCm or DirectML. Keep embeddings and
retrieval local. Zero financial budget, free Gemini only. No billing
changes or automatic fallback. Minimize provider and Codex usage. Use
synthetic or sanitized examples. Preserve all Phase 3 results.

The preferred model `gemini-3.1-flash-lite` was listed and passed one
synthetic structured SDK probe. Owner-confirmed Free project, 48 actual
tokens, USD 0. The pre-merge live endpoint also passed with 503 tokens at zero cost.
The [analysis report](../reports/document_analysis.md) distinguishes these.
Keep the tokenizer under `artifacts/tiktoken/`. Phase 4 applied migration 002.
`python -m pytest -q tests/phase4` passed 56. Both full runs passed 153
with 99% app coverage. No server or test jobs were left running.

## Integrated history

Branch `feat/3-tickets` started at `f04b389`. [PR #3](https://github.com/savan470/Enterprise_AI_Platform/pull/3)
merged Phase 2 commit `3070cf1`. The remote branch is preserved.
Local commit `feat(tickets): train and compare ticket models`. Resolve with
`git log -1 --format=%H feat/3-tickets -- scripts/train_tickets.py`.
R11–R13 passed. R14 training, CV, comparison and reload checks completed.
The required strict transformer improvement failed. See [results](../reports/tickets.md).
The owner accepted 93.33% accuracy for integration. R14 stays partial.
The Phase 3 branch remains available on origin at `f1cc614`.

**R06–R10 integrated.** Phase 1 commit `7a48859` remains on
`feat/1-data` and merged via [PR #2](https://github.com/savan470/Enterprise_AI_Platform/pull/2).
Pulled main and created `feat/2-models` at `aaa7e4c`.
Local commit `feat(models): compare and serve three prediction tasks`.
Resolve with `git log -1 --format=%H feat/2-models -- scripts/train_ml.py`.
[PR summary and evidence](10_PROGRESS.md).

## Local state

- Training PIDs 2277 and 2356 finished all 14 fits. The original evaluation
  stopped on a duplicate metric field. Follow-up scoring PID 2739 reused
  those receipts after the fix. Fresh verification PID 2744 passed and
  promotion completed. Loopback PID 2772 exited. No jobs remain running.
  Keep ignored `train-tickets.log`, `ticket-evaluate.log`,
  `artifacts/nlp/folds.csv`, `artifacts/nlp/manifest.json` and
  `artifacts/nlp/tickets-215da96b6aae/`. The active category and intent
  pipelines are TF-IDF logistic. Run `python -m scripts.train_tickets --verify`
  in the core environment. [Recovery instructions](../README.md#phase-3--support-ticket-triage)
  cover reproducible training and checkpoints. Do not resample or retune
  against the reported holdout.
- [Notebook](../notebooks/03_NLP_Models.ipynb) and Python export verified.
  25 Phase 3 tests, 97 full tests, 99% application coverage. [All six routes](../reports/release.md)
  passed transport checks. Review the multi-entity refund error in
  [known issues](12_KNOWN_ISSUES.md) before using predictions.

- Linux Python 3.11.18 inside Docker Desktop container `yoho-p0-python`,
  project at `/work`. The container remains idle (PID 1, sleep). Enter with
  `docker exec -it yoho-p0-python bash` then `source .core/bin/activate`.
  See [README](../README.md) for clean install and restart instructions.
- Compose service `db` is healthy, PostgreSQL 16.15 on a persistent volume.
  Check with `docker compose ps` on the host. `python -m scripts.migrate`
  applied [001](../migrations/001.sql) once and then reported schema current.
  Both loopback Uvicorn smoke processes (PIDs 1655 and 2144) exited successfully.
  No API server is running.
- Core and eval checks passed for 135 and 90 packages. Install shell PID 54
  and model cache shell PID 131 exited successfully. Ignored logs are
  `core-sync.log`, `eval-sync.log` and `models.log`. Three pinned snapshots
  reside in `artifacts/hub/`. No outstanding downloads.
- `python -m scripts.prepare --seed 42` succeeded with all four public
  snapshots. [Metadata](../reports/sources.json) records the verified UCI
  mirror. Ignored `data/raw/` holds downloads and receipts. `data/processed/`
  holds the four canonical CSVs, `telco_ids.csv`, `retail_ids.csv`,
  `bitext_ids.csv`, join tables, `quarantine.csv`, `todo.json`,
  `manifest.json` and `analytics.json`. Demo fixtures stay in `data/demo/`.
  Keep demo keys out of training. Use the frozen 5,634/1,409 Telco IDs and
  retail time boundaries. Bitext IDs are candidates for later grouping.
  Phase 2 verified the full UCI workbook against the cached input by SHA-256.
  Both verification processes have exited. The successful ZIP check
  supersedes the interrupted direct transfer in `uci-verify.log`.
- `python -m scripts.train_ml --seed 42` completed once. The active
  `artifacts/ml/manifest.json` points to `artifacts/ml/ml-20270101T065326239936Z/`.
  This private directory contains churn, revenue and segment joblib files,
  manifests, fold files, assignments, parity and diagnostic arrays, selection
  and metrics. To verify existing artifacts use `python -m scripts.train_ml --verify`.
  It passed all prediction, digest, ID and pre-cutoff comparisons.
- [Model analysis](../reports/ml.md) and [notebook](../notebooks/02_ML_Models.ipynb)
  document a depth-8 tree, Ridge with alpha 10, and four K-Means segments.
  The notebook executed without refitting. [Export](../notebooks/02_ML_Models.py)
  verified. Training and notebook shells (1580 and 1665) exited successfully.
  Ignored logs include `train-ml.log`, `ml-verify.log`, `ml-notebook.log`
  and `ml-export.log`.
- `python -m pytest -q tests/phase2` passed 32. `python -m pytest -q`
  and `python -m pytest -q --cov=app --cov-report=term-missing` passed 72
  with 99% app statement coverage. [Evidence](../reports/release.md)
  covers five routes and isolated PostgreSQL tests. [Limitations](12_KNOWN_ISSUES.md)
  include historical scope, HR licensing, kernel and TestClient warnings
  and the conditional Gemini probe.
- Ignored settings are `POSTGRES_PASSWORD`, `APP_DB_PASSWORD`,
  `MIGRATION_DATABASE_URL`, `DATABASE_URL`, `OPERATOR_API_KEY`,
  `REVIEWER_API_KEY`, `GEMINI_API_KEY`, `GEMINI_MODEL`,
  `GEMINI_INPUT_USD_PER_MILLION`, `GEMINI_OUTPUT_USD_PER_MILLION` and
  `GEMINI_PRICE_VERSION` and `GEMINI_FREE_TIER_CONFIRMED`.
  Optional generation controls are listed in [setup](../README.md#phase-4--structured-document-analysis).
  Never print or copy credentials. Clear the tier confirmation if status
  changes or becomes uncertain.

## Next gate

Review R23–R26 and the outstanding human review of rendered policies.
Preserve the remaining free quota. Verify project
status before further provider work. Keep setup privileges separate from
the runtime role, which has scoped grants for the approved tables.
