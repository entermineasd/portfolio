"""Optional provider adapter contract test; no real API key or network call."""
import importlib.util
import json
import unittest

import httpx

from rag_demo.core import LangChainGenerator


@unittest.skipUnless(importlib.util.find_spec("langchain_openai"), "Install requirements-models.txt")
class ModelAdapterTests(unittest.TestCase):
    def test_openai_chat_and_embeddings_http_contract(self):
        from langchain_openai import ChatOpenAI, OpenAIEmbeddings
        calls = []

        def handler(request):
            payload = json.loads(request.content)
            calls.append((request.url.path, payload))
            self.assertEqual(request.headers["authorization"], "Bearer fixture-not-a-real-key")
            if request.url.path.endswith("/embeddings"):
                return httpx.Response(200, json={
                    "object": "list", "model": "text-embedding-3-small",
                    "data": [{"object":"embedding", "index":index, "embedding":[1.0,0.0,0.0]}
                             for index in range(len(payload["input"]))],
                    "usage": {"prompt_tokens":1, "total_tokens":1}})
            return httpx.Response(200, json={
                "id":"chatcmpl-fixture", "object":"chat.completion", "created":1,
                "model":"gpt-4.1-mini", "choices":[{
                    "index":0, "message":{"role":"assistant",
                        "content":'{"answer":"30일","citations":["S1"]}'},
                    "finish_reason":"stop"}],
                "usage":{"prompt_tokens":1,"completion_tokens":1,"total_tokens":2}})

        transport = httpx.MockTransport(handler)
        with httpx.Client(transport=transport, trust_env=False) as client:
            async_client = httpx.AsyncClient(transport=transport, trust_env=False)
            import asyncio
            try:
                common = dict(api_key="fixture-not-a-real-key", base_url="https://example.invalid/v1",
                              http_client=client, http_async_client=async_client, max_retries=0)
                model = ChatOpenAI(model="gpt-4.1-mini", **common)
                result = LangChainGenerator(model)("백업 보관 기간은?", [{"id":"S1","excerpt":"30일"}])
                self.assertEqual(result, {"answer":"30일","citations":["S1"]})
                embedding = OpenAIEmbeddings(model="text-embedding-3-small", dimensions=3,
                                             check_embedding_ctx_length=False, **common)
                self.assertEqual(embedding.embed_query("sample"), [1.0, 0.0, 0.0])
            finally:
                asyncio.run(async_client.aclose())
        self.assertEqual([path for path, _ in calls], ["/v1/chat/completions", "/v1/embeddings"])
        self.assertIn("30일", json.dumps(calls[0][1], ensure_ascii=False))
