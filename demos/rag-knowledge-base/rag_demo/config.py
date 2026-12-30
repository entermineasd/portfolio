"""Select an explicit backend and model; no network model is called by default."""
import hashlib
import os

from .core import (DIM, ExtractiveGenerator, HashEmbeddings, LangChainGenerator,
                   MemoryStore, RAG, load_chunks)


def make_rag(*, seed: bool = False) -> RAG:
    backend = os.getenv("RAG_BACKEND", "memory").lower()
    mode = os.getenv("RAG_MODE", "extractive").lower()
    embed_provider = os.getenv("RAG_EMBEDDINGS", "hash").lower()
    if backend not in ("memory", "postgres"):
        raise ValueError("RAG_BACKEND must be memory or postgres")
    if embed_provider == "hash":
        embedding, dim, name = HashEmbeddings(), DIM, "hash-blake2b-lexical-v1"
    elif embed_provider == "openai":
        from langchain_openai import OpenAIEmbeddings
        name = os.getenv("RAG_EMBED_MODEL", "text-embedding-3-small")
        dim = int(os.getenv("RAG_VECTOR_DIM", "1536"))
        embedding = OpenAIEmbeddings(model=name, dimensions=dim, max_retries=1, request_timeout=30)
    elif embed_provider == "ollama":
        from langchain_ollama import OllamaEmbeddings
        name = os.getenv("RAG_EMBED_MODEL", "nomic-embed-text")
        dim = int(os.getenv("RAG_VECTOR_DIM", "768"))
        embedding = OllamaEmbeddings(model=name, base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"))
    else:
        raise ValueError("Unsupported embedding provider")

    if mode == "extractive":
        generator = ExtractiveGenerator()
    elif mode == "openai":
        from langchain_openai import ChatOpenAI
        generator = LangChainGenerator(ChatOpenAI(model=os.getenv("RAG_CHAT_MODEL", "gpt-4.1-mini"),
                                                   temperature=0, timeout=30, max_retries=1))
    elif mode == "ollama":
        from langchain_ollama import ChatOllama
        generator = LangChainGenerator(ChatOllama(model=os.getenv("RAG_CHAT_MODEL", "qwen3:8b"),
                                                   temperature=0,
                                                   base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")))
    else:
        raise ValueError("RAG_MODE must be extractive, openai or ollama")

    threshold = float(os.getenv("RAG_THRESHOLD", "0.16" if embed_provider == "hash" else "0.35"))
    if backend == "postgres":
        from .postgres import PostgresStore
        # Separate indexed corpora for provider/model/version/dimension and endpoint.
        fingerprint = f"{embed_provider}:{name}:{dim}:{os.getenv('OPENAI_BASE_URL','')}:{os.getenv('OLLAMA_BASE_URL','')}:{os.getenv('RAG_CORPUS','demo')}"
        collection = "aron-" + hashlib.sha256(fingerprint.encode()).hexdigest()[:24]
        store = PostgresStore(os.environ["DATABASE_URL"], embedding, dim, collection)
        if seed:
            store.replace(load_chunks())
    else:
        store = MemoryStore(embedding, dim)
        store.replace(load_chunks())
    return RAG(store, generator, threshold=threshold, mode=mode, backend=backend)
