# Phase 2 handoff · 2027-01-01 UTC

**R06–R10 complete locally.** Phase 1 commit `7a48859` remains on
`feat/1-data` and merged via [PR #2](https://github.com/savan470/Enterprise_AI_Platform/pull/2).
Pulled main and created `feat/2-models` at `aaa7e4c`.
Local commit `feat(models): compare and serve three prediction tasks`.
Resolve with `git log -1 --format=%H feat/2-models -- scripts/train_ml.py`.
Phase 2 publication awaits authorization. [PR summary and evidence](10_PROGRESS.md).

## Local state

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
  reside in `artifacts/hub/`. No outstanding download or training jobs.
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

After authorization, review and integrate the Phase 2 branch. Run
`git status --short --branch` on the integrated base and confirm a clean
tree. Read [prompts/phase-3.md](../prompts/phase-3.md), verify the Bitext
candidate IDs and cached DistilBERT revision, and confirm grouping and
conflict handling before ticket training. Phase 3 has not started.
The runtime role still has only ledger read and audit insert/select rights.
Keep setup privileges separate from HTTP requests.
