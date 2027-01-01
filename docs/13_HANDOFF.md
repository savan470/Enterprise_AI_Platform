# Phase 3 handoff · 2027-01-01 UTC

On `feat/3-tickets` from integrated `f04b389`. [PR #3](https://github.com/savan470/Enterprise_AI_Platform/pull/3)
merged Phase 2 commit `3070cf1`. The remote branch is preserved.
Local commit `feat(tickets): train and compare ticket models`. Resolve with
`git log -1 --format=%H feat/3-tickets -- scripts/train_tickets.py`.
R11–R13 passed. R14 training, CV, comparison and reload checks completed.
The required strict transformer improvement failed. See [results](../reports/tickets.md).
No Phase 3 push or PR.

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
  `GEMINI_PRICE_VERSION`. Provider fields are blank.

## Next gate

Review the missed R14 gate and the example error before authorizing Phase 3
publication and integration. No Phase 4 work has started. The provider
probe and approved model pricing remain outstanding before provider use.
The runtime role still has only ledger read and audit insert/select rights.
Keep setup privileges separate from HTTP requests.
