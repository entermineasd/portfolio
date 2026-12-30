# Verification report — 2026-12-30

This report reflects commands actually executed against the demo. No real provider requests or client records were used.

| Test category | Result |
|---|---:|
| Core/REST/LangChain pipeline tests | 14/14 |
| Real PostgreSQL/pgvector integration tests | 5/5 |
| OpenAI HTTP fixture (chat + embeddings) | 1/1 |
| Total unittest methods | **20/20 passed** |
| Labeled retrieval/abstention evaluation (same toy corpus) | **10/10 passed** |

Environment: Python 3.12.16, PostgreSQL 16.2, pgvector 0.6.2, langchain-core 1.9.8, psycopg 3.3.11, FastAPI 0.141.1, langchain-openai 1.8.11. A disposable PostgreSQL process was started directly from the pgserver 0.1.4 bundled binaries over loopback TCP. The test runner terminated it after execution.

## Actual command/result

```text
$ python scripts/verify_embedded.py
PostgreSQL version: 16.2
pgvector version: 0.6.2
...
Ran 20 tests in 1.814s
OK
{"status": "seeded", "backend": "postgres"}
{
  "backend": "postgres",
  "mode": "extractive",
  "passed": 10,
  "total": 10,
  ...
}
```

The five DB tests exercise:
1. Real vector extension and all labeled queries.
2. Transaction rollback after a failed duplicate-key insertion.
3. Parameterized query input containing SQL-like text.
4. REST API against the PostgreSQL backend.
5. Idempotent reseeding and collection isolation.

## Sample actual output (selected fields)

```json
{
  "question": "백업 보관 기간은?",
  "backend": "postgres",
  "mode": "extractive",
  "abstained": false,
  "sources": [
    {
      "id": "S1",
      "chunk_id": "backup:0",
      "title": "백업 및 복구 / Backup and recovery",
      "score": 0.27564
    }
  ]
}
```

The actual answer included the verbatim excerpt: “백업 보관 기간은 30일이다.”

## Not verified

- PostgreSQL 18 Docker image startup on the target machine (configuration supplied).
- Live OpenAI/Claude/Ollama model-generated output, semantic embedding quality, latency, cost, or production infrastructure.
- A general retrieval benchmark, load test or security audit. The 10 examples are hand-authored against the sample corpus and cannot establish real-world accuracy.
- Browser visual cross-platform QA. API responses and HTML serving were tested via FastAPI TestClient.

The OpenAI fixture test used mock HTTP responses with a made-up fixture key and never contacted OpenAI. This is an independently built, AI-assisted technical portfolio demonstration, not paid professional experience.
