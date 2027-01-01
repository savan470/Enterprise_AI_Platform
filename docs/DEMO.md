# Seven-minute assessment walkthrough

Before presenting, start PostgreSQL, migrate, load the same frozen data and artifact versions and launch python -m uvicorn app.main:app --workers 1. Confirm the index manifest, live provider budget and two API roles. Open separate operator and reviewer windows. Choose one actual Telco ID, one retail ID and a seeded CRM version. Keep secrets and logs off the shared screen.

|Time|Action|Evidence to show|
|---|---|---|
|0:00–0:40|Open health with an authorized request, then show analytics.|Source counts, five charts and a documented cleaning decision.|
|0:40–1:35|Predict churn for Telco, then revenue and segment for retail.|Point out distinct customer populations. Show comparison table and silhouette plot.|
|1:35–2:15|Submit “Name: Mira Rao. Urgent refund of INR 500 by 2026-12-31.”|Show masked name, amount, date, intent and rule-based fields. Show actual neural comparison status.|
|2:15–2:55|Analyze “Built Python ETL” against Python and SQL.|Show evidence and SQL gap. Explain skill coverage and human review.|
|2:55–4:00|Search annual leave, ask the leave question, then ask about carryover and reload. Ask about lunar allowance in a new session.|Show ranked source, streamed citations, persisted context and exact refusal.|
|4:00–5:40|Ask the agent to check the chosen Telco customer's churn, find the escalation policy and propose CRM review. Inspect pending payload in reviewer window. Approve and resume.|Show unchanged version before approval, one version increase, run summary and timestamped audit.|
|5:40–6:15|Request a mock send to a demo alias and reject it.|No outbox entry. Show a blocked repeat decision.|
|6:15–7:00|Open release evidence, RAGAS report and Git history.|State actual denominators, misses, known issues and working PR links.|

If the provider fails, show the explicit error and live local retrieval. Label any prior captured run as recorded. Never present a replay as live.

## Submission checklist

- [ ] Reconcile every row of 14_REQUIREMENT_TRACEABILITY.md with files or test names.
- [ ] Verify .env.example, .gitignore, requirements.txt, migrations, README, actual PRs and clean-clone setup.
- [ ] Include notebook, exported script, charts, Transformer note, reproducible artifact locations and licenses.
- [ ] Include protected-route tests, model comparisons, RAGAS cases, safety outcomes and live walkthrough.
- [ ] Remove credentials, personal data and unauthorized raw datasets. List unresolved requirements explicitly.
