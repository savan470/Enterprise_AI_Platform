# Phase 1 handoff · 2027-01-01 UTC

**R03–R05 complete locally.** Phase 0 commit `2396ee9` was merged in
[PR #1](https://github.com/savan470/Enterprise_AI_Platform/pull/1) at
`2e40d7f`. Pulled main and created `feat/1-data` from that merge.
Commit `feat(data): prepare reproducible snapshots and exploration`.
Resolve with `git log -1 --format=%H feat/1-data -- scripts/prepare.py`.
Phase 1 PR pending. [PR summary and setup evidence](10_PROGRESS.md).

## Local state

- Linux Python 3.11.18 inside Docker Desktop container `yoho-p0-python`,
  project at `/work`. The container remains idle (PID 1, sleep). Enter with
  `docker exec -it yoho-p0-python bash` then `source .core/bin/activate`.
  See [README](../README.md) for clean install and restart instructions.
- Compose service `db` is healthy, PostgreSQL 16.15 on a persistent volume.
  Check with `docker compose ps` on the host. `python -m scripts.migrate`
  applied [001](../migrations/001.sql) once and then reported schema current.
  The latest loopback Uvicorn smoke process (PID 1389) exited. No API server is running.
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
- Final preparation and notebook shell PID 1030 exited successfully.
  Ignored logs are `prepare.log` and `notebook.log`. All downloads and
  notebook kernels have stopped. See [execution commands](10_PROGRESS.md),
  [analysis](../reports/eda.md), [notebook](../notebooks/eda.ipynb)
  and [export](../notebooks/eda.py).
- Both phase test directories passed 20 tests each. `python -m pytest -q`
  and `python -m pytest -q --cov=app --cov-report=term-missing` passed 40
  with 99% app statement coverage. [Evidence](../reports/release.md)
  covers both routes and isolated PostgreSQL tests. [Limitations](12_KNOWN_ISSUES.md)
  include source licensing, incomplete direct UCI verification, kernel and
  TestClient warnings, and the unrun conditional Gemini probe.
- Ignored settings are `POSTGRES_PASSWORD`, `APP_DB_PASSWORD`,
  `MIGRATION_DATABASE_URL`, `DATABASE_URL`, `OPERATOR_API_KEY`,
  `REVIEWER_API_KEY`, `GEMINI_API_KEY`, `GEMINI_MODEL`,
  `GEMINI_INPUT_USD_PER_MILLION`, `GEMINI_OUTPUT_USD_PER_MILLION` and
  `GEMINI_PRICE_VERSION`. Provider fields are blank.

## Next gate

After authorization, review and integrate the Phase 1 branch. Run
`git status --short --branch` on the integrated base and confirm a clean
tree. Read [prompts/phase-2.md](../prompts/phase-2.md) and verify the
manifest and split IDs before starting Phase 2. No model training ran.
The runtime role still has only ledger read and audit insert/select rights.
Keep setup privileges separate from HTTP requests.
