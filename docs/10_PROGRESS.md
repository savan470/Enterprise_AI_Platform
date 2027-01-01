# Progress ledger

Integrated planning baseline `c6476f1`. Phase 0 merged at `2e40d7f`.

|Phase|State|Branch / PR|Commands and evidence|Next gate|
|---|---|---|---|---|
|0 foundation|R01 and R02 integrated|feat/0-foundation · [PR #1](https://github.com/savan470/Enterprise_AI_Platform/pull/1)|[Test results](../reports/release.md) and setup below|Complete|
|1 data|R03–R05 pass locally|feat/1-data · PR pending|[Analysis](../reports/eda.md) and [verification](../reports/release.md)|Review and integrate before Phase 2|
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

**Merged · feat/0-foundation · R01, R02** — Bootstrap a protected local
service. Adds reproducible CPU and evaluation setup, a PostgreSQL migration,
two-role health, request limits, sanitized audit and isolated tests. All
20 checks pass. [Open items](12_KNOWN_ISSUES.md) include the conditional
Gemini probe and TestClient warning.

## Integration and Phase 1 · 2027-01-01 UTC

Verified `origin` as `savan470/Enterprise_AI_Platform` via GitHub and
`git ls-remote`. Checked both reachable commits against local credential values,
key patterns and sensitive paths. The remote was empty with default branch main.
Pushed `c6476f1` as main, then `git push -u origin feat/0-foundation`.
Created [PR #1](https://github.com/savan470/Enterprise_AI_Platform/pull/1).
No GitHub check runs, statuses or branch protection were configured. Local
foundation and regression runs each passed 20 tests. Merged the verified
head `2396ee9` via GitHub. Ran `git switch --track origin/main`,
`git pull --ff-only origin main` and `git switch -c feat/1-data` at
`2e40d7f15614b1e09aa03d948a6e782036dcf3f6`.

- Validated public repository revisions and terms. Original UCI transfers
  were stopped after checking the workbook mirror against its archive.
  [Source receipts](../reports/sources.json) give URLs, fetch times, sizes,
  SHA-256 hashes, licenses and required fields. The ignored manifest adds
  seed, exclusion counts, task freshness and join evidence.
- Ran `python -m scripts.prepare --seed 42` in the existing Linux core environment.
  The first import (shell PID 714) exposed four sub-penny rows. After a targeted
  rollback of those generated rows, moved the eligibility check to the
  database price scale and reran preparation (shell PID 1030, ignored
  `prepare.log`). The fresh live REST flag affects only the isolated ticket.
  No demo substitution. See [decisions](11_DECISIONS.md).
- Ran `jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=240 notebooks/eda.ipynb`
  and `jupyter nbconvert --to python notebooks/eda.ipynb`. The
  [notebook](../notebooks/eda.ipynb) uses the same report code as the CLI.
  [Export](../notebooks/eda.py) and [five charts](../reports/charts/) accompany
  the aggregate report. The ignored notebook log is `notebook.log`.
  After trimming nbconvert's extra final blank line, `python notebooks/eda.py`
  reproduced all five embedded PNGs byte for byte (`export-check.log`).
  The Git index scan covered 75 paths and found no generated credentials,
  key patterns or private snapshot files.
- Final `python -m pytest -q tests/phase0` and `python -m pytest -q tests/phase1`
  passed 20 each. `python -m pytest -q` and
  `python -m pytest -q --cov=app --cov-report=term-missing` each passed 40
  with zero skips, one TestClient warning and 99% measured statement coverage.
  Verified `python -m scripts.prepare --seed 42 --demo --offline` separately.
  Loopback smoke confirmed the live service still served public totals and
  all five PNGs after the demo fixture run.

### Phase 1 PR summary · pending

**feat/1-data · R03–R05** — Download and validate four pinned public inputs.
Normalize and reconcile independent populations, publish PostgreSQL tables
transactionally, render the analysis and expose operator-only `GET /analytics`.
[Tests](../reports/release.md) include malformed data, replay, rollback,
transient REST failures, access control and chart integrity. See the
[mirror and licensing caveats](12_KNOWN_ISSUES.md). Publication authorization
covered Phase 0 only.
