"""Run against a real PostgreSQL server containing pgvector; never silently substitute memory."""
import json
import os
import unittest
import uuid
from pathlib import Path

from rag_demo.core import Chunk, DIM, HashEmbeddings, ExtractiveGenerator, RAG, load_chunks
from rag_demo.postgres import PostgresStore

@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "Set TEST_DATABASE_URL for actual pgvector integration")
class PgVectorIntegration(unittest.TestCase):
    def setUp(self):
        self.dsn = os.environ["TEST_DATABASE_URL"]
        self.namespace = "test-" + uuid.uuid4().hex
        self.store = PostgresStore(self.dsn, HashEmbeddings(), DIM, self.namespace)
        self.chunks = load_chunks()
        self.store.replace(self.chunks)

    def tearDown(self):
        import psycopg
        with psycopg.connect(self.dsn) as conn:
            conn.execute("DELETE FROM aron_rag_chunks WHERE collection = %s", (self.namespace,))

    def test_actual_vector_extension_and_all_cases(self):
        import psycopg
        with psycopg.connect(self.dsn) as conn:
            self.assertIsNotNone(conn.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone())
        rag = RAG(self.store, ExtractiveGenerator(), backend="postgres")
        cases = json.loads((Path(__file__).parents[1] / "data" / "eval.json").read_text())
        for case in cases:
            with self.subTest(question=case["question"]):
                response = rag.ask(case["question"])
                if case["expected"] is None:
                    self.assertTrue(response["abstained"])
                else:
                    self.assertEqual(response["sources"][0]["chunk_id"].split(":")[0], case["expected"])
                    self.assertEqual(response["backend"], "postgres")

    def test_reseed_idempotent_and_isolated(self):
        import psycopg
        self.store.replace(self.chunks)
        with psycopg.connect(self.dsn) as conn:
            count = conn.execute("SELECT count(*) FROM aron_rag_chunks WHERE collection=%s", (self.namespace,)).fetchone()[0]
        self.assertEqual(count, len(self.chunks))
        other = PostgresStore(self.dsn, HashEmbeddings(), DIM, self.namespace + "-other")
        try:
            other.replace([Chunk("other:0", "zebra", "zebra")])
            self.assertTrue(all(hit.chunk.id != "other:0" for hit in self.store.search("zebra", 8)))
        finally:
            with psycopg.connect(self.dsn) as conn:
                conn.execute("DELETE FROM aron_rag_chunks WHERE collection=%s", (other.collection,))

    def test_failed_replacement_keeps_existing_rows(self):
        bad = [Chunk("duplicate:0", "one", "one"), Chunk("duplicate:0", "two", "two")]
        with self.assertRaises(Exception):
            self.store.replace(bad)
        self.assertEqual(self.store.search("백업 보관 기간", 1)[0].chunk.id, "backup:0")

    def test_parameterized_query_input(self):
        self.store.search("'; DROP TABLE aron_rag_chunks; --", 3)
        self.assertEqual(self.store.search("백업 보관 기간", 1)[0].chunk.id, "backup:0")

    def test_postgres_api_roundtrip(self):
        from fastapi.testclient import TestClient
        from rag_demo.api import create_app
        rag = RAG(self.store, ExtractiveGenerator(), backend="postgres")
        with TestClient(create_app(rag)) as client:
            response = client.post("/ask", json={"question":"감사 로그 보관 기간은?"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["backend"], "postgres")
            self.assertEqual(response.json()["sources"][0]["chunk_id"], "audit:0")
