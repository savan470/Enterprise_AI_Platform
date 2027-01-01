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
