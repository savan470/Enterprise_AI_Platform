# Codex assignment 8 — release

Implement only phase 8 of the Yoho customer intelligence MVP. Do not implement future phases. Read AGENTS.md and all docs/00 through docs/14 in numerical order, including the relevant contracts, before editing. Read docs/CORPUS.md and docs/DEMO.md for fixtures and integration. Inspect git status, existing files, migrations and tests. Confirm prerequisites from the handoff. Reuse prior code. Preserve unrelated work.

From the integrated base create or resume feat/8-release. Use Python 3.11, one FastAPI worker, PostgreSQL, local Qdrant and the approved stack only. Keep secrets in ignored .env, enforce x-api-key and limits, never bypass review, never fake data provenance, model runs or scores. Use the phase-specific design in docs 02–09. Document any technical blocker and necessary change in 11 before implementing it.

## Phase 8 · Collect measured evidence and rehearse

Day 2, elapsed 08:30–12:00 (210 minutes). Requires integrated build and frozen answers.

**Files and outputs** — scripts/evaluate.py tests/phase8/ reports/ragas.md reports/release.md README.md docs/. Add tests/phase8/ and reuse shared helpers.

**API** — verify every protected route.

- [ ] R29 · P1 · 55 min — RAGAS on 20–30 questions. Evaluate fixed 20 with per-case scores. Verify — All 20 valid and mean faithfulness strictly above 0.85 for pass.
- [ ] R30 · P0 · 65 min — Automated protected endpoint tests. Run route, security and regression matrix. Verify — Every protected route tested and suite green.
- [ ] R31 · P0 · 30 min — GitHub feature branches, PRs and README. Verify actual history and reproduction steps. Verify — Real PR references, example env, reports and setup reviewed.
- [ ] R32 · P0 · 60 min — Live demonstration and debug reserve. Rehearse happy path and failure cases. Verify — Clean restart and live walkthrough recorded.

Read docs/DEMO.md. Check outstanding training and answer export jobs first. Run the judge in the isolated environment. Preserve unscored rows. Verify the README on a clean clone, reconcile every ID and rehearse the seven-minute demo.

**Test cases** — fresh installation, route matrix, quota, cross-owner access, demo replay. Run against isolated fixtures and include at least one success case per route.

```bash
.eval/bin/python -m scripts.evaluate && python -m pytest -q --cov=app --cov-report=term-missing
python -m pytest -q tests/phase8
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. Start evaluation first, reserve final hour for fixes and rehearsal. Publish incomplete counts honestly.

Use the active application environment from doc 03. Run setup or service prerequisites before the listed commands. For background jobs record PID, log and completion check. If a command fails, diagnose, fix within scope and rerun. Run remaining checks independently. Update docs/10_PROGRESS.md, 11_DECISIONS.md, 12_KNOWN_ISSUES.md, 13_HANDOFF.md and 14_REQUIREMENT_TRACEABILITY.md with actual evidence, limitations and next step. Review git diff and stage only intended files. Commit as "feat(release): collect measured evidence and rehearse". Prepare a PR summary including tests, gaps and linked IDs. Push and open a PR only with existing authorization. Never claim an uncreated PR. Return the commit, test outcomes, remaining risks and handoff. Stop here.
