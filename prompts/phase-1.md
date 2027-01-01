# Codex assignment 1 — data

Implement only phase 1 of the Yoho customer intelligence MVP. Do not implement future phases. Read AGENTS.md and all docs/00 through docs/14 in numerical order, including the relevant contracts, before editing. Read docs/CORPUS.md and docs/DEMO.md for fixtures and integration. Inspect git status, existing files, migrations and tests. Confirm prerequisites from the handoff. Reuse prior code. Preserve unrelated work.

From the integrated base create or resume feat/1-data. Use Python 3.11, one FastAPI worker, PostgreSQL, local Qdrant and the approved stack only. Keep secrets in ignored .env, enforce x-api-key and limits, never bypass review, never fake data provenance, model runs or scores. Use the phase-specific design in docs 02–09. Document any technical blocker and necessary change in 11 before implementing it.

## Phase 1 · Prepare reproducible snapshots and exploration

Day 1, elapsed 01:30–03:30 (120 minutes). Requires 0 and source access.

**Files and outputs** — app/data/ scripts/prepare.py notebooks/eda.ipynb notebooks/eda.py reports/eda.md reports/charts/ app/api/analytics.py. Add tests/phase1/ and reuse shared helpers.

**API** — GET /analytics.

- [ ] R03 · P0 · 40 min — OOP CSV Excel JSON and REST enrichment. Load four tables and cache dated API response. Verify — Format fixtures pass, timeout and HTTP failure recorded.
- [ ] R04 · P0 · 35 min — Missing values, types, duplicates, joins and numerical summaries. Quarantine invalid keys and reconcile joins. Verify — Inner, left and outer counts plus sums match fixture.
- [ ] R05 · P1 · 45 min — Labelled EDA charts, report and notebook export. Render five figures and export notebook. Verify — Five readable PNGs, executed notebook, .py and summary exist.

Use the five-step scripts.prepare specification in doc 04. Execute the notebook before exporting. Include chart_png_base64 for the browser, avoiding new unprotected static report paths. Seed an isolated demo customer with predictors and CRM record.

**Test cases** — bad numeric, duplicate IDs, orphan joins, timeout and 500. Run against isolated fixtures and include at least one success case per route.

```bash
python -m scripts.prepare --seed 42 && jupyter nbconvert --to python notebooks/eda.ipynb
python -m pytest -q tests/phase1
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. Use cached inputs or flagged deterministic fixtures. Keep all formats and chart types.

Use the active application environment from doc 03. Run setup or service prerequisites before the listed commands. For background jobs record PID, log and completion check. If a command fails, diagnose, fix within scope and rerun. Run remaining checks independently. Update docs/10_PROGRESS.md, 11_DECISIONS.md, 12_KNOWN_ISSUES.md, 13_HANDOFF.md and 14_REQUIREMENT_TRACEABILITY.md with actual evidence, limitations and next step. Review git diff and stage only intended files. Commit as "feat(data): prepare reproducible snapshots and exploration". Prepare a PR summary including tests, gaps and linked IDs. Push and open a PR only with existing authorization. Never claim an uncreated PR. Return the commit, test outcomes, remaining risks and handoff. Stop here.
