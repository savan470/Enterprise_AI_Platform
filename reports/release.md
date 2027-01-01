# Verification evidence

## Phase 2 · 2027-01-01 UTC

Branch `feat/2-models` from `aaa7e4c`. [Phase 1 PR #2](https://github.com/savan470/Enterprise_AI_Platform/pull/2)
merged after 40 local tests passed and the 75-path scan found no private
input paths, generated credentials or known key patterns. No hosted checks
were configured. The remote feature branch remains available.

**Official UCI comparison passed.** After a premature end to the direct
XLSX stream, a 23,715,478-byte [UCI ZIP](https://archive.ics.uci.edu/static/public/352/online+retail.zip)
download completed. The SHA-256 of its entire decompressed `Online Retail.xlsx`
member matched the [cached 23,715,344-byte workbook](sources.json).
Both digests were `43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d`.
This check left the training data unchanged.

| Command | Passed | Failed | Skipped | Warnings |
|---|---:|---:|---:|---:|
| `python -m pytest -q tests/phase2` | 32 | 0 | 0 | 1 |
| `python -m pytest -q` | 72 | 0 | 0 | 1 |
| `python -m pytest -q --cov=app --cov-report=term-missing` | 72 | 0 | 0 | 1 |

Application statement coverage was 1,106/1,112 (99%). All statements in
the three prediction handlers and ML modules were covered. The six uncovered
statements are in the data modules. Coverage excludes scripts, SQL and
notebooks. The single Starlette TestClient warning is unchanged.

- [Feature tests](../tests/phase2/test_features.py) exercise missing values,
  unseen categories, fold-specific statistics, excluded identifiers, overlap
  checks, temporal boundaries and future sentinels. [Evidence tests](../tests/phase2/test_evidence.py)
  verify demo exclusion, split drift, tables and figure generation.
- [Prediction tests](../tests/phase2/test_predict.py) cover each POST, typed
  responses, malformed and oversized input, unknown records, wrong role,
  authentication, throttling, missing files, schema drift, label order,
  incompatible dependencies and reload parity.
- `python -m scripts.train_ml --verify` reloaded version
  `ml-20270101T065326239936Z`. Compared 7,044 probabilities (including the
  isolated demo), 3,974 forecasts and 3,974 assignments against the original
  fitted pipelines at relative and absolute tolerance 1e-10. All matched.
  The saved fold memberships matched the Phase 1 split IDs and chronological
  boundaries. Rebuilding both retail serving frames from history alone
  reproduced every feature.
- Five of five current protected routes verified on a loopback Uvicorn worker.
  Health returned 200 with models ready and overall degraded. Analytics
  returned 200. Each prediction POST returned 200 for the operator with a
  result equal to the independently loaded registry, 401 without a key and
  403 for the reviewer. The demo churn request also passed.
- [Notebook](../notebooks/02_ML_Models.ipynb) ran all four code cells without
  refitting. The [export](../notebooks/02_ML_Models.py) ran successfully.
  Six embedded images matched the [saved PNGs](ml_charts/) byte for byte.
  See [metrics](ml_metrics.json) and [interpretation](ml.md).

## Phase 1 · 2027-01-01 UTC

Branch `feat/1-data` from `2e40d7f`, same Linux Python 3.11.18 environments
and PostgreSQL 16.15 as Phase 0. [PR #1](https://github.com/savan470/Enterprise_AI_Platform/pull/1)
integrated the foundation. GitHub reported zero checks and statuses on
that PR. Its two local suites each passed 20 before merge.

| Command | Passed | Failed | Skipped | Warnings |
|---|---:|---:|---:|---:|
| `python -m pytest -q tests/phase0` | 20 | 0 | 0 | 1 |
| `python -m pytest -q tests/phase1` | 20 | 0 | 0 | 1 |
| `python -m pytest -q` | 40 | 0 | 0 | 1 |
| `python -m pytest -q --cov=app --cov-report=term-missing` | 40 | 0 | 0 | 1 |

Coverage measured 631/637 app statements (99%). Both registered protected
routes are covered. The same Starlette warning persists. The isolated
database fixture verified repeat ingestion and rollback after a foreign
key failure. Source fixtures verified invalid numeric values, conflicting
keys, orphan joins, HTTP errors, timeout, stale cache and offline behavior.

Independent PostgreSQL checks after public import found 397,880 sales,
GBP 8,911,407.90 gross, zero nonpositive prices, 11,416 customers, 1,470
employees, 24,275 tickets and one new version-zero demo CRM row. Customer
and ticket counts include one synthetic demo record each. The live operator
response returned 11,415 customers and 24,274 tickets. Checked all three
filters, byte equality of returned PNGs, missing-key 401, reviewer 403 and
health 200 through one local Uvicorn worker. It exited after verification.

The notebook passed nbformat validation with three executed code cells and
five PNG outputs. The development-window groupby took 9.11 ± 1.09 ms per
loop in this execution (three runs of five loops). [Recorded analysis](eda.md)
and [source metadata](sources.json) contain no raw rows.

## Phase 0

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
