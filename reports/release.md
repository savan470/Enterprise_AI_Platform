# Verification evidence · Phase 0 only

2027-01-01 UTC on `feat/0-foundation`, Linux x86-64 CPython 3.11.18 with
[the CPU lock](../requirements.txt) and PostgreSQL 16. No release gate
beyond the current phase has been assessed.

| Command | Passed | Failed | Skipped | Warnings |
|---|---:|---:|---:|---:|
| `python -m pytest -q tests/phase0` | 20 | 0 | 0 | 1 |
| `python -m pytest -q` | 20 | 0 | 0 | 1 |
| `python -m pytest -q --cov=app --cov-report=term-missing` | 20 | 0 | 0 | 1 |

These runs repeat the same cases. Coverage was 237/237 measured statements
in `app/` (100%). Scripts, SQL and branch coverage are outside that figure.
The warning concerns Starlette TestClient's httpx transport in the frozen core lock.

[Route tests](../tests/phase0/test_health.py) cover 1/1 registered protected
method/path pairs, GET /health. They check both roles, denial and throttling,
body and query rejection, failure envelopes, masking and recovery.
[Database tests](../tests/phase0/test_database.py) create fresh databases,
check schema, role privileges, persisted audit rows, repeat migration,
checksum and missing-file detection, and rollback on SQL failure.

An additional temporary single-worker Uvicorn process on loopback returned
401 without a key and 200 degraded for each authorized role against the
migrated Compose database. It exited after verification. No provider calls,
training, model inference or evaluation ran. See [progress](../docs/10_PROGRESS.md)
for installation and cache evidence.
