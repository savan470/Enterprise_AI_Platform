# Decision log

|ID|Decision|Reason and consequence|
|---|---|---|
|D01|Single process and embedded Qdrant|Low startup overhead. No horizontal scaling or separate index writer.|
|D02|Separate Telco and retail keys|Avoid invented relationships. Demo joins are explicitly synthetic.|
|D03|Custom ReAct with typed actions|One durable pause and no extra graph dependency. Application owns retries and recovery.|
|D04|Local embeddings and Gemini generation|Keep corpus indexing local. Only sanitized excerpts leave the host.|
|D05|Separate CPU and RAGAS locks|Verified imports after PyArrow correction. Evaluation reads JSONL across environments.|
|D06|Sentence-buffered streaming|Citation and PII checks add initial latency. Raw provider tokens stay private.|
|D07|Skill evidence scoring and mock actions|No hiring decision or actual mail delivery.|
|D08|Two local API keys|Demonstrates reviewer separation without enterprise identity management.|

Append UTC date, blocker, options, chosen change, impacted contracts, rollback and proof before deviating.

## Phase 0 · 2027-01-01 UTC

D01–D08, the stack, both locks and contracts 05–06 remain unchanged. The host
has Docker Desktop as its only WSL distribution. Run Linux CPython 3.11 in a
local container with separate volumes for the two environments. Native Linux
can use the same commands directly. Windows reserves ports 55416–55515
(`netsh interface ipv4 show excludedportrange protocol=tcp`), so Compose
publishes PostgreSQL on loopback 15432. Container clients use db:5432.
No data migration or API change is needed to switch client hosts.

Use a privileged connection only for setup and isolated database tests.
Give the runtime login read access to the migration ledger and insert/select
on audit. Grant further access only when a later phase needs it. Missing
optional capabilities keep health degraded. Model cache files alone do
not establish readiness. See [verification](10_PROGRESS.md).

## Phase 1 · 2027-01-01 UTC

D01–D08, the approved stack, schema and API remain unchanged. Both UCI
transfers were very slow. The official ZIP local header identifies a stored
23,715,344-byte workbook with CRC32 2434563813. A public workbook at a
fixed [Git revision](https://github.com/mrinmaisharma/Online-Retail-Dataset/tree/86f29b80be8887d6af5c5b603864e7cf2fe3caf0)
matches that size and CRC. Use this mirror with a pinned SHA-256 and record
both locations. A complete direct UCI transfer can replace it after comparing
the workbook digest. No schema or data migration is needed. Keep all four
snapshots local, including the HR mirror with unspecified licensing.

Use the setup connection for the offline transactional load. The runtime
reads only aggregate files after checking DB readiness. No additional SQL
grants. The isolated demo records are excluded from population metrics and
split IDs. Keep the raw Bitext candidates for Phase 3 grouping.

The first database check found four positive prices stored as zero at the
approved two-decimal scale. Round half up in decimal before filtering,
quarantine the four rows, and reconcile in integer pence. No change to
numeric(12,2). Reimport preserved GBP 8,911,407.90 and left zero nonpositive
sales. See [the regression](../tests/phase1/test_ingest.py).

## Phase 2 · 2027-01-01 UTC

D01–D08, both dependency locks, schema, permissions and contract v1 remain
unchanged. No migration. The offline loader requires the Phase 1 seed-42
fingerprints. Split identifiers and customer-specific records stay in ignored
storage. Only aggregate comparisons and figures are tracked.

- Pick the highest mean stratified development F1 at 0.50 and lowest mean
  expanding-fold MAE. Refitting uses the complete development partition.
  Record choices before holdout scoring. The later November MAE advantage of
  Lasso does not change the selected Ridge pipeline.
- Build country and recency from the last known transaction before each
  cutoff. Count distinct invoices within 90 days and include inactive customers.
  Compute gross in pence, convert to pounds and floor model forecasts at zero
  consistently in validation, evaluation and inference. Serve November 2011
  only because the fitted regressor has already seen May–October targets.
- For log-scaled RFM use the largest normalized inertia gap, then the best
  silhouette within 0.05 of that gap on a common sample. Four clusters won
  that rule. Two clusters scored higher on silhouette alone.
- Serve only trusted versioned bundles with the fitted transform, estimator
  and feature-only rows. The app loads at startup and serializes inference.
  The registry checks hashes, versions, ordered schemas and label maps.
  Promote by atomic manifest replacement after verification. To roll back,
  verify a trusted prior version, restore its manifest atomically and restart.
  See [measured evidence](../reports/ml.md).

Phase 2 closed the Phase 1 UCI provenance check. The complete workbook
from the official archive has the same SHA-256 as the pinned mirror.
Preserve the original receipt, canonical records, splits and fitted
version. No download replacement, regeneration or retraining is needed.

## Phase 3 · 2027-01-01 UTC

The stack, schema and HTTP contract are unchanged. No migration or provider
access is needed. The shared bounded JSON reader retains the Phase 2 body
limit. The ticket route allows 48 KiB to accommodate JSON escapes for 4,000
Unicode characters and validates the original text without shifting offsets.
Keep task-specific readiness and load the selected models once per worker.

- R11 uses the four approved Bitext columns and checks the Phase 1 candidate
  roster and content hash. Only instruction text is modeled. Use exact and
  one-token edit components on normalized templates of six or more words
  (exact matches at any length). Remove complete conflicting components.
  Keep one lowest-hash example per group and select 1,200 groups by category.
  Freeze the first five-way held-out split and three development folds.
  Priority, sentiment and entity extraction have no labels. Return explicit
  rule names, half-open spans and masked people. Keep raw inputs out of audit.
- R12 uses small local skip-gram and GloVe objectives in the pinned Torch
  environment, with a shared fold, vocabulary and logistic evaluation.
  No new embedding dependency or external vectors.
- R13 follows the approved sparse-to-dense minibatch design. Save the last
  epoch state and vectorizer per fold. The final fit uses all development data.
- R14 keeps seed 42, the one-epoch budget, batch eight, AdamW at 2e-5 and
  length 96. The initial first-fold macro-F1 was 0.1054. Try one additional
  schedule with constant rate and inverse training-fold frequency weighting.
  Compare the same three grouped folds before scoring the better transformer
  configuration. Only mean development macro-F1 controls deployment.
  Preserve the full logistic grid. Store the choice before holdout scoring.

## Phase 4 · Document analysis

The owner permanently limits this workstation to the Ryzen 7 5800HS
(8 cores, 16 threads), 15.4 GiB host RAM, 7.46 GiB container and locked
CPU-only Torch. No CUDA, ROCm, DirectML, new dependencies, paid usage,
billing changes or automatic model switching. Use local embeddings and
retrieval in future phases. Keep external calls minimal and synthetic or
sanitized. Preserve Phase 3 artifacts and the partial R14 status.

The owner confirmed that the configured project's AI Studio tier is Free
without linked billing or paid credits. Google lists free standard text
input and output for the selected model. A single SDK structured probe
passed. This supersedes the planned paid allowance and two-call probe.
Do not run streaming experiments in Phase 4. Block generation unless
the free-only configuration, explicit confirmation and zero prices agree.
Recheck the tier after any key, project or model change.

The runtime role lacked access to the existing usage ledger. Without it
the service cannot reserve or reconcile tokens. Migration 002 adds only
the required ledger privileges, request/attempt uniqueness and a request
lookup path. No changes to the previous migration, audit rights, stack or
response contract. Use a short transaction per reservation or settlement.
No DB lock crosses a network call. Keep uncertain reservations charged
against the request token cap. Zero USD still requires accounting.

Feedback uses the existing evaluation kind. Normalize case and controlled
aliases before counting unique skills. Recompute the percentage with
half-up integer rounding and render a coverage-only reason locally.
Unsupported claims and protected traits must never influence scoring.
No automated employment recommendation.

The owner authorized one pre-merge full-schema document verification.
It passed without repair. Keep the stack, prices and contract unchanged.

## Phase 5 · Knowledge

The runtime role could not read or write the approved document and chat
tables. Migration 003 grants scoped record access and no deletion or
business writes. Keep the existing contract and locked stack. One worker
owns the embedded index, with a filesystem lock and immutable generations.
Publish the verified generation by replacing the active manifest. Restore
the last good generation or rebuild via HTTP from canonical sources.

Use the existing Gemini gate and usage ledger. Do not send history or
HyDE text as evidence. Quote and check supplied source spans before SSE
release. Capture contexts for offline export inside the same chat process
without exposing private diagnostic fields on the wire. No RAGAS here.

Calibrate on ten separate development probes, then freeze the threshold,
prompt, model, index and golden CSV for export. Use positive logits above
0 plus lexical support for hybrid evidence. Reranking adds latency but
supports rejection. Keep HyDE off by default. The owner authorized the
20-case free-tier export subject to quota. Preserve its local checkpoint
and commit aggregate verification only. Refresh memory extractively
every fourth completed turn to avoid extra generation and keep the six
most recent messages separate. No stack, lock or API changes.

## Phase 6 · Operations

Keep the custom ReAct design, locked CPU stack, zero-dollar cap and
existing routes and tables. The runtime lacks access to operations
records. Forward migration 004 grants scoped access, leaving proposal
identity, contents and digest immutable after insert. Only the reviewer
transaction may change mock business data. The model has no write
executor. A run lock serializes budget reservations across requests.
Use a JSON string for the structured final report to retain the wire
type. Expose usage and approval status on run reads as requested.
Use the same local vector client with a separate seven-day collection.
Exercise approvals on isolated copies of demo records to preserve the
existing database and freeze. Keep R14 partial.

## Phase 7 · Dashboard

Keep the fifteen protected route contracts, CPU stack and locks unchanged.
Only the shell and shipped frontend resources are public. An unauthenticated
shell is necessary to enter credentials. Use the authorized role-specific
analytics or queue response after health verification. Each tab holds a
key in memory only. No role endpoint or schema migration is required.
The summary endpoint omits transaction counts and health omits a separate
NLP field. Show only returned data. Use local Bootstrap and Inter with
licenses. Verify review and ingestion on disposable data and vector storage.

Use Playwright 1.56.0 as a host-only test tool with installed Chrome.
The existing container publishes no ports. A loopback relay through
Docker allows same-origin access without replacing the container.
Browser workers use temporary PostgreSQL databases, an isolated index
copy and disposable application keys. One live chat verifies streaming.
Use deterministic provider fixtures for routine PDF and planner checks.
No new production dependencies or changes to model benchmarks.
