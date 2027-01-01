# Document analysis · Phase 4

## What was verified

The operator-only `POST /analyze/document` route processes a resume or
employee evaluation, including feedback under `evaluation`. The endpoint
tests below used **mocked Gemini**. A separate **live SDK preflight**
checked credentials, structured generation and token metadata. No real
resume or user document was sent. A subsequent live endpoint check used
the same synthetic PDF as the offline example.

### Live endpoint verification before integration

FastAPI TestClient submitted [partial.pdf](document_samples/partial.pdf)
to the real authenticated application with the configured Gemini adapter
and PostgreSQL. Request `4ac4afdb-b581-4333-9272-765de4a7b0cb` returned 200.
The complete schema validated on the first attempt. The live quotes were
“Python”, “FastAPI” and “PostgreSQL”. No years were asserted and the gap
was Docker. The local score was 75 for three of four distinct skills.
The reconciled usage row showed 308 input and 195 output tokens, 503 total,
USD 0, estimated false. The matching allowed audit row held only status,
failure code, model version, estimate, timing and spend. Neither input nor
credentials were present. This check is separate from the mocked cases.

### Live preflight

The configured credential was present. One authenticated metadata request
listed 75 models, including `gemini-3.1-flash-lite` with generateContent.
Google lists [structured outputs and free text input and output](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite)
for this model. The owner confirmed Free in AI Studio with no linked
billing or paid credits. Catalog access alone does not establish the
[project billing tier](https://ai.google.dev/gemini-api/docs/billing).

One SDK call with no retries requested an exact language and quote from
a synthetic sentence. Temperature 0.1, top-p 0.9, minimal thinking, output
limit 128. The validated live response was

~~~json
{"skill":"Python","quote":"Built Python ETL."}
~~~

The local estimate including schema was 70 tokens. The provider reported
27 prompt tokens, 21 generated and 48 total. The verified free rate gave
USD 0. The setup receipt was reconciled in PostgreSQL after migration
002 under request `6ed82197-0b1a-4101-887d-7934b5a8309f`. This preflight
predated the endpoint. It did not test the endpoint's reservation logic.

## Synthetic endpoint results

FastAPI TestClient processed these fixtures with an in-memory ledger,
real cl100k_base estimator, real parser and a deterministic provider double.
The last column is a proxy for input size including schema. No Gemini tokens
were consumed by this run.

|Document|Kind|HTTP|Coverage|Estimated input tokens|
|---|---|---:|---:|---:|
|[Strong](document_samples/strong.txt)|resume|200|100|761|
|[Partial PDF](document_samples/partial.pdf)|resume|200|75|755|
|[No match](document_samples/missing.txt)|resume|200|0|748|
|[Feedback](document_samples/evaluation.txt)|evaluation|200|100|751|
|[Injection](document_samples/injection.txt)|resume|422|Rejected before generation|—|

The multipart request used file `partial.pdf`, kind `resume` and the
required_skills JSON array string `["Python","FastAPI","PostgreSQL","Docker"]`.
The following JSON represents the equivalent extracted text request.

~~~json
{
  "kind": "resume",
  "text": "Developed REST APIs using Python and FastAPI.\nWorked with PostgreSQL.",
  "required_skills": ["Python", "FastAPI", "PostgreSQL", "Docker"]
}
~~~

The actual route response to that multipart request with mocked extraction was

~~~json
{
  "attributes": {"skills": ["Python", "FastAPI", "PostgreSQL"], "experience_years": null},
  "suitability_score": 75,
  "strengths": ["Python", "FastAPI", "PostgreSQL"],
  "gaps": ["Docker"],
  "reasoning": "3 of 4 required skills have explicit evidence. Human review required.",
  "evidence": [
    {"skill": "Python", "quote": "Developed REST APIs using Python"},
    {"skill": "FastAPI", "quote": "FastAPI"},
    {"skill": "PostgreSQL", "quote": "Worked with PostgreSQL."}
  ]
}
~~~

## Prompt, validation and scoring

The [prompt and schema](../app/llm/document.py) separate instructions
from delimited JSON. The task-specific role distinguishes stated experience
from evaluation goals. Two examples show one and two matches. The prompt
requests short quotes, nullable experience and no private deliberation.
Strict Pydantic validation checks field names, list sizes, types and bounds.
The service checks the quote against the sanitized text, checks the requested
skill inside that quote, checks negative context and explicit years, verifies
strengths and gaps, and emits a deterministic explanation. Case folding and
a small alias map collapse duplicate skills such as Postgres and PostgreSQL.

Coverage equals 100 times the number of distinct evidenced requested skills
divided by the number of distinct requested skills. The server rounds half up
to an integer and rejects disagreements. Only skill evidence counts. A gap
means missing evidence. Do not infer a lack of ability or make an automated
hiring, rejection or personnel decision.

## Security and limits

- Existing authentication, role checks, sanitized errors and audit IDs apply.
  Five generation requests per operator per minute share the general limit.
- Check media, size, extension, signature and trailer. A resource-limited
  Linux subprocess rejects invalid PDFs, encryption and active features.
  A scan without text returns 422. There is no OCR.
- Mask labelled names, contact details and common sensitive identifiers.
  Reject instruction overrides, untrusted control characters and obvious
  protected-trait requests. No original document is written to the ledger.
  Patterns are incomplete, especially for unlabelled names or indirect text.
  Use synthetic or previously sanitized inputs only.
- PostgreSQL tests use a disposable database and simulated responses.
  The ledger reserves conservatively before each call, serializes competing
  reservations and records actual provider tokens including thinking when
  available. Unknown usage retains the full allowance as an estimate.
  Timeouts keep the reservation uncertain. Rate limits and transient errors
  have bounded jittered retries. Only one malformed-output repair is allowed.
  If the budget cannot cover an attempt, the route returns 409.
- The [transformer brief](transformer.md) explains the context, evidence
  and sampling limitations. Semantic truth beyond local span checks still
  requires review. No production accuracy or quota guarantee is implied.
