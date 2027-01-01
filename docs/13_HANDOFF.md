# Phase 0 handoff · 2027-01-01 UTC

**R01 and R02 complete locally.** Branch `feat/0-foundation` from `c6476f1`.
Commit `feat(foundation): bootstrap a protected local service`. Resolve the
exact commit with `git log -1 --format=%H feat/0-foundation -- migrations/001.sql`.
PR pending, no push or integration. [PR summary and setup evidence](10_PROGRESS.md).

## Local state

- Linux Python 3.11.18 inside Docker Desktop container `yoho-p0-python`,
  project at `/work`. The container remains idle (PID 1, sleep). Enter with
  `docker exec -it yoho-p0-python bash` then `source .core/bin/activate`.
  See [README](../README.md) for clean install and restart instructions.
- Compose service `db` is healthy, PostgreSQL 16.15 on a persistent volume.
  Check with `docker compose ps` on the host. `python -m scripts.migrate`
  applied [001](../migrations/001.sql) once and then reported schema current.
  The loopback Uvicorn smoke process (PID 406) exited. No API server is running.
- Core and eval checks passed for 135 and 90 packages. Install shell PID 54
  and model cache shell PID 131 exited successfully. Ignored logs are
  `core-sync.log`, `eval-sync.log` and `models.log`. Three pinned snapshots
  reside in `artifacts/hub/`. No outstanding download or training jobs.
- `python -m pytest -q tests/phase0`, `python -m pytest -q` and
  `python -m pytest -q --cov=app --cov-report=term-missing` each passed all
  20 cases. [Evidence](../reports/release.md) covers the only route and
  isolated PostgreSQL tests. [Open issues](12_KNOWN_ISSUES.md) include one
  TestClient warning and the unrun conditional Gemini probe. Health is
  degraded until optional capabilities exist.
- Ignored settings are `POSTGRES_PASSWORD`, `APP_DB_PASSWORD`,
  `MIGRATION_DATABASE_URL`, `DATABASE_URL`, `OPERATOR_API_KEY`,
  `REVIEWER_API_KEY`, `GEMINI_API_KEY`, `GEMINI_MODEL`,
  `GEMINI_INPUT_USD_PER_MILLION`, `GEMINI_OUTPUT_USD_PER_MILLION` and
  `GEMINI_PRICE_VERSION`. Provider fields are blank.

## Next gate

Integrate the foundation commit after review. From the integrated base run
`git status --short --branch` and confirm a clean tree. Then read
[prompts/phase-1.md](../prompts/phase-1.md) and verify source access and
licensing before data work. Neither access nor Phase 1 work has been attempted.
The runtime role currently has only ledger read and audit insert/select
permissions. Keep setup privileges separate from HTTP requests.
