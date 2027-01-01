# Codex assignment 3 — tickets

Implement only phase 3 of the Yoho customer intelligence MVP. Do not implement future phases. Read AGENTS.md and all docs/00 through docs/14 in numerical order, including the relevant contracts, before editing. Read docs/CORPUS.md and docs/DEMO.md for fixtures and integration. Inspect git status, existing files, migrations and tests. Confirm prerequisites from the handoff. Reuse prior code. Preserve unrelated work.

From the integrated base create or resume feat/3-tickets. Use Python 3.11, one FastAPI worker, PostgreSQL, local Qdrant and the approved stack only. Keep secrets in ignored .env, enforce x-api-key and limits, never bypass review, never fake data provenance, model runs or scores. Use the phase-specific design in docs 02–09. Document any technical blocker and necessary change in 11 before implementing it.

## Phase 3 · Train and compare ticket models

Day 1, elapsed 06:30–09:30 (180 minutes). Requires 1 frozen ticket groups and 0 model cache.

**Files and outputs** — app/nlp/ scripts/train_tickets.py app/api/ticket.py artifacts/nlp/ reports/tickets.md. Add tests/phase3/ and reuse shared helpers.

**API** — POST /predict/ticket.

- [ ] R11 · P0 · 40 min — Ticket category, priority, sentiment, intent and entities. Baseline and disclosed auxiliary rules. Verify — All fields plus names, dates and amounts checked.
- [ ] R12 · P2 · 15 min — Word2Vec and GloVe exploration. Compare mean-vector approaches and OOV handling in report. Verify — Record measured pilot or mark conceptual only.
- [ ] R13 · P1 · 40 min — Custom PyTorch training. Dataset, DataLoader, MLP, Adam and checkpoint. Verify — Reloaded weights reproduce class IDs.
- [ ] R14 · P1 · 85 min — Fine-tuned DistilBERT, CV and benchmark. Train with Trainer and compare identical splits. Verify — Report fold scores and whether test macro-F1 beats baseline.

Start the long job early and redirect its output to an ignored training log. Verify baseline independently. Recheck completion at phase 8. A smoke batch cannot count as fine-tuning or cross-validation.

**Test cases** — entity spans, conflicting cues, padding, fold overlap, checkpoint parity. Run against isolated fixtures and include at least one success case per route.

```bash
python -m scripts.train_tickets --seed 42 --folds 3
python -m pytest -q tests/phase3
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. Launch baseline first. Keep it live while neural jobs run. One real fine-tune plus holdout is partial if CV cannot finish.

Use the active application environment from doc 03. Run setup or service prerequisites before the listed commands. For background jobs record PID, log and completion check. If a command fails, diagnose, fix within scope and rerun. Run remaining checks independently. Update docs/10_PROGRESS.md, 11_DECISIONS.md, 12_KNOWN_ISSUES.md, 13_HANDOFF.md and 14_REQUIREMENT_TRACEABILITY.md with actual evidence, limitations and next step. Review git diff and stage only intended files. Commit as "feat(tickets): train and compare ticket models". Prepare a PR summary including tests, gaps and linked IDs. Push and open a PR only with existing authorization. Never claim an uncreated PR. Return the commit, test outcomes, remaining risks and handoff. Stop here.
