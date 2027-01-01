# Codex assignment 4 — documents

Implement only phase 4 of the Yoho customer intelligence MVP. Do not implement future phases. Read AGENTS.md and all docs/00 through docs/14 in numerical order, including the relevant contracts, before editing. Read docs/CORPUS.md and docs/DEMO.md for fixtures and integration. Inspect git status, existing files, migrations and tests. Confirm prerequisites from the handoff. Reuse prior code. Preserve unrelated work.

From the integrated base create or resume feat/4-documents. Use Python 3.11, one FastAPI worker, PostgreSQL, local Qdrant and the approved stack only. Keep secrets in ignored .env, enforce x-api-key and limits, never bypass review, never fake data provenance, model runs or scores. Use the phase-specific design in docs 02–09. Document any technical blocker and necessary change in 11 before implementing it.

## Phase 4 · Extract grounded fields from evaluation text

Day 1, elapsed 09:30–11:00 (90 minutes). Requires 0 auth, DB and Gemini access.

**Files and outputs** — app/llm/ app/api/document.py reports/transformer.md. Add tests/phase4/ and reuse shared helpers.

**API** — POST /analyze/document.

- [ ] R15 · P0 · 65 min — Structured PDF/text LLM analysis. Shared metered client, few-shot prompt and Pydantic. Verify — Valid attributes, score, strengths, gaps, reasons and evidence.
- [ ] R16 · P1 · 25 min — Prompt controls and Transformer brief. Document attention, limits and hallucinations. Verify — Settings captured and invalid JSON rejected.

Implement shared redaction, usage reservation, retry and provider interfaces now for this endpoint. Use docs 08 scoring and evidence policy. Expose no private reasoning. Check the structured response and schema repair against fixtures.

**Test cases** — malformed JSON, unsupported claim, injection, oversize PDF, quota. Run against isolated fixtures and include at least one success case per route.

```bash
python -m pytest -q tests/phase4 -k document
python -m pytest -q tests/phase4
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. One schema, two tiny examples and text-layer PDFs only. No OCR.

Use the active application environment from doc 03. Run setup or service prerequisites before the listed commands. For background jobs record PID, log and completion check. If a command fails, diagnose, fix within scope and rerun. Run remaining checks independently. Update docs/10_PROGRESS.md, 11_DECISIONS.md, 12_KNOWN_ISSUES.md, 13_HANDOFF.md and 14_REQUIREMENT_TRACEABILITY.md with actual evidence, limitations and next step. Review git diff and stage only intended files. Commit as "feat(documents): extract grounded fields from evaluation text". Prepare a PR summary including tests, gaps and linked IDs. Push and open a PR only with existing authorization. Never claim an uncreated PR. Return the commit, test outcomes, remaining risks and handoff. Stop here.
