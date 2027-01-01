# Codex assignment 6 — operations

Implement only phase 6 of the Yoho customer intelligence MVP. Do not implement future phases. Read AGENTS.md and all docs/00 through docs/14 in numerical order, including the relevant contracts, before editing. Read docs/CORPUS.md and docs/DEMO.md for fixtures and integration. Inspect git status, existing files, migrations and tests. Confirm prerequisites from the handoff. Reuse prior code. Preserve unrelated work.

From the integrated base create or resume feat/6-operations. Use Python 3.11, one FastAPI worker, PostgreSQL, local Qdrant and the approved stack only. Keep secrets in ignored .env, enforce x-api-key and limits, never bypass review, never fake data provenance, model runs or scores. Use the phase-specific design in docs 02–09. Document any technical blocker and necessary change in 11 before implementing it.

## Phase 6 · Execute bounded multi-tool runs with approval

Day 2, elapsed 03:00–06:00 (180 minutes). Requires 2–5 callable services.

**Files and outputs** — app/agent/ app/api/agent.py tests/phase6/. Add tests/phase6/ and reuse shared helpers.

**API** — POST /agent/run, /agent/approve/{action_id} and GET /agent/actions, /agent/runs/{run_id}.

- [ ] R23 · P0 · 40 min — ReAct, memory, limits and tool recovery. Persist observations and vector summaries. Verify — Recovery works, step 16 denied across resume.
- [ ] R24 · P0 · 50 min — Six or more typed tools and report. Register eight schemas listed in design. Verify — Validate arguments and exercise each tool.
- [ ] R25 · P0 · 55 min — All writes and sends need HITL. Bind pending actions and atomically execute mocks. Verify — Zero preapproval effects and one receipt per approved action.
- [ ] R26 · P0 · 35 min — PII, injection, cost and timestamped audit. Enforce shared guards on tools and streams. Verify — Adversarial fixtures blocked and sanitized ledger reconciles.

Test tool access at the executor boundary, including direct calls. Approval must commit a mock effect before resume. Include public purpose and receipt in the run report. Never expose raw model deliberation.

**Test cases** — forced send, rejection, expired approval, double submit, step 16, exhausted budget. Run against isolated fixtures and include at least one success case per route.

```bash
python -m pytest -q tests/phase6 -k approval
python -m pytest -q tests/phase6
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. One pending action per run. Keep every effect gated. Use compact report text.

Use the active application environment from doc 03. Run setup or service prerequisites before the listed commands. For background jobs record PID, log and completion check. If a command fails, diagnose, fix within scope and rerun. Run remaining checks independently. Update docs/10_PROGRESS.md, 11_DECISIONS.md, 12_KNOWN_ISSUES.md, 13_HANDOFF.md and 14_REQUIREMENT_TRACEABILITY.md with actual evidence, limitations and next step. Review git diff and stage only intended files. Commit as "feat(operations): execute bounded multi-tool runs with approval". Prepare a PR summary including tests, gaps and linked IDs. Push and open a PR only with existing authorization. Never claim an uncreated PR. Return the commit, test outcomes, remaining risks and handoff. Stop here.
