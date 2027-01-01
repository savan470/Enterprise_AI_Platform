# Codex assignment 2 — models

Implement only phase 2 of the Yoho customer intelligence MVP. Do not implement future phases. Read AGENTS.md and all docs/00 through docs/14 in numerical order, including the relevant contracts, before editing. Read docs/CORPUS.md and docs/DEMO.md for fixtures and integration. Inspect git status, existing files, migrations and tests. Confirm prerequisites from the handoff. Reuse prior code. Preserve unrelated work.

From the integrated base create or resume feat/2-models. Use Python 3.11, one FastAPI worker, PostgreSQL, local Qdrant and the approved stack only. Keep secrets in ignored .env, enforce x-api-key and limits, never bypass review, never fake data provenance, model runs or scores. Use the phase-specific design in docs 02–09. Document any technical blocker and necessary change in 11 before implementing it.

## Phase 2 · Compare and serve three prediction tasks

Day 1, elapsed 03:30–06:30 (180 minutes). Requires 1 canonical tables.

**Files and outputs** — app/ml/ scripts/train_ml.py app/api/predict.py artifacts/ml/ reports/ml.md. Add tests/phase2/ and reuse shared helpers.

**API** — POST /predict/churn, /predict/revenue, /predict/segment.

- [ ] R06 · P0 · 35 min — Leakage-free Pipeline and ColumnTransformer. Freeze IDs and train-fold transforms. Verify — Split assertions and future sentinel pass.
- [ ] R07 · P1 · 40 min — Linear, Ridge and Lasso revenue comparison. Rolling validation and tuning. Verify — Three held-out MAE and RMSE entries.
- [ ] R08 · P0 · 50 min — Logistic, tree, forest and XGBoost churn. Stratified tuning and inference. Verify — Four F1, AUC and confusion matrices plus versioned prediction.
- [ ] R09 · P1 · 30 min — K-Means segmentation. Scale RFM, plot inertia and silhouette. Verify — Chosen k justified and segment reload matches.
- [ ] R10 · P0 · 25 min — Saved models and prediction routes. Publish manifest and serve all three. Verify — Three authenticated route tests and artifact parity.

Publish fold IDs, validation selection, test metrics, inertia and silhouette plots. Test all loaders in a fresh process. For reproducibility store feature order, data hash and library versions beside each model.

**Test cases** — unseen category, disjoint folds, future data sentinel, reload parity. Run against isolated fixtures and include at least one success case per route.

```bash
python -m scripts.train_ml --seed 42
python -m pytest -q tests/phase2
python -m pytest -q
```

**Done** when the listed outputs exist, checks pass and evidence is linked. Otherwise record partial status and a recovery command. Shrink grids and rows before dropping algorithms. Record exclusions.

Use the active application environment from doc 03. Run setup or service prerequisites before the listed commands. For background jobs record PID, log and completion check. If a command fails, diagnose, fix within scope and rerun. Run remaining checks independently. Update docs/10_PROGRESS.md, 11_DECISIONS.md, 12_KNOWN_ISSUES.md, 13_HANDOFF.md and 14_REQUIREMENT_TRACEABILITY.md with actual evidence, limitations and next step. Review git diff and stage only intended files. Commit as "feat(models): compare and serve three prediction tasks". Prepare a PR summary including tests, gaps and linked IDs. Push and open a PR only with existing authorization. Never claim an uncreated PR. Return the commit, test outcomes, remaining risks and handoff. Stop here.
