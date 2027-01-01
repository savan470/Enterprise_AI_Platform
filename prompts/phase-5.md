# Codex assignment 5 — knowledge

Implement only phase 5 of the Yoho customer intelligence MVP. Do not implement future phases. Read AGENTS.md and all docs/00 through docs/14 in numerical order, including the relevant contracts, before editing. Read docs/CORPUS.md and docs/DEMO.md for fixtures and integration. Inspect git status, existing files, migrations and tests. Confirm prerequisites from the handoff. Reuse prior code. Preserve unrelated work.

From the integrated base create or resume feat/5-knowledge. Use Python 3.11, one FastAPI worker, PostgreSQL, local Qdrant and the approved stack only. Keep secrets in ignored .env, enforce x-api-key and limits, never bypass review, never fake data provenance, model runs or scores. Use the phase-specific design in docs 02–09. Document any technical blocker and necessary change in 11 before implementing it.

## Phase 5 · Deliver indexed evidence and streaming chat

Day 1, elapsed 11:00–12:00 for corpus and indexing, then day 2, 00:00–03:00 (240 minutes). Requires 0 database, 4 shared adapter, corpus specification.

**Files and outputs** — app/rag/ app/api/knowledge.py app/api/stream.py scripts/build_corpus.py scripts/index_corpus.py scripts/export_answers.py reports/retrieval.md. Add tests/phase5/ and reuse shared helpers.

**API** — POST /documents/ingest, /search, /chat and GET /sessions/{session_id}/messages.

- [ ] R17 · P0 · 60 min — 50+ PDF Word CSV TXT files and metadata. Generate corpus, parse and index chunks. Verify — 50 unique readable sources and page round-trips.
- [ ] R18 · P0 · 40 min — Semantic search plus hybrid fusion. MiniLM, BM25 and RRF. Verify — Both lists influence ordered scored hits.
- [ ] R19 · P2 · 25 min — Rewrite, HyDE and cross-encoder. Add optional expansions and reranking. Verify — Trace stages and compare against fusion alone.
- [ ] R20 · P0 · 50 min — Async streaming and strict fallback. Validate cited sentences before release. Verify — Known and unknown probes pass over real stream.
- [ ] R21 · P1 · 35 min — Postgres chat, sliding history and summaries. Persist sessions and bounded context. Verify — Restart restores turns and summary watermark.
- [ ] R22 · P0 · 30 min — tiktoken, cost and 429 handling. Meter every provider call and export evidence. Verify — Retry and cap fixtures pass, 20 answer rows attempted.

Use docs/CORPUS.md and golden.csv. Stop the first day after corpus construction and initial indexing. scripts.index_corpus submits files via authenticated HTTP to a running server, never opens a second local Qdrant client. Start uvicorn after building sources and before indexing. Export real answers asynchronously once settings are frozen.

**Test cases** — duplicate ingest, bad citation, split SSE frame, refusal, 429, resume session. Run against isolated fixtures and include at least one success case per route.

```bash
python -m scripts.build_corpus && python -m scripts.index_corpus && python -m scripts.export_answers
python -m pytest -q tests/phase5
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. Keep dense plus BM25, RRF, persistence and citations. Disable HyDE then reranking only if blocked. Freeze and export answers now.

Use the active application environment from doc 03. Run setup or service prerequisites before the listed commands. For background jobs record PID, log and completion check. If a command fails, diagnose, fix within scope and rerun. Run remaining checks independently. Update docs/10_PROGRESS.md, 11_DECISIONS.md, 12_KNOWN_ISSUES.md, 13_HANDOFF.md and 14_REQUIREMENT_TRACEABILITY.md with actual evidence, limitations and next step. Review git diff and stage only intended files. Commit as "feat(knowledge): deliver indexed evidence and streaming chat". Prepare a PR summary including tests, gaps and linked IDs. Push and open a PR only with existing authorization. Never claim an uncreated PR. Return the commit, test outcomes, remaining risks and handoff. Stop here.
