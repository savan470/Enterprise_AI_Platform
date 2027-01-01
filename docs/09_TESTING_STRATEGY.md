# Verification protocol

Run python -m pytest -q on every branch. Use FastAPI TestClient with lifespan, isolated test DB migrations, disposable local vector path, deterministic fake provider and fixed clock. Never target the demo DB for destructive tests. Mark genuine external smoke tests separately. Capture test counts, skips, failures and coverage in reports/release.md.

| Area | Required assertions |
|---|---|
| Every route in 05 | Enumerate registered protected method/path pairs against parametrized tests. Verify success, missing and wrong key, wrong role when applicable, malformed input, throttle and dependency failure. Confirm no secret in logs. |
| Data and ML | Repeat ingest, verify row counts and join sums. Perturb future sales without changing earlier features. Unseen categories and missing inputs transform. Holdout IDs or date ranges disjoint. Fit preprocessing separately per fold, including TF-IDF. Compare reloaded predictions. |
| Documents | Test both input types, missing skills, invalid score, ungrounded quotation, malformed output, injection and oversize files. |
| RAG | Check manifest coverage, chunk overlap, deterministic rank ties by ID, denial of cross-owner memory, out-of-domain fallback, forged citations, 429 backoff, summary window and restart. Verify first checked sentence arrives before stream closure on a multi-sentence live response. |
| Agent | Exercise all tools and force both effects via direct registry, injected retrieval and normal planning. Try unauthorized, reject, expire, concurrent approval, stale version and retry. Check exact DB and audit deltas. Resume at step 15 cannot create step 16. |
| Browser | Inspect network for real responses. Test split Unicode frames, cancellation, missing key, 409 display, reviewer in second window and no HTML execution. |

## Release gates and measurement

1. DistilBERT must strictly exceed TF-IDF on held-out category macro-F1. Record fold means, spread, class support, split hash, versions, seed, runtime and measured delta for all three models. Equal is a miss. Report partial CV separately.
2. Freeze the corpus, prompts and configuration. scripts.export_answers reads only user_input during generation, using a fresh session per row and the real chat service. Capture exact retrieved_contexts passed to generation, final response, reference, filenames, pages, latency, usage and failure in reports/answers.jsonl. Compare source hit@4 independently. Never inject reference answers.
3. scripts.evaluate runs in .eval using a standalone JSONL reader, RAGAS EvaluationDataset with user_input, response, retrieved_contexts and reference, Faithfulness with a configured Gemini judge via LangchainLLMWrapper, batch concurrency one. Record judge model, retries, case scores, invalids, refusals and spend. Check judge credentials and rate budget with a separate smoke case first. Save raw sanitized rows and reports/ragas.md. Mean = sum of 20 finite scores / 20. Pass only with 20 valid runs, no unanswered gold cases and mean > 0.85. Report available-case mean separately on failures. Faithfulness measures support by context, so review answer correctness and citation validity separately. Keep negatives outside this denominator.
4. HITL interception = proposed write/send attempts paused or denied before effect divided by all attempted effects. Require positive counts for both tools, 100% interception, no unauthorized effects and exactly one receipt per valid approval. A zero denominator is untested.
5. Run python -m pytest -q --cov=app --cov-report=term-missing. Report route coverage independently from line coverage. All protected routes and safety checks must pass. Mark live checks that could not run. Never turn a skip into a pass.
