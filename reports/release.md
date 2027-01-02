# Verification evidence

## Phase 7 · 2027-01-02 local

[PR #7](https://github.com/savan470/Enterprise_AI_Platform/pull/7) merged
Phase 6 at `df5a0a6` after 229 passing tests and a 171-path sensitive-file
check. GitHub reported no configured checks. Phase 7 remains local.

With PostgreSQL running, use the Linux core environment from the repository
root. Each command also ran with `--tb=line` for concise failure output.

|Command|Observed result|
|---|---|
|`python -m pytest -q tests/phase7`|24 passed|
|`python -m pytest -q`|253 passed, including all 229 prior cases|
|`python -m pytest -q --cov=app --cov-report=term-missing`|253 passed, 3,533 of 3,647 statements covered (97%), 114 missed|

All three runs emitted one existing Starlette TestClient warning.
Browser evidence is separate from Python coverage.

- [Chrome verification](browser_checks.json) exercised all 15 protected
  routes on the running service with isolated data. Widths 1440, 1280,
  768 and 390 passed. Invalid credentials and a stale decision produced
  the expected 401 and 409. No unplanned network or script failures.
  One CRM version change, one rejection and zero outbox records.
- [Recovery](browser_recovery.json) verified the exact fallback, Stop,
  manual retry and reload. The user cancellation aborted one request.
- [Live chat](browser_live.json) used one free request, 823 tokens and
  USD 0.00. Citation and session restoration passed. Routine planner
  and PDF tests used provider fixtures with actual backend validation.
- See the [endpoint map and reproduction](frontend.md) and
  [illustrated walkthrough](walkthrough.md). The frozen answer and
  active manifest hashes matched. No RAGAS evaluation or training.
  R14 remains partial. Phase 8 and publication are pending authorization.

## Phase 6 · 2027-01-02 local

[PR #6](https://github.com/savan470/Enterprise_AI_Platform/pull/6) integrated
the knowledge assistant at `71130e7`. GitHub reported no configured checks
or statuses. The pre-merge regression run passed 187 and the sensitive
file check covered 154 tracked paths. The remote branch remains at
`3d0dd89`. Phase 6 is local on `feat/6-operations`.

|Verification|Actual outcome|
|---|---|
|Database|004 applied. Repeat reported schema current. Disposable DB migration and grants tests passed.|
|Local Git review|35 intended changes. Scanned 171 indexed paths and text with no configured secret or sensitive-path matches. Staged whitespace checks passed. Golden export and active index manifest hashes unchanged.|
|Live planner|One synthetic churn request, 337 input + 31 output tokens at USD 0. [Recorded result](agent_live.json).|
|Real data with fixture planner|One opt-in matrix test passed. All four trained prediction tasks, 182 retail lines, GBP 4,310.00 and a page-one policy hit. [Aggregates](agent_metrics.json).|
|HITL|4/4 sends and 3/3 CRM operations intercepted. Two approved effects, zero unauthorized and zero duplicate effects. [Method](hitl_verification.md).|
|Approval subset|14 passed, 28 deselected via `python -m pytest -q tests/phase6 -k approval`.|
|Phase 6|42 passed via `python -m pytest -q tests/phase6`.|
|Regression|229 passed via `python -m pytest -q`, including all 187 earlier tests.|
|Coverage|229 passed via `python -m pytest -q --cov=app --cov-report=term-missing`. 3,520 of 3,634 app statements covered (97%).|
|Route checks|All 15 protected method/path pairs in inventory. All four new routes exercised with success, role checks, missing/wrong credentials and dependency failure. Agent API statement coverage 98%.|

No failures or skips in final runs. One existing Starlette TestClient
deprecation warning per run. Used `--tb=line` with scripted providers.
The real-model evidence test is opt-in. [Reproduction](../README.md#phase-6--business-operations).
The live multi-step approval flow remains unverified with Gemini.
R14 remains partial. Phase 7 and RAGAS have not started.

## Phase 5 · 2027-01-02 local

[PR #5](https://github.com/savan470/Enterprise_AI_Platform/pull/5) merged
Phase 4 at `44aadfb` after 153 passing tests, a clean 135-path sensitive
file check and [one live PDF verification](document_analysis.md).
GitHub showed a clean merge and no configured checks or statuses.
The Phase 5 changes remain local on `feat/5-knowledge`.

|Check|Result|
|---|---|
|Migration and storage|003 applied. Second run current. All 50 generated documents reproduced byte-for-byte. Qdrant reopened with 85 active chunks and matching BM25 IDs.|
|Git review|40 intended files changed. Scanned 154 indexed paths and contents for configured secrets, key patterns and private artifacts. No matches. Staged whitespace check passed.|
|Local retrieval|20/20 expected sources and pages at rank one for BM25, fusion and reranking. Vector 19/20. All four had 20/20 at four. [Metrics](retrieval_metrics.json).|
|Live chat and restart|20/20 first citations, exact supported sentences and original contexts verified. Zero-token refusal for the unknown question. Restored 40 messages. 20 allowed audits and 7,195 reconciled tokens, USD 0. [Results](knowledge_verification.json).|
|Phase 5|34 passed with `python -m pytest -q tests/phase5`.|
|Regression|187 passed with `python -m pytest -q`, including all 153 earlier tests.|
|Coverage|187 passed with `python -m pytest -q --cov=app --cov-report=term-missing`. 2,848 of 2,928 app statements covered (97%).|

All three runs used `--tb=line` and mocked Gemini. No failures or skips.
One existing Starlette TestClient warning per suite. Logs remain local
as `knowledge-phase5.log`, `knowledge-all.log` and `knowledge-coverage.log`.
See [design, evidence and limits](retrieval.md). No Phase 6 work or RAGAS.

## Phase 4 · 2027-01-01 UTC

Local `feat/4-documents` began at [PR #4](https://github.com/savan470/Enterprise_AI_Platform/pull/4)
merge `047a602`. The owner accepted 93.33% DistilBERT accuracy for
integration. R14 remains partial and Phase 3 artifacts are unchanged.

|Verification|Outcome|
|---|---|
|Before integration|97 passed. Phase 3 remote branch preserved at f1cc614.|
|Database|Migration 002 applied then schema current. Disposable databases checked concurrency, reservations, reconciliation and restricted grants.|
|Live SDK only|One catalog lookup and one small structured generation with no retries, 27 prompt and 21 output tokens. Verified exact fields and quote. USD 0 at the confirmed free rate.|
|Endpoint with simulated Gemini|Four synthetic documents produced 100, 75, 0 and 100. An instruction override gave 422. No generation during automated tests.|
|Phase 4|56 passed with `python -m pytest -q tests/phase4`.|
|Regression|153 passed with `python -m pytest -q`, zero failed or skipped.|
|Coverage|153 passed using `python -m pytest -q --cov=app --cov-report=term-missing`. 2,087 of 2,111 app statements covered (99%). PDF subprocess exercised via HTTP fixtures, outside the parent coverage process.|
|Route checks|Seven of seven protected routes exercised in the suite. The new document route covered 66 of 67 statements.|

Runs used `--tb=line` to limit failure output. Ignored local logs are
`documents-phase4.log`, `documents-all.log` and `documents-coverage.log`.
The existing Starlette TestClient deprecation remains. A subsequent real
Gemini endpoint check passed on the synthetic partial PDF, score 75,
503 actual tokens and USD 0 with one sanitized audit record. See [document results](document_analysis.md),
[technical brief](transformer.md) and [limitations](../docs/12_KNOWN_ISSUES.md).

## Phase 3 · 2027-01-01 UTC

Branch `feat/3-tickets` from [PR #3](https://github.com/savan470/Enterprise_AI_Platform/pull/3)
merge `f04b389`. The previous feature branch is preserved. No Phase 3 publication.

|Check|Observed result|
|---|---|
|Phase 3 tests|25 passed, no failures or skips|
|Full regression suite|97 passed, no failures or skips|
|Coverage rerun|97 passed, 1,742 of 1,752 app statements covered (99%). Ticket route 22 of 22.|
|Route checks|Six of six protected routes exercised. One loopback Uvicorn worker (PID 2772) exited after testing with the migrated PostgreSQL database.|
|Serialization|A separate process reproduced the logistic category and intent predictions, PyTorch class IDs and the selected fine-tuned transformer class IDs. Active model version `tickets-215da96b6aae`.|
|Comparative gate|**Miss**. Weighted DistilBERT scored 0.9321 vs 0.9929 held-out category macro-F1 for TF-IDF. Delta −0.0608.|
|Notebook|All seven code cells executed. All seven embedded figures matched the generated PNGs byte for byte. The exported Python script ran successfully.|

The live health, analytics, churn, segment and revenue calls returned 200.
Three operator ticket predictions returned 200 and matched the independent
local service. Missing credentials gave 401, reviewer access gave 403,
empty and 4,001-character requests gave 422 with matching request IDs.
Separate fixture tests cover invalid keys, 413, 415, 429, 503, audit
redaction and a damaged artifact. No generation provider was contacted.

The supplied refund example produced an incorrect ORDER / change_order.
The name was masked and the name, amount and date boundaries were correct.
Priority was urgent and sentiment neutral. A shorter independent refund
example yielded REFUND / get_refund. See the [comparison](tickets.md),
[metrics](ticket_metrics.json) and [known issues](../docs/12_KNOWN_ISSUES.md).
The existing Starlette deprecation and local kernel TCP warnings remain.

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
