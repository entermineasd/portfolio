import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from rag_demo.api import create_app
from rag_demo.config import make_rag
from rag_demo.core import (Chunk, DIM, HashEmbeddings, MemoryStore, RAG,
                           ExtractiveGenerator, LangChainGenerator, checked_vector, load_chunks)


class RagTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore(HashEmbeddings(), DIM)
        self.store.replace(load_chunks())
        self.rag = RAG(self.store, ExtractiveGenerator())

    def test_all_labeled_cases(self):
        cases = json.loads((Path(__file__).parents[1] / "data" / "eval.json").read_text())
        for case in cases:
            with self.subTest(question=case["question"]):
                answer = self.rag.ask(case["question"])
                if case["expected"] is None:
                    self.assertTrue(answer["abstained"])
                else:
                    self.assertFalse(answer["abstained"])
                    self.assertEqual(answer["sources"][0]["chunk_id"].split(":")[0], case["expected"])
                    self.assertEqual(answer["answer"], answer["sources"][0]["excerpt"])

    def test_embedding_deterministic_and_normalized(self):
        embed = HashEmbeddings()
        vec = embed.embed_query("백업 retention")
        self.assertEqual(vec, embed.embed_query("백업 retention"))
        self.assertAlmostEqual(sum(v*v for v in vec), 1.0)
        self.assertEqual(len(vec), DIM)

    def test_invalid_vectors(self):
        for vector in ([0.0]*DIM, [float("nan")]*DIM, [1]):
            with self.subTest(vector_len=len(vector)), self.assertRaises(ValueError):
                checked_vector(vector, DIM)

    def test_replace_removes_old(self):
        self.store.replace([Chunk("new:0", "Novel document", "Novel term zebra")])
        self.assertEqual(len(self.store.rows), 1)
        self.assertEqual(self.store.search("zebra", 1)[0].chunk.id, "new:0")

    def test_invalid_question_and_k(self):
        for question, k in [(" ", 3), ("x" * 2001, 3), ("hello", 9)]:
            with self.assertRaises(ValueError):
                self.rag.ask(question, k)

    def test_unknown_citation_fails_closed(self):
        generator = lambda q, sources: {"answer": "fabrication", "citations": ["S99"]}
        self.assertTrue(RAG(self.store, generator).ask("백업 보관 기간")["abstained"])

    def test_unhashable_citation_fails_closed(self):
        generator = lambda q, sources: {"answer": "fabrication", "citations": [{}]}
        self.assertTrue(RAG(self.store, generator).ask("백업 보관 기간")["abstained"])

    def test_no_evidence_skips_generator(self):
        def forbidden(*args):
            self.fail("Generator must not be called without evidence")
        self.assertTrue(RAG(self.store, forbidden).ask("How far away is Neptune?")["abstained"])

    def test_real_langchain_prompt_pipeline_with_fake_model(self):
        model = FakeListChatModel(responses=['{"answer":"백업은 30일 보관됩니다.","citations":["S1"]}'])
        response = RAG(self.store, LangChainGenerator(model), mode="test-fake-model").ask("백업 보관 기간")
        self.assertFalse(response["abstained"])
        self.assertEqual(response["sources"][0]["chunk_id"], "backup:0")
        self.assertEqual(response["mode"], "test-fake-model")

    def test_langchain_invalid_json(self):
        generator = LangChainGenerator(FakeListChatModel(responses=["not JSON"]))
        self.assertTrue(RAG(self.store, generator).ask("백업 보관 기간")["abstained"])

    def test_chunk_overlap_and_duplicate_rejection(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "docs.json"
            doc = {"id":"sample", "title":"Example", "text":"abcdefghijklmno"}
            path.write_text(json.dumps([doc]))
            chunks = load_chunks(path, size=8, overlap=3)
            self.assertEqual([c.text for c in chunks], ["abcdefgh", "fghijklm", "klmno"])
            path.write_text(json.dumps([doc, doc]))
            with self.assertRaises(ValueError):
                load_chunks(path)

    def test_api_success_validation_and_liveness(self):
        with TestClient(create_app(self.rag)) as client:
            self.assertEqual(client.get("/health").json()["backend"], "memory")
            response = client.post("/ask", json={"question":"백업 보관 기간"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["sources"][0]["chunk_id"], "backup:0")
            self.assertEqual(client.post("/ask", json={"question":" "}).status_code, 422)
            self.assertEqual(client.post("/ask", json={"question":"a","k":9}).status_code, 422)
            self.assertIn("Aron Knowledge Base", client.get("/").text)

    def test_api_backend_error_is_redacted(self):
        class Broken:
            def search(self, *args):
                raise RuntimeError("postgresql://secret:password")
        with TestClient(create_app(RAG(Broken(), ExtractiveGenerator()))) as client:
            response = client.post("/ask", json={"question":"backup"})
            self.assertEqual(response.status_code, 503)
            self.assertNotIn("password", response.text)

    def test_default_config(self):
        with patch.dict(os.environ, {}, clear=True):
            result = make_rag().ask("고객 지원 운영 시간")
            self.assertEqual(result["backend"], "memory")
            self.assertEqual(result["mode"], "extractive")


if __name__ == "__main__":
    unittest.main()
