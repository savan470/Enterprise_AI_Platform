# HTTP contract v1

Same-origin routes, x-api-key required. O = operator, R = reviewer. Both may read health. JSON unless multipart or SSE is specified. All examples are illustrative wire values, never measurements. Each example defines the required fields and JSON types unless marked optional. Reject unknown fields. IDs for sessions, runs, documents and actions are UUIDs, business keys are 1–80 safe characters. Dates use ISO 8601. Scores are finite numbers, probabilities 0–1. Success 200 except ingestion 201. Empty request means no body. Validate before starting streams.

Shared failures on every endpoint — 401 invalid key, 403 wrong role, 404 missing or inaccessible object, 413 excessive body, 415 media type, 422 invalid input or unsafe content, 429 limit, 500 unexpected failure, 503 unavailable dependency. Provider routes also use 502 invalid upstream, 504 timeout and 409 budget exhausted. Return a request ID header and a sanitized envelope.

```json
{"error":{"code":"INVALID_INPUT","message":"Missing field","request_id":"req-7","retryable":false}}
```

## GET /health

Report service readiness. Role O or R. Depends on settings and DB probe. Use degraded for missing optional capabilities and 503 for DB failure. Never expose secrets.

Request

No body

Response

```json
{
  "status": "ok",
  "db": "ready",
  "models": "ready",
  "index": "ready",
  "llm": "configured"
}
```

## GET /analytics

Read EDA totals and chart identifiers. Role O. Depends on canonical tables and EDA report. Counts are nonnegative integers. Render charts from protected data or provide inline chart data in the same response as optional chart_png_base64 map. Unrelated source metrics may be null.

Request

Optional query source=retail, telco or all

Response

```json
{
  "customers": 42,
  "gross_gbp": 300.5,
  "employees": 9,
  "tickets": 12,
  "charts": [
    "monthly",
    "contract",
    "tenure",
    "charges",
    "categories"
  ]
}
```

## POST /predict/churn

Score historical churn. Role O. Depends on artifact registry and canonical features or ticket tokenizer. Telco only. Reject missing predictor record. Missing model returns 503.

Request

```json
{
  "customer_id": "telco:demo"
}
```

Response

```json
{
  "probability": 0.67,
  "label": true,
  "threshold": 0.5,
  "model_version": "v1"
}
```

## POST /predict/revenue

Forecast calendar-month gross sales. Role O. Depends on artifact registry and canonical features or ticket tokenizer. Retail only, supported snapshot month start. Never read later transactions. Missing model returns 503.

Request

```json
{
  "customer_id": "retail:12347",
  "month": "2011-11-01"
}
```

Response

```json
{
  "gross_gbp": 120.5,
  "model_version": "v1"
}
```

## POST /predict/segment

Assign nearest customer cluster. Role O. Depends on artifact registry and canonical features or ticket tokenizer. Retail only with pre-cutoff history. Cluster is a nonnegative integer. Missing model returns 503.

Request

```json
{
  "customer_id": "retail:12347"
}
```

Response

```json
{
  "cluster": 2,
  "description": "Frequent buyers",
  "model_version": "v1"
}
```

## POST /predict/ticket

Triage supplied support text. Role O. Depends on artifact registry and canonical features or ticket tokenizer. 1–4000 chars. Entity offsets are zero-based half-open. Name values masked. Priority standard, urgent or critical. Sentiment positive, neutral or negative. Missing model returns 503.

Request

```json
{
  "text": "Refund INR 500 by 2026-12-31"
}
```

Response

```json
{
  "category": "REFUND",
  "intent": "get_refund",
  "priority": "standard",
  "sentiment": "neutral",
  "entities": [
    {
      "type": "money",
      "value": "INR 500",
      "start": 7,
      "end": 14
    },
    {
      "type": "date",
      "value": "2026-12-31",
      "start": 18,
      "end": 28
    }
  ],
  "rules": [
    "priority",
    "sentiment",
    "entities"
  ],
  "model_version": "v1"
}
```

## POST /analyze/document

Extract evidence against requested skills. Role O. Depends on PDF reader and Gemini. JSON text 1–12000 chars or multipart file PDF up to 5 MiB with kind and required_skills as JSON array string. Exactly one input. Kind resume or evaluation, 1–20 unique skills. Nullable experience. Score integer 0–100. Scans without text return 422.

Request

```json
{
  "kind": "resume",
  "text": "Built Python ETL",
  "required_skills": [
    "Python",
    "SQL"
  ]
}
```

Response

```json
{
  "attributes": {
    "skills": [
      "Python"
    ],
    "experience_years": null
  },
  "suitability_score": 50,
  "strengths": [
    "Python"
  ],
  "gaps": [
    "SQL"
  ],
  "reasoning": "One of two skills evidenced.",
  "evidence": [
    {
      "skill": "Python",
      "quote": "Built Python ETL"
    }
  ]
}
```

## POST /documents/ingest

Publish a document to the shared staff corpus. Role O. Depends on parsers, manifest, BM25 and Qdrant. Multipart only. Example represents form fields with file replaced by actual bytes. PDF, DOCX, CSV or TXT up to 5 MiB. Same digest returns 200 duplicate true, filename conflict 409. Agent has no access.

Request

```json
{
  "file": "leave.pdf",
  "section": "Entitlement",
  "date": "2026-01-01"
}
```

Response

```json
{
  "document_id": "00772c35-3fc2-4ee1-8cd4-610ab05ad190",
  "chunks": 2,
  "generation": "g1",
  "duplicate": false
}
```

## POST /search

Return ranked evidence. Role O. Depends on retriever and optional Gemini. Query 1–1000 chars. Optional k 1–10 default 4, mode hybrid or vector default hybrid, hyde default false. Vector score cosine, fusion score RRF, reranked score logit. rrf nullable. Empty array allowed.

Request

```json
{
  "query": "Annual leave entitlement",
  "k": 4,
  "mode": "hybrid",
  "hyde": true
}
```

Response

```json
{
  "hits": [
    {
      "chunk_id": "00772c35-3fc2-4ee1-8cd4-610ab05ad190",
      "filename": "leave.pdf",
      "page": 1,
      "section": "Entitlement",
      "date": "2026-01-01",
      "text": "Full-time staff receive 20 working days per calendar year.",
      "score": 2.4,
      "rrf": 0.032
    }
  ],
  "ranking": "cross_encoder",
  "degraded": false
}
```

## POST /chat

Stream an answer. Role O. Depends on sessions, retriever, Gemini. Optional session_id creates session when absent. Optional hyde default false. Message 1–2000 chars. Concurrent turn 409. Response shows terminal SSE event.

Request

```json
{
  "session_id": "00772c35-3fc2-4ee1-8cd4-610ab05ad190",
  "message": "How much annual leave?",
  "hyde": false
}
```

Response

```json
{
  "event": "done",
  "data": {
    "session_id": "00772c35-3fc2-4ee1-8cd4-610ab05ad190",
    "status": "complete",
    "citations": [
      "[Source: leave.pdf, Page 1]"
    ]
  }
}
```

## GET /sessions/{session_id}/messages

Restore a conversation. Role O. Depends on sessions and messages. Owner only. Optional limit 1–100 default 20. Return latest N in ascending order.

Request

GET /sessions/00772c35-3fc2-4ee1-8cd4-610ab05ad190/messages?limit=20

Response

```json
{
  "messages": [
    {
      "seq": 1,
      "role": "user",
      "content": "How much annual leave?",
      "citations": [],
      "complete": true
    }
  ]
}
```

## POST /agent/run

Start or resume bounded operations. Role O. Depends on controller, model, registry, runs and audit. Goal 1–1500 chars with optional session_id. For resume send only {"run_id":"21e023a7-3ec0-4e20-8c35-70b9d40bf733"} after approval. Invalid state or concurrent resume 409. Response shows a terminal pause event.

Request

```json
{
  "goal": "Check telco:demo churn and propose CRM review",
  "session_id": "00772c35-3fc2-4ee1-8cd4-610ab05ad190"
}
```

Response

```json
{
  "event": "pending",
  "data": {
    "action_id": "9fb9bcce-2d98-404c-89de-fe5f914c59da",
    "run_id": "21e023a7-3ec0-4e20-8c35-70b9d40bf733",
    "tool": "update_crm",
    "payload": {
      "customer_id": "telco:demo",
      "expected_version": 0,
      "status": "review"
    },
    "state": "pending",
    "expires_at": "2027-01-01T10:10:00Z"
  }
}
```

## GET /agent/actions

Inspect pending business effects. Role R. Depends on pending_action. Optional state pending, approved, rejected or expired. Default pending. Newest 50 for the local reviewer.

Request

GET /agent/actions?state=pending

Response

```json
{
  "actions": [
    {
      "action_id": "9fb9bcce-2d98-404c-89de-fe5f914c59da",
      "run_id": "21e023a7-3ec0-4e20-8c35-70b9d40bf733",
      "tool": "update_crm",
      "payload": {
        "customer_id": "telco:demo",
        "expected_version": 0,
        "status": "review"
      },
      "state": "pending",
      "expires_at": "2027-01-01T10:10:00Z"
    }
  ]
}
```

## POST /agent/approve/{action_id}

Resolve one immutable proposal. Role R. Depends on approval transaction, mock repositories and audit. Path UUID. Decision approve or reject. Optional comment up to 240 chars. Rejection returns rejected and null receipt. Duplicate, stale or expired 409. Body cannot modify payload.

Request

```json
{
  "decision": "approve",
  "comment": "Checked account"
}
```

Response

```json
{
  "action_id": "9fb9bcce-2d98-404c-89de-fe5f914c59da",
  "state": "approved",
  "run_id": "21e023a7-3ec0-4e20-8c35-70b9d40bf733",
  "receipt": {
    "version": 1
  }
}
```

## GET /agent/runs/{run_id}

Read owned run and public observations. Role O. Depends on runs, steps and usage. State running, pending, resumable, complete, cancelled, limited or failed. Report nullable string.

Request

GET /agent/runs/21e023a7-3ec0-4e20-8c35-70b9d40bf733

Response

```json
{
  "run_id": "21e023a7-3ec0-4e20-8c35-70b9d40bf733",
  "state": "pending",
  "steps": [
    {
      "n": 1,
      "tool": "update_crm",
      "outcome": "awaiting review"
    }
  ],
  "report": null,
  "spent_usd": 0.001
}
```

## Stream framing

Use fetch POST with Accept text/event-stream and a streaming UTF-8 decoder. Respond text/event-stream, Cache-Control no-cache, disable proxy buffering. Each frame has monotonic id, event, one JSON data line and blank terminator. Split on blank lines after normalizing CRLF, preserving partial frames. Heartbeat comments every 15 seconds. No automatic POST replay.

```text
id: 1
event: meta
data: {"session_id":"00772c35-3fc2-4ee1-8cd4-610ab05ad190"}

id: 2
event: delta
data: {"text":"20 working days per calendar year. [Source: leave.pdf, Page 1]"}

id: 3
event: done
data: {"session_id":"00772c35-3fc2-4ee1-8cd4-610ab05ad190","status":"complete","citations":["[Source: leave.pdf, Page 1]"]}

```

Chat meta → delta* → done. Agent meta {run_id} → step* {n,tool,public_reason,outcome} → pending (action shape above, close stream) or done {run_id,status,report}. Public reasons summarize the purpose of each action. Optional usage {input_tokens,output_tokens,cost_usd,estimated} before terminal frame. On post-header failure send error with the shared envelope, close and persist incomplete status. On disconnect restore via the corresponding GET. An approved action executes exactly once during approval. Resume continues planning only.
