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
