# Phase 6 · Bounded business operations

R23–R26 run in the existing one-worker FastAPI application. PostgreSQL
holds the authoritative run, decisions, proposals, usage and receipts.
The model chooses one registered operation at a time. Deterministic code
enforces tool scope, safety, costs, review and state transitions.

[Measured scenarios](agent_metrics.json) · [Approval checks](hitl_verification.md) ·
[Live Gemini run](agent_live.json) · [Tool schemas](agent_tools.json) ·
[Release verification](release.md)

## Request flow

```mermaid
flowchart TD
  O[Operator POST /agent/run] --> V[Authenticate and validate start or resume]
  V --> R[(PostgreSQL run and recent observations)]
  M[(Qdrant agent_memory)] -->|Same owner and unexpired| P[Bounded context]
  R --> P
  P --> B{Decision and token budget}
  B -->|Exhausted| L[Limited report]
  B -->|Reserve| G[Gemini structured choice]
  G --> S{Registered schema and authorized intent}
  S -->|Invalid| C{One correction available}
  C -->|Yes| R
  C -->|No| F[Failed report]
  S -->|Read or draft| T[Local services or allowlisted GET]
  T -->|Public step and observation| R
  S -->|Send or CRM| A[Immutable proposal and pending SSE]
  A --> H{Reviewer decision}
  H -->|Rejected, expired or stale| X[Cancel with no effect]
  H -->|Approved| W[Atomic mock effect, receipt and audit]
  W -->|Operator resumes the same run| V
  S -->|Finish| D[Deterministic report and done SSE]
  D -->|Completed analysis topics only| M
```

`POST /agent/run` accepts an operator goal and optional owned chat
session or a run ID alone. It emits a run ID in `meta`, public `step`
frames, aggregate `usage`, then `pending` or `done`. A post-header
dependency error can terminate with `error`. Check `GET /agent/runs/{run_id}`
before taking further action. A JSON string in `report` contains the
redacted objective, compact business summary, outcomes, predictions,
citations, approval receipts, outstanding items, iterations, usage and
status. Public reasons come from registered descriptions. The service
does not ask for or store private reasoning.

## Tool registry

The planner selects a tool or finish with a JSON argument string.
The server parses it again with that tool's Pydantic schema. Extra
fields are forbidden. The [machine-readable catalog](agent_tools.json)
includes argument and return schemas, role, risk and timeout for each tool.
Only the operator initiates a run. The reviewer alone resolves proposals.

|Tool|Input and operation|Evidence|
|---|---|---|
|query_sales|Retail ID and inclusive dates within 2010-12-01 to 2011-12-09. Parameterized count and gross GBP sum.|182 line items, GBP 4,310.00 for retail:12347. Checked against the source DB.|
|hybrid_search|Query and k from 1 to 5. Existing BM25, MiniLM, fusion and reranking.|Real policy retrieval returned [Source: discount.pdf, Page 1].|
|predict|Nested request with task and matching API fields. Calls the loaded ML and ticket services.|Churn 28.33%, retail segment 1, November forecast GBP 458.71, ticket REFUND / get_refund.|
|external_fetch|Integer todo_id 1–200 only. Fixed JSONPlaceholder HTTPS GET, redirects disabled. Only source and completion flag survive validation.|Direct live lookup of todo 1 returned false. Tool tests used controlled HTTP responses and timeouts.|
|draft_email|Demo alias, subject and body. Sanitized preview within the run.|No delivery or outbox effect.|
|send_email|Separate approval of the exact preview fields. Mock outbox only.|One receipt keyed by action ID.|
|update_crm|Telco ID, expected version and review or contacted status. Separate approval.|One conditional version increment from 0 to 1 in the isolated fixture.|
|summary_report|Current owned run UUID. Collects operations, receipts and outstanding work.|A six-decision run completed through this tool.|

## Execution evidence

**Live Gemini.** One authenticated synthetic request asked “Check churn for
telco:demo”. The configured free model `gemini-3.1-flash-lite` selected
predict. The existing model returned 0.2833333333 and a false label at
threshold 0.5. The server recognized the completed single lookup and
rendered “Churn probability 28.3%, below the 50% review threshold.”
Observed `meta → step → usage → done`. The ledger matched 337 input
and 31 output tokens, non-estimated, USD 0. Five run audit events were
verified. The optional probe capped generation at one real call. Its saved
result prevents accidental reruns. It performed no write proposal.

**Scripted planning with real local inference.** The opt-in evidence test
read the existing trained bundles, staff index and the actual sale lines for
`retail:12347`. It used a new PostgreSQL database and disposable vector
memory. The retention workflow ran predict → hybrid_search → draft_email
→ send_email → update_crm → summary_report. Review split this into three
operator requests. Both effects committed before their respective resumes.
The rejected email produced no row. The real demo CRM stayed at version 0
and its outbox remained empty. The test's provider usage values are fixtures
and excluded from live costs.

## Memory, recovery and budgets

- Short-term context includes the sanitized goal, the last five observations,
  user topics from the last six complete chat messages and approval states.
  The demo CRM version is read locally when needed. A new request must
  revalidate ownership. Resuming the same run preserves steps and spend.
- The shared Qdrant client owns a separate `agent_memory` collection.
  Normalized 384-dimensional CPU MiniLM vectors use cosine similarity.
  Completed analytical tool and task names form the summary. Drafts,
  payloads, receipts and raw goal text stay out of the vector payload.
  Filtering precedes ranking and restricts owner, revision and seven-day
  expiry. At most three results with score at least 0.2 enter the prompt.
  A fresh opener saw 85 enterprise chunks and one live memory. The same
  goal retrieved one owner hit and zero hits under a different identity.
  Fixture tests also covered expiry and the top-three bound.
- A persisted count reserves each decision before planning. Invalid choices
  get one correction. Duplicate operations are blocked. Tests exhausted
  15 decisions and denied step 16 after review. Failed reads produce
  partial reports. Transient HTTP or database reads get one bounded retry.
  The model adapter retries eligible pre-output 429 and 5xx responses with
  bounded backoff. Check the ledger and free quota after provider failures.
- Each planner attempt reserves estimated input plus framing and maximum
  output under the run lock. The ledger sums usage across all requests,
  including retries and approvals. The caps are 12,000 tokens and USD 0.
  Uncertain attempts retain the reservation. Tests forced exhausted tokens
  after approval, a nonzero rate, 429s and timeout. No paid fallback exists.
- Pending and resumable runs survive restart. The exclusive worker marks
  abandoned running work failed, preserving recorded observations. It never
  replays an uncertain effect. A client can reconnect with the run GET.
  Expiry is enforced when deciding, listing actions or reading that run.
- Pattern checks cover labelled names, emails, phones, instruction overrides,
  credential requests, unauthorized tool names and unsafe content. Detection
  remains heuristic. Untrusted memory cannot authorize an effect. Use only
  synthetic or reviewed data. The shared local roles do not isolate individual
  people. Expired vector records are excluded from queries. Physical
  deletion remains a maintenance task. Keep local storage access restricted.

See the [reproduction instructions](../README.md#phase-6--business-operations)
and [remaining risks](../docs/12_KNOWN_ISSUES.md).
