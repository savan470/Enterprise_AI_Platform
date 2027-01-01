# Yoho customer intelligence · Phase 0

This branch supplies one protected endpoint, `GET /health`, and the initial PostgreSQL schema. It has no training, indexing, provider requests or business actions. See the [architecture](docs/02_SYSTEM_DESIGN.md), [contract](docs/05_API_CONTRACTS.md) and [handoff](docs/13_HANDOFF.md).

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

## Test and run

```bash
python -m pytest -q tests/phase0
python -m pytest -q
python -m pytest -q --cov=app --cov-report=term-missing
python -m uvicorn app.main:app --host 127.0.0.1 --workers 1 --no-proxy-headers --no-access-log
```

The integration tests create and drop randomly named test databases on the configured local cluster. Without a migration URL these tests skip and database verification stays open. Use one worker for the sliding windows and future embedded Qdrant owner. Stop Uvicorn with Ctrl+C and the database with `docker compose stop db`.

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

Both local roles can read health. No body or query fields are allowed. A migrated database returns HTTP 200 with `status=degraded` while models and the index are unavailable. A missing migration, failed probe or failed audit of an otherwise successful request gives 503. Missing or invalid keys give 401. The limit is 30 requests per actor or 30 invalid attempts per client IP in 60 seconds. Excess requests receive 429 and `Retry-After`. The separate five-per-minute generation limit is for later routes. Limits reset on restart.

Use `X-Request-ID` to correlate a response with the sanitized audit record. During database outages a sanitized warning records that persistence failed. The API never accepts query credentials. Public schema and interactive documentation endpoints are disabled.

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
