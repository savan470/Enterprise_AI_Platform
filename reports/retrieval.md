# Streaming knowledge assistant · Phase 5

The real chat service answered all 20 frozen questions with the expected file
and page. Every reply included its reference phrase after case and whitespace
normalization. This measures a controlled synthetic corpus. It does not establish
general answer quality. RAGAS remains open for Phase 8.

## Corpus and index

[Manifest](corpus_manifest.json) · [rankings and calibration](retrieval_metrics.json) ·
[restart and usage checks](knowledge_verification.json) · [release tests](release.md)

|PDF|DOCX|CSV|TXT|Files|Pages|Bytes|Active chunks|Overlap checks|
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|13|13|12|12|50|50|532,733|85|35|

The deterministic generator renders 20 fictional policies and 30 department
guides, including five extended handovers. Files and normalized parses each
had 50 distinct values. All 20 reference spans occur in the expected source
on page 1. The manifest records document IDs, SHA-256, date, department,
section and synthetic status. Human review of the rendered facts is pending.
Only manifest sources enter ingestion. Questions, reference files and exports
stay outside the index. No model calls were used to build the documents.

PDF pages are physical. TXT and DOCX use explicit breaks, CSV uses 30
records per logical page. Each section stays on its source page. Recursive
paragraph, sentence and word cuts target 180 MiniLM tokens including the
section and special tokens. The benchmark verified complete normalized text
coverage and 30 tokens of overlap on every adjacent pair in this corpus.

```mermaid
flowchart LR
  M[Manifest and source files] -->|Operator HTTP| P[Validate and sanitize]
  P --> C[Page and section chunks]
  C --> E[MiniLM on CPU]
  E --> V[Qdrant staff generation]
  C --> B[BM25 in memory]
  V --> I[Verify IDs and publish manifest]
  B --> I
  Q[Question] -->|Original terms| B
  Q --> R[Standalone query]
  R --> E
  R -. Optional HyDE .-> E
  V -->|Dense lists| F[RRF]
  B -->|Exact terms| F
  F -->|Top 12| X[Cross-encoder]
  X --> G[Reject weak evidence]
  G -->|Up to four passages| A[Chat]
```

One Linux worker holds a file lock for embedded Qdrant under
`artifacts/knowledge/qdrant`. Collection `enterprise_chunks` uses cosine
similarity over 384 normalized dimensions. Lazy, local inference uses
`sentence-transformers/all-MiniLM-L6-v2` in batches of eight and
`cross-encoder/ms-marco-MiniLM-L-6-v2` in batches of four. Revisions are
recorded in the metrics. Ingestion copies existing vectors, embeds new
chunks and verifies scope, payloads, IDs, dimensions, norms and text hashes
before switching the active manifest. Startup restores BM25 from that
manifest and checks the same ID set. Missing points can be rebuilt from
verified text. The worker fails closed on invalid manifest checksums.

## Retrieval comparison

Each of the 20 queries used only the question. Success requires both the
expected filename and page. Hit@1 measures top-source accuracy. Hit@4
measures presence in the first four chunks. MRR uses the first matching
chunk, with zero on a miss. These are warm, local, pre-rejection ranks.
Means include all preceding retrieval stages, excluding generation and HTTP.

|Method|Hit@1|Hit@4|MRR|Mean ms|
|---|---:|---:|---:|---:|
|BM25|20/20|20/20|1.000|0.576|
|Vector|19/20|20/20|0.975|36.199|
|Hybrid RRF|20/20|20/20|1.000|36.806|
|RRF + cross-encoder|20/20|20/20|1.000|390.645|

BM25 alone already retrieved every first source. Fusion recovered the
single vector miss at rank one. Reranking added about 354 ms and did
not improve first-source accuracy on these examples. It also supplies
the rejection score. The development set had five answerable questions
and five unrelated questions. A shared content term and a raw logit above
0 passed all ten probes. The sentinel −100 denotes no overlapping
candidate. Calibration ran before scoring golden cases. No golden answer
was used to choose a threshold.

Dense and BM25 each contribute up to 20 candidates. Each unique chunk
gets the sum of `1/(60 + rank)` over lists, with one-based ranks and
chunk ID tie-breaking. Reranker failure falls back to lexical-supported
fusion and marks degradation. Vector mode returns cosine scores directly.
A real local search for `IT-HAN-100 handover` returned
`it-handover-guide.txt` first in vector and hybrid modes.

After restoring G01, “How many can I carry forward?” became
“How many can I carry forward? (unused annual leave days)” and ranked
`carry.docx` first. Short ambiguous follow-ups can use a metered rewrite.
A failure preserves the original query. HyDE is off by default. An operator
can set `hyde` to true on hybrid search or chat to generate at most 60
words for a third dense list. A fixed hypothetical passage exercised this
path with real CPU models and returned the same first source. Provider
success and failure were simulated for HyDE. No live quota was spent on it.
Only retrieved documents can be cited.

## Stream and persistence

```mermaid
sequenceDiagram
  participant C as Operator
  participant A as FastAPI
  participant D as PostgreSQL
  participant R as Local retrieval
  participant G as Gemini
  C->>A: POST /chat
  A->>D: Verify owner and start incomplete turn
  A-->>C: meta with session ID
  A->>R: Resolve context and retrieve evidence
  alt Evidence accepted
    A->>D: Reserve attempt and tokens
    A->>G: Stream grounded answer
    G-->>A: Provider fragments and usage
    A-->>C: delta after sentence and source checks
    A->>D: Reconcile usage
  else No evidence
    A-->>C: Exact fallback delta
  end
  A-->>C: usage
  A->>D: Finish turn and refresh summary when due
  A-->>C: done with citations
  C->>A: GET session messages after restart
  A->>D: Read authorized messages in sequence
  A-->>C: Redacted history
```

G01 used a genuine Gemini stream over authenticated loopback HTTP. The
client saw `meta → delta → usage → done`. The single validated delta was

> The annual leave allowance for full-time staff is 20 working days per calendar year. [Source: leave.pdf, Page 1]

First safe delta 5,345.94 ms, total 5,381.45 ms, 291 input and 30 output
tokens. Sentence buffering deliberately delays the first visible text.
“What is the lunar allowance for staff?” returned exactly the following
through the same endpoint with zero tokens and no citations.

> I don't have information on that

All 20 independent sessions used `gemini-3.1-flash-lite`. Average first
safe delta was 1,572.97 ms and average total time was 1,616.51 ms.
A fresh worker recovered 40 complete messages in order and matched all
answers and citations against the export. All 20 quoted spans were present
in the passages actually supplied. PostgreSQL matched 20 allowed chat
audits and 20 reconciled, non-estimated usage rows. Total usage was 6,675
input plus 520 output tokens, USD 0 at the confirmed free rate. The
separate Phase 4 check used 503 tokens. Remaining provider quota is unknown.

The adapter reserves conservatively using tiktoken and byte length.
The 12,000-token and three-attempt request caps include auxiliary calls.
Retries use bounded exponential backoff with jitter before text starts.
After a stream error the terminal frame is `error`. Partial text is
excluded from memory. Tests simulated 429s, timeout, interrupted output,
disconnect, split UTF-8 frames and forged citations. An isolated PostgreSQL
test with mocked generation restored a summary through sequence 2 after
turn four and returned sequences 3–8 as the active window. Summaries use
redacted older user topics. No previous answer is evidence.

## Reproduce and recover

Follow [setup and commands](../README.md#phase-5--knowledge-assistant).
Use `python -m scripts.verify_knowledge` to check the existing local
`reports/answers.jsonl` against the same database and index without
generating answers. The export keeps question, reference, supplied contexts,
source, citation, timings, model, index, usage and error status per case.
Reference fields are joined offline. Interrupted runs can resume with
`python -m scripts.export_answers` under the same freeze and approved
free quota. Preserve the checkpoint. A new machine needs its own export
and database or an authorized restoration of both.

Storage grows with retained generations. Keep one worker and the canonical
corpus. If recovery fails, stop the owner, preserve the damaged directory,
restore a verified backup or rebuild in clean storage via HTTP, then rerun
the benchmark. The shared operator identity is suitable for this local
demo. Pattern-based PII and injection checks have limits. Exact extraction
can reject useful paraphrases or select a true but irrelevant sentence.
Review sources before acting on a policy.
