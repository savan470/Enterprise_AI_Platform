# Progress ledger

Integrated planning baseline `c6476f1`. Phase 0 is complete locally. No later phase has started.

|Phase|State|Branch / PR|Commands and evidence|Next gate|
|---|---|---|---|---|
|0 foundation|R01 and R02 pass locally|feat/0-foundation · PR pending|[Test results](../reports/release.md) and setup below|Integrate branch and confirm source access|
|1 data|Unstarted|—|—|Doc 07 phase 1|
|2 models|Unstarted|—|—|Doc 07 phase 2|
|3 tickets|Unstarted|—|—|Doc 07 phase 3|
|4 documents|Unstarted|—|—|Doc 07 phase 4|
|5 knowledge|Unstarted|—|—|Doc 07 phase 5|
|6 operations|Unstarted|—|—|Doc 07 phase 6|
|7 dashboard|Unstarted|—|—|Doc 07 phase 7|
|8 release|Unstarted|—|—|Doc 07 phase 8|

## Phase 0 · 2027-01-01 UTC

- Started on clean `master` with no app, test or migration files. Ran
  `git switch -c feat/0-foundation`. [Setup](../README.md) documents the Linux
  and Docker Desktop paths. The service exposes only `GET /health`.
- Ran `python3.11 -m pip install uv==0.13.15`, `uv venv --python 3.11 .core`
  and `uv venv --python 3.11 .eval` in Linux CPython 3.11.18. Copied
  `docs/cpu.lock` to `requirements.txt` unchanged and compared SHA-256 hashes.
  Activated with `. .core/bin/activate`. Ran
  `uv pip sync --torch-backend cpu requirements.txt` and `uv pip check`
  (135 compatible), then `uv pip sync --python .eval/bin/python docs/eval.lock`
  and `uv pip check --python .eval/bin/python` (90 compatible). Setup shell
  PID 54 exited successfully. Ignored logs are `core-sync.log` and `eval-sync.log`.
- Imported CPU Torch 2.8.0+cpu, sklearn, XGBoost, Qdrant, google.genai,
  SentenceTransformer, CrossEncoder and Trainer. Opened and closed a disposable
  embedded Qdrant path. Imported Faithfulness, LangchainLLMWrapper and
  ChatGoogleGenerativeAI separately in `.eval`.
- Ran `HF_HUB_DISABLE_XET=1 python -m scripts.cache_models` (shell PID 131,
  ignored `models.log`, exit 0). All three [pinned snapshots](../scripts/cache_models.py)
  reported cached. SHA-256 of each local safetensors file matched its cache
  blob name. No model was executed. No Gemini key or approved price settings
  were configured, so the conditional live probe remains open.
- `python -m scripts.init_env --compose-network` generated ignored local settings.
  `docker compose up -d db` initially hit a Windows port reservation. After
  switching to 15432, `docker compose up -d --wait db` reported healthy.
  `postgres:16` image digest from `docker image inspect` was
  `sha256:9e2cf6287f25c3151f4c9421ccce2b17f3e60061c111a29165e0d2cdd9ff0a97`.
  `docker compose up -d db` followed by `python -m scripts.migrate` applied
  001 and a repeat reported `Schema current`.
- Final `python -m pytest -q tests/phase0`, `python -m pytest -q` and
  `python -m pytest -q --cov=app --cov-report=term-missing` each passed
  20 tests with zero skips and one warning. See [measured coverage and
  Uvicorn smoke](../reports/release.md). `git check-ignore` confirmed the local
  env, caches, virtual environments, coverage and setup logs are excluded.
- Reviewed `git diff --cached` and ran `git diff --cached --check` with no
  whitespace errors. The index contained no local environment or artifact
  files. A value comparison against the generated local settings found no
  matches in the staged diff. The template contained only blank assignments.

### PR log

**Pending · feat/0-foundation · R01, R02** — Bootstrap a protected local
service. Adds reproducible CPU and evaluation setup, a PostgreSQL migration,
two-role health, request limits, sanitized audit and isolated tests. All
20 checks pass. [Open items](12_KNOWN_ISSUES.md) include the conditional
Gemini probe and TestClient warning. No push or PR creation was authorized.
