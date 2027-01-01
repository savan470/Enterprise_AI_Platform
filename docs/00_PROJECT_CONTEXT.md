# Yoho | Two-day build guide

One operator should be able to inspect customer risk, triage a ticket, check an internal policy and authorize a mock CRM change in one browser. Use a local single-user demo with separate operator and reviewer credentials. A training job is never part of an HTTP request.

1. Extract at the repository root. Merge instructions manually if AGENTS.md already exists. Commit this planning baseline before feature work. No application exists in this package.
2. Start a fresh Codex task with prompts/phase-0.md. Use the next numbered prompt only after the preceding changes are on the working base. Read the handoff after each run.
3. Docs 01 and 14 define coverage. Docs 02–06 and 08 define interfaces. Doc 07 is the time budget. Doc 09 defines proof. Docs 10–13 are the live log. See DEMO.md, CORPUS.md and golden.csv here.
4. At hour 18 freeze backend scope. Preserve six hours for UI and verification. Cut advanced experiments first. Mark every cut. A working baseline never earns credit for a missing benchmark.

## Proposed repository map

| Path | Responsibility |
|---|---|
| app/main.py, app/config.py | app factory, lifespan resources, settings |
| app/api/ | thin typed routes, dependencies and shared SSE writer |
| app/db/ and migrations/ | parameterized repositories, numbered SQL |
| app/security/ | auth, budgets, redaction and audit |
| app/data/ | adapters, cleaning and analytics |
| app/ml/ and app/nlp/ | shared transforms, artifact loaders, neural architecture |
| app/llm/ | Gemini adapter, validation and usage |
| app/rag/ | parsers, local index, ranking and conversation memory |
| app/agent/ | state machine, tool registry and approval service |
| frontend/ | index.html, app.js, styles.css and local Bootstrap |
| data/{raw,processed,corpus}/ | ignored snapshots, canonical tables and generated sources |
| scripts/ and notebooks/ | offline entry points and exploration |
| artifacts/ and reports/ | ignored weights and indexes, sanitized metrics and charts |
| tests/ | fixtures, route, integration and safety tests |
| docs/ and prompts/ | contracts, decisions, evidence and assignments |
| compose.yaml, .env.example, requirements.txt, .gitignore, README.md | local database, settings, pins, exclusions and runbook |
