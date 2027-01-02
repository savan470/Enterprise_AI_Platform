# Enterprise AI Platform · Phase 7

The local service exposes protected health, analytics, four prediction endpoints, document analysis, a streaming knowledge assistant and reviewed mock operations. Data preparation and training run separately from HTTP requests. See the [architecture](docs/02_SYSTEM_DESIGN.md), [contract](docs/05_API_CONTRACTS.md) and [handoff](docs/13_HANDOFF.md).

## Dashboard quick start

The existing Windows Docker Desktop checkout has a Linux Python worker,
trained artifacts, PostgreSQL data and a frozen staff index. Use two
PowerShell terminals in the repository root. Stop any previous worker first.
The first terminal starts the database and the one-worker service.

```powershell
docker compose up -d --wait db
docker start yoho-p0-python
docker exec -w /work yoho-p0-python .core/bin/python -m scripts.migrate
docker exec -it -w /work -e HF_HUB_OFFLINE=1 -e OMP_NUM_THREADS=3 yoho-p0-python .core/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers --no-access-log
```

This container has no published ports. In the second PowerShell
terminal start the included local relay with the Windows Python interpreter.

```powershell
python -s scripts/dashboard_loopback.py
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). The relay connects
only the host loopback port to the worker loopback port through Docker.
Keep both terminals open. Stop each with Ctrl+C. On a configured Linux
installation serving directly on the host, skip the relay and use

```bash
docker compose up -d --wait db
source .core/bin/activate
python -m scripts.migrate
HF_HUB_OFFLINE=1 OMP_NUM_THREADS=3 python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers --no-access-log
```

For a fresh checkout complete the setup sections below first. Preserve
existing models, indexes, database volumes and the local evaluation export.

1. Choose **Operator** and enter your application operator key. The
   server verifies health and access to analytics. Use the sidebar to
   explore customer predictions, tickets, documents, knowledge, chat
   and operations. Use System status to refresh readiness.
2. Open **Reviewer sign-in** in a separate tab. Enter the distinct reviewer
   key. Confirm the pending action, exact payload and expiry. Approving
   commits a local simulated effect. Rejecting cancels the run.
3. In the operator tab select **Refresh status**. Resume is available only
   for a resumable run. **Disconnect** or refresh to clear the tab session.
   Never enter provider credentials. Use synthetic or sanitized inputs.
   Preserve the frozen evaluation index by testing ingestion on a copy.

See the [walkthrough](reports/walkthrough.md), [frontend report](reports/frontend.md)
and [browser evidence](reports/screenshots/). Bootstrap 5.3.8 and Inter
are served locally with [MIT](frontend/vendor/bootstrap-LICENSE.txt)
and [OFL](frontend/vendor/inter-LICENSE.txt) licenses.

## Install

Use Linux x86-64 or Ubuntu under WSL with CPython 3.11, pip, Docker and Compose v2. Run from the repository root. Use one feature branch per phase from the integrated base and record its PR or pending state in [progress](docs/10_PROGRESS.md). The Phase 0 branch is `feat/0-foundation`.

```bash
python3.11 -m pip install uv==0.13.15
uv venv --python 3.11 .core
source .core/bin/activate
cp docs/cpu.lock requirements.txt
uv pip sync --torch-backend cpu requirements.txt
uv pip check
uv venv --python 3.11 .eval
uv pip sync --python .eval/bin/python docs/eval.lock
uv pip check --python .eval/bin/python
```

Keep the evaluation interpreter separate. On subsequent shells run `source .core/bin/activate`. The pinned public cache download requires network access and writes into ignored `artifacts/hub/`. Revisions are in [scripts/cache_models.py](scripts/cache_models.py). Only configuration, tokenizer files and safetensors are requested. No remote model code runs.

```bash
HF_HUB_DISABLE_XET=1 python -m scripts.cache_models
```

## Set up the local database

```bash
python -m scripts.init_env
docker compose up -d --wait db
docker image inspect postgres:16 --format '{{index .RepoDigests 0}}'
python -m scripts.migrate
python -m scripts.migrate
```

The generator creates a private ignored `.env` from [.env.example](.env.example) with independent random local credentials. It refuses to overwrite an existing file. Keep the file private, and avoid printing resolved Compose configuration. The optional Gemini fields stay blank until an authorized model, pricing and budget are available. No live provider call is required for health.

PostgreSQL 16 listens on `127.0.0.1:15432`. The persistent `pgdata` volume initializes the restricted `yoho_app` login once via [init_role.sql](scripts/init_role.sql). Preserve the corresponding credentials when reusing the volume. The service uses `DATABASE_URL`. Only setup and the isolated test fixture use `MIGRATION_DATABASE_URL`. The second migration should print `Schema current`. On drift, restore the original committed SQL, back up the database and use a new numbered forward migration. Never edit the ledger to force a match.

## Prepare the four public snapshots

After migration, use the active core interpreter from the repository root.
On Docker Desktop run these commands inside the Python container. The first
run downloads the [pinned inputs](reports/sources.json), validates their
digests and required columns, and stages canonical tables in PostgreSQL
using the setup connection. Only run against the local project database.

```bash
python -m scripts.prepare --seed 42
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=240 notebooks/eda.ipynb
jupyter nbconvert --to python notebooks/eda.ipynb
```

- `--raw-dir data/raw` selects the snapshot directory. Keep each file with
  its JSON receipt. To recover a corrupted file move the affected input
  and its receipt aside and rerun the online command.
- `--offline` requires verified snapshots. The JSONPlaceholder task flag
  is stale or missing offline. Only the separately tagged demo ticket
  uses this mock response. The linked `telco:demo` account starts at CRM
  version zero and repeated imports preserve its status.
- `--demo --offline` is a file-only fixture run in `data/demo/`. It cannot
  populate the service or overwrite the public dataset report.
- Ignored `data/processed/` contains the manifest, cleaned tables, split
  IDs, quarantine ordinals and join outputs. Keep raw and row-level data
  local. The IBM HR mirror declares no repository license. See the
  [analysis](reports/eda.md) for exclusions and scope. No training runs here.

The operator can request `/analytics` with optional `source=all`,
`source=telco` or `source=retail`. The JSON includes chart names and
inline PNGs under `chart_png_base64`. The reviewer receives 403. Missing
or inconsistent report assets give 503. No reports directory is mounted.

## Train and inspect the models

From the repository root in the activated Linux core environment, reuse the
Phase 1 output. The trainer validates the input manifest, canonical CSV hashes
and split memberships before fitting. Restore the frozen files if a digest
differs. The job needs no network access, model downloads or Gemini key.
Use a new training run only when needed. It scores a fixed holdout which
must remain separate from model and threshold selection.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m scripts.train_ml --seed 42
python -m scripts.train_ml --verify
python -m scripts.report_ml
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=180 notebooks/02_ML_Models.ipynb
jupyter nbconvert --to python notebooks/02_ML_Models.ipynb
```

The trainer saves a new directory under `artifacts/ml/` and atomically
replaces the active manifest after fresh-process prediction checks.
Each selected pipeline includes its fitted preprocessing. The bundles
contain local ID-indexed predictors, with no target column. Fold IDs, segment
membership, parity arrays, diagnostic data, digests, versions, selection
and metrics stay beside the pipelines. Keep this directory private. Load
only trusted local joblib artifacts. Restart Uvicorn to promote a new run.

For an existing run, skip fitting and start at `--verify`. The
[notebook](notebooks/02_ML_Models.ipynb) and its [Python export](notebooks/02_ML_Models.py)
can also be run directly from the committed aggregate [results](reports/ml_metrics.json)
and [plots](reports/ml_charts/) without model files. See [ML analysis](reports/ml.md).

## Test and run

```bash
python -m pytest -q tests/phase0
python -m pytest -q tests/phase1
python -m pytest -q tests/phase2
python -m pytest -q
python -m pytest -q --cov=app --cov-report=term-missing
python -m uvicorn app.main:app --host 127.0.0.1 --workers 1 --no-proxy-headers --no-access-log
```

The integration tests create and drop randomly named test databases on the configured local cluster. Without a migration URL these tests skip and database verification stays open. Use one worker for the sliding windows and embedded Qdrant owner. Stop Uvicorn with Ctrl+C and the database with `docker compose stop db`.

From a second activated shell in the same network namespace, check health without putting a key in command history or a URL.

```bash
python - <<'PY'
import httpx
from app.config import Settings

key = Settings().operator_api_key.get_secret_value()
response = httpx.get("http://127.0.0.1:8000/health",
                     headers={"x-api-key": key}, trust_env=False)
print(response.status_code, response.json())
PY
```

Both local roles can read health. No body or query fields are allowed. A migrated database returns HTTP 200 with `status=degraded` while the index is unavailable. The models field reports ready once all three Phase 2 bundles validate. A missing migration, failed probe or failed audit of an otherwise successful request gives 503. Missing or invalid keys give 401. The limit is 30 requests per actor or 30 invalid attempts per client IP in 60 seconds. Excess requests receive 429 and `Retry-After`. The separate five-per-minute generation limit covers document analysis, chat, HyDE search and agent runs. Limits reset on restart.

### Score locally

Use the operator role with JSON bodies up to 2 KiB. Churn supports Telco
records and the isolated demo. Revenue and segment require a retail customer
seen before November 2011. The only supported forecast month is 2011-11-01,
the first month after the final refit window. Earlier dates would use a
model trained with later observations. A well-formed but unavailable record
returns 404. Invalid inputs return 422, the reviewer receives 403, and a
missing or incompatible task bundle gives 503.

```bash
python - <<'PY'
import httpx
from app.config import Settings

headers = {"x-api-key": Settings().operator_api_key.get_secret_value()}
with httpx.Client(base_url="http://127.0.0.1:8000", headers=headers, trust_env=False) as client:
    for task, payload in [
        ("churn", {"customer_id": "telco:demo"}),
        ("revenue", {"customer_id": "retail:12347", "month": "2011-11-01"}),
        ("segment", {"customer_id": "retail:12347"}),
    ]:
        response = client.post("/predict/" + task, json=payload)
        response.raise_for_status()
        print(task, response.json())
PY
```

Use `X-Request-ID` to correlate a response with the sanitized audit record. During database outages a sanitized warning records that persistence failed. The API never accepts query credentials. Public schema and interactive documentation endpoints are disabled.

## Phase 3 · Support ticket triage

Use the same Linux core shell, prepared public data and pinned model cache.
The [ticket report](reports/tickets.md) and [executed notebook](notebooks/03_NLP_Models.ipynb)
contain aggregate evidence. The local bundles include sensitive preprocessing
state and must stay outside Git.

```bash
source .core/bin/activate
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
python -u -m scripts.train_tickets --seed 42 --folds 3 >train-tickets.log 2>&1
python -m scripts.train_tickets --verify
python -m scripts.report_tickets
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=180 notebooks/03_NLP_Models.ipynb
jupyter nbconvert --to python notebooks/03_NLP_Models.ipynb
python notebooks/03_NLP_Models.py
python -m pytest -q tests/phase3
```

Run one training writer. If interrupted, check the PID and tail the ignored
log first. Once stopped, resume in the same environment with
`python -u -m scripts.train_tickets --seed 42 --folds 3 >ticket-resume.log 2>&1`.
The job checks the pinned Bitext data and reproduces the byte-identical
`artifacts/nlp/folds.csv`. A fold of -1 means holdout. Keep the entire
version directory. Each job with a completed `result.json` is reused.
An interrupted transformer job resumes from its latest Trainer checkpoint
under `artifacts/nlp/<version>/{distilbert,balanced}/{fold0,fold1,fold2,refit}/checkpoints/`.
An unfinished short MLP or logistic job restarts independently. Preserve
the selection and holdout receipts. Never load untrusted joblib or training
checkpoints. Restore damaged files from a trusted local copy before resuming.

On a new installation the baseline becomes available after both logistic
fits. The job verifies the selected version in a fresh process before final
promotion. Restart the one-worker API after promotion. Missing or incompatible
ticket artifacts give 503 for this route. With the server on loopback, use
the operator role and 1–4,000 characters of synthetic text.

```bash
python - <<'PY'
import httpx
from app.config import Settings

with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False) as client:
    response = client.post("/predict/ticket",
        headers={"x-api-key": Settings().operator_api_key.get_secret_value()},
        json={"text": "Name: Demo User. Urgent refund of INR 500 by 2026-12-31."})
    response.raise_for_status()
    print(response.json())
PY
```

Category and intent use independent models. Priority, sentiment and
entity spans are rules. Person values are masked. ISO dates and currency
amounts are returned as specified in the contract. Avoid real personal
information. No ticket is written to the business database.

## Phase 4 · Structured document analysis

Use the existing Linux core shell and PostgreSQL. Apply migration 002 and
warm the tokenizer once from the repository root. The first tokenizer
setup may fetch its public vocabulary. Keep the cache under ignored artifacts.

```bash
source .core/bin/activate
python -m scripts.migrate
export TIKTOKEN_CACHE_DIR=artifacts/tiktoken
python -c 'import tiktoken; tiktoken.get_encoding("cl100k_base")'
python -m pytest -q tests/phase4
python -m pytest -q
python -m pytest -q --cov=app --cov-report=term-missing
```

Tests mock Gemini. For actual use verify the project shows **Free** in
[AI Studio](https://aistudio.google.com/) with no linked billing or paid
credits and check [current model availability and pricing](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite).
Use only a confirmed free-tier key. Never enable billing or paid fallback.
Set the following in the ignored local `.env`. Restart the single worker
after changes. Clear confirmation when changing projects, keys or models,
or when pricing or quota is uncertain. A configured health field indicates
presence of the key and model. It cannot establish quota or billing status.

|Setting|Use|
|---|---|
|`GEMINI_API_KEY`|Private key for the verified free project|
|`GEMINI_MODEL`|Only `gemini-3.1-flash-lite` has been reviewed|
|`GEMINI_INPUT_USD_PER_MILLION`, `GEMINI_OUTPUT_USD_PER_MILLION`|Both 0 only after verification|
|`GEMINI_PRICE_VERSION`|Non-secret review tag such as `free-2027-01-01`|
|`GEMINI_FREE_TIER_CONFIRMED`|Defaults to false. Set true only after the checks above.|
|`GEMINI_TEMPERATURE`, `GEMINI_TOP_P`|Defaults 0.1 and 0.9|
|`GEMINI_MAX_OUTPUT_TOKENS`, `GEMINI_TIMEOUT_SECONDS`|Defaults 1536 and 12. Total deadline 30 seconds.|

The following **live** example consumes free quota. Use only synthetic
or sanitized documents. The application does not store the original text.
Use `kind="evaluation"` for employee feedback. For PDF input use multipart
fields `kind`, `required_skills` as a JSON array string and `file` as a PDF
with a text layer up to 5 MiB. Use one input format per call.

```bash
python - <<'PY'
import httpx
from app.config import Settings

with httpx.Client(base_url="http://127.0.0.1:8000", timeout=35, trust_env=False) as client:
    response = client.post("/analyze/document",
        headers={"x-api-key": Settings().operator_api_key.get_secret_value()},
        json={"kind": "resume", "text": "Built Python ETL", "required_skills": ["Python", "SQL"]})
    print(response.status_code, response.json())
PY
```

Inputs allow 1–12,000 characters and up to 20 skills. The conservative
12,000-token request budget can reject long documents before the character
limit. A 409 indicates a budget or free-tier gate, 422 an invalid input
or scan, 429 throttling, 502 unavailable or invalid model output and 503
missing configuration or dependencies. Match the request ID to usage
and audit rows. Scores measure explicit skill coverage only. Human review
is required. See [examples and limitations](reports/document_analysis.md)
and the [transformer brief](reports/transformer.md).

## Phase 5 · Knowledge assistant

Use the Linux core environment, migrated PostgreSQL, model caches from
Install and the Phase 4 tokenizer. Keep the reviewed free-tier settings
for generation. Local indexing and ordinary search need no Gemini calls.
Use a single worker and run the following from the repository root.

```bash
source .core/bin/activate
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=3
python -m scripts.migrate
python -m scripts.build_corpus
python -m uvicorn app.main:app --host 127.0.0.1 --workers 1 --no-proxy-headers --no-access-log
```

In another shell of the same environment run `python -m scripts.index_corpus`.
It reads the operator credential locally, submits the 50 manifest files to
`POST /documents/ingest` and waits on rate limits. Repeating ingestion
returns duplicate receipts. Stop Uvicorn with Ctrl+C before the next
commands. Each offline process must own the embedded store exclusively.

```bash
python -m scripts.benchmark_retrieval
python -m pytest -q tests/phase5
python -m pytest -q
python -m pytest -q --cov=app --cov-report=term-missing
```

Keep `RAG_MIN_LOGIT` blank for the generation-specific calibration.
The [retrieval report](reports/retrieval.md) explains the scores and
failure modes. Only with permission and confirmed free quota, use
`python -m scripts.export_answers --limit 1` for a first live case and
`python -m scripts.export_answers` to resume. Each command starts and
stops its own loopback service. Successful cases stay in ignored
`reports/answers.jsonl`. Use `python -m scripts.verify_knowledge` on
the completed local export with the same database and configuration
to verify all 20 sessions without further provider traffic.

Restart the single worker for interactive use. Send the operator key
as the server-side `x-api-key` header. For `POST /search` try
`{"query":"IT-HAN-100 handover","mode":"hybrid","k":4}` or set mode
to `vector`. For `POST /chat` send
`{"message":"How much annual leave do full-time staff receive?"}`.
Read SSE until done or error. Send the returned `session_id` on follow-up
turns and use `GET /sessions/{session_id}/messages` to restore history.
Adding `"hyde":true` to hybrid search or chat enables an extra metered
generation. Leave it disabled to conserve quota. See the [wire examples](docs/05_API_CONTRACTS.md).

## Phase 6 · Business operations

Use the existing CPU-only core environment and PostgreSQL. Keep the
Phase 5 model caches, index and 20-answer checkpoint. No training,
reindexing or answer generation is needed. Stop the single worker before
running the opt-in evidence test, which reads the existing index and uses
a disposable test database. The configured test role needs database
creation privileges. The application uses the restricted runtime role.

```bash
source .core/bin/activate
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=1
python -m scripts.migrate
AGENT_EVIDENCE=1 python -m pytest -q tests/phase6/test_agent_evidence.py
python -m pytest -q tests/phase6 -k approval
python -m pytest -q tests/phase6
python -m pytest -q
python -m pytest -q --cov=app --cov-report=term-missing
python -m uvicorn app.main:app --host 127.0.0.1 --workers 1 --no-proxy-headers --no-access-log
```

Use the reviewed free-tier configuration for live planning. Check quota
first. No Gemini calls are needed to inspect [the recorded live run](reports/agent_live.json).
The separate `python -m scripts.verify_agent_live` probe refuses to
overwrite that result. The tests use scripted planners. Local read tools
default to a 15-second timeout via `AGENT_TOOL_TIMEOUT_SECONDS`. Each
run has 15 decisions, 12,000 aggregate tokens and a USD 0 ceiling.

Send the role-specific key only in the `x-api-key` header on loopback.
Keep the reviewer credential outside planner inputs. The following
examples describe a synthetic workflow. Approval commits a local mock
effect, so inspect the stored payload and version before deciding.

1. As operator, stream `POST /agent/run` with
   `{"goal":"Check churn for telco:demo and propose CRM review"}`.
   Save the run ID and read until pending, done or error.
2. As reviewer, inspect `GET /agent/actions?state=pending` and the exact
   payload. Use `POST /agent/approve/{action_id}` with
   `{"decision":"reject","comment":"Needs review"}` or
   `{"decision":"approve"}`. Each action expires after ten minutes.
3. An approved action makes the run resumable. As operator, send only
   `{"run_id":"<UUID>"}` to the run endpoint. A second effect requires
   a new decision. After interruption inspect `GET /agent/runs/{run_id}`
   before proceeding. Never replay a write. Decode the terminal report
   string as JSON.

For mock email use a fictional alias such as `demo-care`. There is no
external delivery. See the [agent report](reports/agent.md), [schema
catalog](reports/agent_tools.json) and [approval evidence](reports/hitl_verification.md).

## Docker Desktop with no Ubuntu distribution

For this checkout the Linux shell is inside `yoho-p0-python`. Its project mount is `/work`, with separate Docker volumes for `.core` and `.eval`. The generated URLs use `db:5432` on the Compose network. Run Compose on the Windows host. To resume after stopping the containers, use PowerShell from the repository root.

```powershell
docker compose up -d --wait db
docker start yoho-p0-python
docker exec -it yoho-p0-python bash
```

Inside the container activate the core environment and use the commands above. Use a second `docker exec` shell for loopback checks. The container does not publish the API to the Windows host.

To reproduce this alternative on a fresh Windows checkout, create the Python container first, run the install commands inside it and initialize with `python -m scripts.init_env --compose-network` **once**. Start Compose on the host and attach the Python container before migrating.

```powershell
docker run -d --name yoho-p0-python -v "${PWD}:/work" -w /work -v yoho-p0-core:/work/.core -v yoho-p0-eval:/work/.eval python:3.11-slim sleep infinity
docker exec -it yoho-p0-python bash
# After installing and initializing .env, exit bash and run on the host
docker compose up -d --wait db
$network = docker inspect (docker compose ps -q db) --format '{{.HostConfig.NetworkMode}}'
docker network connect $network yoho-p0-python
docker exec -it yoho-p0-python bash
```
