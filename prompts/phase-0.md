# Codex assignment 0 — foundation

Implement only phase 0 of the Yoho customer intelligence MVP. Do not implement future phases. Read AGENTS.md and all docs/00 through docs/14 in numerical order, including the relevant contracts, before editing. Read docs/CORPUS.md and docs/DEMO.md for fixtures and integration. Inspect git status, existing files, migrations and tests. Confirm prerequisites from the handoff. Reuse prior code. Preserve unrelated work.

From the integrated base create or resume feat/0-foundation. Use Python 3.11, one FastAPI worker, PostgreSQL, local Qdrant and the approved stack only. Keep secrets in ignored .env, enforce x-api-key and limits, never bypass review, never fake data provenance, model runs or scores. Use the phase-specific design in docs 02–09. Document any technical blocker and necessary change in 11 before implementing it.

## Phase 0 · Bootstrap a protected local service

Day 1, elapsed 00:00–01:30 (90 minutes). Requires clean Git base and Python 3.11.

**Files and outputs** — app/main.py app/config.py app/api/health.py app/db/ migrations/001.sql app/security/ compose.yaml .env.example .gitignore requirements.txt README.md. Add tests/phase0/ and reuse shared helpers.

**API** — GET /health.

- [ ] R01 · P0 · 45 min — Python environment and Git deliverables. Set up .env template, ignore rules, feature workflow and locked requirements. Verify — Clean install, no secrets tracked, PR log started.
- [ ] R02 · P0 · 45 min — FastAPI status and persistence. Migrate tables, expose protected health, auth, limits and audit. Verify — Fresh DB ready, unauthorized and throttled requests rejected.

Create scripts/migrate.py. Install both environments using doc 03. Start model cache downloads with pinned revisions. Probe the configured model with synthetic input only if credential and budget permit. Define shared request IDs, redaction and API error models now. Record one real PR or its pending state at every handoff.

**Test cases** — missing key, unavailable DB, repeat migration, 429. Run against isolated fixtures and include at least one success case per route.

```bash
docker compose up -d db && python -m scripts.migrate
python -m pytest -q tests/phase0
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. Use one worker and a single initial migration. Start model downloads now.

Use the active application environment from doc 03. Run setup or service prerequisites before the listed commands. For background jobs record PID, log and completion check. If a command fails, diagnose, fix within scope and rerun. Run remaining checks independently. Update docs/10_PROGRESS.md, 11_DECISIONS.md, 12_KNOWN_ISSUES.md, 13_HANDOFF.md and 14_REQUIREMENT_TRACEABILITY.md with actual evidence, limitations and next step. Review git diff and stage only intended files. Commit as "feat(foundation): bootstrap a protected local service". Prepare a PR summary including tests, gaps and linked IDs. Push and open a PR only with existing authorization. Never claim an uncreated PR. Return the commit, test outcomes, remaining risks and handoff. Stop here.
