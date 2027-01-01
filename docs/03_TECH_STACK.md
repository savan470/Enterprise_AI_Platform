# Frozen baseline

**Permanent Phase 4 budget override.** Ryzen 7 5800HS, eight cores and
16 threads, 15.4 GiB host and 7.46 GiB container. Keep the pinned CPU
stack, local embeddings and local retrieval. Do not add CUDA, DirectML
or ROCm. Use only confirmed free Gemini access with a zero USD cap and
no paid fallback, billing changes or unnecessary probes. Limit Codex use
and provider traffic. Demonstrations must be synthetic or sanitized.
The earlier probe and quota assumptions below are historical.

Linux x86-64 or Ubuntu under WSL, Python 3.11, uv 0.13.15 for repeatable venv and pip operations. Bootstrap 5.3 local distribution with license. PostgreSQL 16 in Compose with persistent volume and localhost binding. Record actual image digest at setup. Embedded Qdrant via qdrant-client avoids a second server. Single FastAPI process with Pydantic 2, psycopg 3 and vanilla JS fetch. No Redis, task broker or client build. Use a custom typed ReAct loop because eight bounded tools, one pause state and one database are easier to test directly than a second checkpoint framework. Revisit LangGraph for concurrent durable workflows.

Pandas, NumPy, openpyxl, Matplotlib, sklearn and XGBoost for offline jobs. CPU Torch 2.8.0, Transformers 4.49.0 and sentence-transformers 3.4.1 share one environment. rank-bm25 plus local fusion. Use google-genai async Gemini adapter for both structured and streamed work. Select an available low-cost Flash model supporting the required methods with a live two-call probe and freeze its ID before use. No free quota assumed. Evaluation uses RAGAS 0.2.15, LangchainLLMWrapper and ChatGoogleGenerativeAI in a separate environment to isolate provider dependencies. LangChain is confined to evaluation.

## Phase 0 commands from repository root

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

The CPU index flag is required for the +cpu pin. Use the same commands in README. To regenerate intentionally use uv pip compile --python-version 3.11 --torch-backend cpu docs/core.in -o docs/cpu.lock and compile docs/eval.in separately without the torch flag. Review changes before replacing requirements.txt. Record exact model repository revisions and dataset hashes. Never enable remote model code.

**Verification performed during planning** — resolved and installed both lock files in isolated CPython 3.11.18 Linux environments. uv pip check passed for 135 core and 90 evaluation packages. Imported FastAPI, psycopg, Qdrant client, Torch, XGBoost, sklearn, tiktoken, rank_bm25, Matplotlib, pandas, google.genai, SentenceTransformer, CrossEncoder, Trainer, Faithfulness and both evaluation wrappers. An initial PyArrow 27 import failed with NumPy 1.26.4. Pinning PyArrow 19.0.1 and datasets 3.6.0 resolved it. No live service, weight download, training, inference or RAGAS run was verified.

References — [sentence-transformers](https://pypi.org/project/sentence-transformers/3.4.1/), [Google SDK](https://pypi.org/project/google-genai/), [RAGAS faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/). Lock files record versions, not security attestations. Review advisories before exposure outside localhost.
