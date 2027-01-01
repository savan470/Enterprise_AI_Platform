# Codex assignment 7 — dashboard

Implement only phase 7 of the Yoho customer intelligence MVP. Do not implement future phases. Read AGENTS.md and all docs/00 through docs/14 in numerical order, including the relevant contracts, before editing. Read docs/CORPUS.md and docs/DEMO.md for fixtures and integration. Inspect git status, existing files, migrations and tests. Confirm prerequisites from the handoff. Reuse prior code. Preserve unrelated work.

From the integrated base create or resume feat/7-dashboard. Use Python 3.11, one FastAPI worker, PostgreSQL, local Qdrant and the approved stack only. Keep secrets in ignored .env, enforce x-api-key and limits, never bypass review, never fake data provenance, model runs or scores. Use the phase-specific design in docs 02–09. Document any technical blocker and necessary change in 11 before implementing it.

## Phase 7 · Connect a unified browser to actual services

Day 2, elapsed 06:00–08:30 (150 minutes). Requires 0–6 route contracts.

**Files and outputs** — frontend/index.html frontend/app.js frontend/styles.css frontend/vendor/ app/main.py reports/walkthrough.md. Add tests/phase7/ and reuse shared helpers.

**API** — GET / static shell and all existing APIs.

- [ ] R27 · P0 · 100 min — Unified chat, search, reasoning steps and approval UI. Connect tabs to APIs and reviewer queue. Verify — Citations, public step summaries and decisions visible.
- [ ] R28 · P1 · 50 min — End-to-end operational integration. Link analytics, models and analysis to workflow. Verify — One browser walkthrough and failure recovery recorded.

Build a responsive overview with KPI counts and five charts. Add prediction forms with separate retail and Telco selectors or ID fields, ticket input, PDF/text analysis, search, session chat and a run timeline. Use a second reviewer tab with fresh credentials. Show loading, empty, degraded, rejected and expired states. Disable repeat approvals. Test in a browser against the running service.

**Test cases** — missing key, streamed fragments, reload history, separate reviewer, disabled repeat click. Run against isolated fixtures and include at least one success case per route.

```bash
python -m pytest -q tests/phase7
python -m pytest -q tests/phase7
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. Use Bootstrap tabs and tables. Cut styling first. No hard-coded responses.

Use the active application environment from doc 03. Run setup or service prerequisites before the listed commands. For background jobs record PID, log and completion check. If a command fails, diagnose, fix within scope and rerun. Run remaining checks independently. Update docs/10_PROGRESS.md, 11_DECISIONS.md, 12_KNOWN_ISSUES.md, 13_HANDOFF.md and 14_REQUIREMENT_TRACEABILITY.md with actual evidence, limitations and next step. Review git diff and stage only intended files. Commit as "feat(dashboard): connect a unified browser to actual services". Prepare a PR summary including tests, gaps and linked IDs. Push and open a PR only with existing authorization. Never claim an uncreated PR. Return the commit, test outcomes, remaining risks and handoff. Stop here.
