# Aron Knowledge Base

**LangChain · PostgreSQL/pgvector · Python · FastAPI**

A small, reproducible internal knowledge-base RAG engineering sample. It indexes fictional operations documents, retrieves relevant excerpts, and returns source-linked answers. It is a portfolio prototype, not a production deployment or previous client engagement.

사내 운영 문서를 기반으로 질의응답하는 RAG 데모입니다. API 키 없이도 실제 벡터 DB 검색, REST API, 근거 검증 및 실패 경로를 재현할 수 있습니다.

## Verification

**20/20 tests passed**, including 5 tests against real PostgreSQL 16.2 with pgvector 0.6.2, and an OpenAI adapter HTTP fixture test. **10/10 labeled sample questions passed** (8 relevant questions and 2 unrelated questions). See [verification details](VERIFICATION.md). These are small synthetic cases, not a general LLM accuracy claim. The PostgreSQL 18 Docker configuration is provided but was not executed in the verification environment.

## Architecture

```mermaid
flowchart LR
    A[Sample JSON documents] --> B[Validate and chunk]
    B --> C[Embedding]
    C --> D[(pgvector)]
    Q[Question via CLI or REST] --> E[Query embedding]
    E --> D
    D --> F[Cosine retrieval and threshold]
    F --> G[LangChain LCEL]
    G --> H[Extractive baseline or opt-in LLM]
    H --> I[Validate citation IDs]
    I --> J[Answer with evidence or abstention]
```

- Deterministic 512-dimensional lexical embeddings for repeatable no-API tests; OpenAI and Ollama embeddings are optional.
- Native pgvector cosine search using parameterized psycopg queries. Atomic collection replacement, stable chunk identifiers, collection isolation by embedding configuration and dimension validation.
- LangChain LCEL orchestration, prompt templates and model adapters. The baseline returns an exact source excerpt; it never pretends to be a generated answer.
- Threshold-based abstention; citation IDs must refer to retrieved excerpts. Malformed/missing citations fail closed. Citation validation does **not** prove every model-generated claim is supported.
- FastAPI with a local browser interface, interactive OpenAPI docs and request validation.

## 1. Run without an API key or database

Requirements: Python 3.12 recommended. From the repository root:

```bash
cd demos/rag-knowledge-base
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m rag_demo ask "백업 보관 기간은?"
python -m rag_demo eval
python -m unittest discover -s tests -v
uvicorn rag_demo.api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 for the question-and-evidence UI and http://127.0.0.1:8000/docs for API documentation. The default backend is memory, not pgvector; the DB integration tests are explicitly skipped unless a test database is configured. The optional adapter test requires the model dependencies.

```bash
curl -s http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"백업 보관 기간은?","k":3}'
```

Example response (excerpt): `{"backend":"memory","mode":"extractive","abstained":false,"sources":[{"id":"S1","chunk_id":"backup:0", ...}]}`. The real response also contains the answer and exact document excerpt with cosine score.

## 2. Run with PostgreSQL 18 + pgvector (Docker)

Docker and Docker Compose required. Local demo credentials only; the database listens on loopback.

```bash
docker compose up -d --wait
export DATABASE_URL='postgresql://ragdemo:local-demo-only@localhost:5433/ragdemo'
export RAG_BACKEND=postgres
export RAG_MODE=extractive
export RAG_EMBEDDINGS=hash
python -m rag_demo seed
python -m rag_demo eval
TEST_DATABASE_URL="$DATABASE_URL" python -m unittest discover -s tests -v
uvicorn rag_demo.api:app --host 127.0.0.1 --port 8000
```

The seed command replaces only the selected demo collection, within one transaction. It creates the extension and schema when needed; use a dedicated **local** demo or test database with extension-creation privileges. Never point it at production data. `docker compose down` stops the database while retaining its volume.

### Reproduce the real integration test without Docker (Linux)

```bash
python -m pip install -r requirements-models.txt
python -m pip install pgserver==0.1.4
python scripts/verify_embedded.py
```

This creates and deletes an isolated temporary database using the wheel's included PostgreSQL 16 and pgvector binaries; uses localhost only. It is a test convenience, not a production database dependency. See the exact tested versions in [VERIFICATION.md](VERIFICATION.md). For other platforms, use Docker.

## 3. Optional local or hosted LLM

Install `python -m pip install -r requirements-models.txt`. Model providers are **explicit opt-in**, with no paid API call in the default mode.

**Ollama (local):** run Ollama and pull the models (for example `ollama pull qwen3:8b` and `ollama pull nomic-embed-text`).

```bash
export RAG_MODE=ollama RAG_EMBEDDINGS=ollama
export RAG_CHAT_MODEL=qwen3:8b RAG_EMBED_MODEL=nomic-embed-text RAG_VECTOR_DIM=768
python -m rag_demo seed  # required after embedding changes when using postgres
python -m rag_demo ask "관리자 권한 승인 조건은?"
```

**OpenAI (remote; API billing may apply):** supply your own key securely as `OPENAI_API_KEY` in the environment, never commit it. Then:

```bash
export RAG_MODE=openai RAG_EMBEDDINGS=openai
export RAG_CHAT_MODEL=gpt-4.1-mini RAG_EMBED_MODEL=text-embedding-3-small RAG_VECTOR_DIM=1536
python -m rag_demo seed
python -m rag_demo ask "관리자 권한 승인 조건은?"
```

Only use documents you are authorized to send to the selected provider. Keep provider/model/dimensions consistent between ingestion and queries. The score threshold is configurable via `RAG_THRESHOLD`; tune it on a separate evaluation dataset for semantic models. A real model endpoint was **not** called during verification. The OpenAI request/response adapter was tested with in-process HTTP fixtures; the Ollama adapter is configured but not live-tested.

## Scope and limitations

- Eight fictional bilingual sample documents; JSON ingestion only. No client data, secrets or actual business records.
- Exact cosine scan is appropriate for this tiny corpus; production requires evaluation, an index (e.g. HNSW), and scale/load tests.
- No auth, multi-tenant authorization, streaming, model quality benchmark, rate limiting or hardened deployment. Bind only to localhost.
- The hash baseline does not understand paraphrases like a learned embedding model. Passing the sample questions proves neither retrieval accuracy on arbitrary documents nor LLM factual correctness.
- No agent tools or external side effects. The prompt instructs the model to treat retrieved text as untrusted, but prompt injection mitigation is not exhaustive.
- AI-assisted development; implementation and verified test results are provided for technical review.

## References

- [LangChain Python integration docs](https://docs.langchain.com/oss/python/integrations/vectorstores)
- [pgvector](https://github.com/pgvector/pgvector)
- [LangChain Postgres](https://github.com/langchain-ai/langchain-postgres) — reviewed current integration API; this sample intentionally uses direct SQL to demonstrate explicit transactional ingestion and native cosine search.
- [pgserver](https://pypi.org/project/pgserver/) — isolated embedded database test runner dependency.
