# Integrated architecture

```mermaid
flowchart TD
 B[Browser] --> G[FastAPI auth and limits]
 G --> P[Predictions and analytics]
 G --> L[Document analysis]
 G --> R[Knowledge assistant]
 G --> A[Operations loop]
 A --> P
 A --> R
 A --> H[Approval service]
 H --> D[(PostgreSQL)]
 P --> D
 R --> D
 R --> Q[(Qdrant and BM25)]
 A --> Q
 R --> M[Metered Gemini adapter]
 L --> M
 A --> M
```

Single Uvicorn worker owns local Qdrant, in-memory limits and one model registry. Startup opens psycopg connections on demand, checks migrations and loads available manifests. Readiness per capability permits isolated failures. Routers validate Pydantic objects and call services directly. Tools call the same services without HTTP recursion. Offload blocking requests, parsing, SQL and local inference to bounded worker threads. Serialize model-heavy jobs with a semaphore. Keep network calls outside DB transactions.

## Offline data flow

```mermaid
flowchart TD
 S[Snapshots and REST cache] --> V[Validate and quarantine]
 V --> D[(Canonical tables)]
 D --> E[Joins and EDA]
 D --> F[Split and freeze IDs]
 F --> C[Fold-local preprocessing and tuning]
 C --> W[Refit on development set]
 W --> T[Once-only test report]
 W --> A[Versioned artifacts]
 A --> I[Inference registry]
 D --> I
```

Service contract — registry.predict takes a task and canonical record, verifies ordered inputs, label map, model hash and training version, and returns a typed result. A missing artifact disables that task. Only trusted local artifacts load. Use atomic manifest replacement and restart to promote. Never use the test winner for selection.

## Search and chat

```mermaid
sequenceDiagram
 participant U as Browser
 participant C as Chat
 participant R as Retriever
 participant G as Gemini
 participant D as PostgreSQL
 U->>C: POST question
 C->>D: Check owner and load memory
 C->>G: Rewrite and optional HyDE
 C->>R: Original and expanded queries
 R-->>C: Ranked evidence with IDs
 C->>G: Question and delimited evidence
 G-->>C: Stream fragments
 C-->>U: Checked cited sentences
 C->>D: Save turn and usage
 C-->>U: Final status
```

Ingest through the running process only. Parse page or logical sheet boundaries, split recursively by paragraph, sentence then word at 180 MiniLM tokens with 30 overlap including section context within model limits. Rebuild both indexes from one chunk manifest, validate equal ID sets and switch generation atomically. Deduplicate by content hash. Keep the previous generation on failure.

Rewrite follow-ups with summary and last six messages into one standalone question. Preserve product codes. Use original BM25 top 20, rewritten dense top 20 and optional 60-word hypothetical answer dense top 20. HyDE text is never evidence. Fuse by chunk ID using sum of 1/(60 + one-based rank) over matching lists. Rerank top 12 pairs with cross-encoder/ms-marco-MiniLM-L-6-v2, return up to k. Tune a rejection threshold on separate answerable and unrelated probes, record it with model revision. Until calibrated require a matching content term and positive reranker logit. If rewriting fails use original, if reranker fails label fusion-only degradation and require lexical support. Fail closed on unavailable indexes.

Provide at most four chunks to generation. Require exact [Source: filename.pdf, Page 1] syntax with actual name and page per factual sentence. Buffer stream through sentence boundary, validate citation against supplied IDs and scan for PII before emitting text fragments. Never send unchecked fragments. Empty evidence or zero valid sentences returns exactly "I don't have information on that". If a later sentence fails, stop with incomplete status. Citation membership alone cannot establish entailment. Persist only complete turns for memory. Every fourth completed turn refresh a redacted summary of messages older than the six-message window, recording the last covered sequence. Serialize turns per session.

## Operations and approval

```mermaid
stateDiagram-v2
 [*] --> Plan
 Plan --> Observe : validated read
 Observe --> Plan : remaining budget
 Plan --> Pending : proposed effect
 Pending --> Cancelled : rejected or expired
 Pending --> Execute : reviewer approves bound payload
 Execute --> Observe : committed receipt
 Plan --> Report : final or limit
 Report --> [*]
 Cancelled --> [*]
```

Use a custom ReAct controller. Persist step number, public purpose, tool, redacted outcome and remaining budget. The model selects one typed action or final summary. Keep private reasoning private. On invalid arguments return one sanitized correction observation, on transient read failure retry once within budget, then report partial results. Max 15 decisions total across pauses. Retrieve up to three same-owner sanitized past summaries from Qdrant. Treat them as untrusted context. Never reuse a prior approval.

Generate JSON Schema from strict Pydantic models with extra fields forbidden. IDs are bounded strings. All tools inherit authenticated scope. Never accept SQL or arbitrary URLs.

| Tool | Required arguments | Output | Effect |
|---|---|---|---|
| query_sales | customer_id, from_date, to_date | GBP total and count | read, bounded dates |
| hybrid_search | query, k (1–5) | cited hits | read |
| predict | task (churn, ticket, revenue, segment), matching API input | versioned result | read |
| external_fetch | todo_id integer 1–200 | completion flag and source | read, fixed host |
| draft_email | recipient_alias, subject, body | redacted preview | pure, no save |
| send_email | recipient_alias, subject, body | mock outbox ID | approval |
| update_crm | customer_id, expected_version, status (review or contacted) | new version | approval |
| summary_report | run_id | redacted observations and action receipts | read, owner only |

Every terminal path builds a summary. Approval resumes from persisted observations via the run endpoint. See docs 06 and 08 for transaction boundaries. Operational logs and session persistence are internal bookkeeping. All agent-directed state changes require review.
