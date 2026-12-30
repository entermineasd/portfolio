"""REST interface: GET /, GET /health, POST /ask."""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, field_validator

from .config import make_rag

logger = logging.getLogger(__name__)
PAGE = Path(__file__).resolve().parent.parent / "web" / "index.html"


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    k: int = Field(default=3, ge=1, le=8)

    @field_validator("question")
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError("Question cannot be blank")
        return value.strip()


def create_app(service=None):
    @asynccontextmanager
    async def lifespan(app):
        app.state.rag = service if service is not None else make_rag()
        yield

    app = FastAPI(title="Aron Knowledge Base", version="0.1.0", lifespan=lifespan)

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def home():
        return PAGE.read_text(encoding="utf-8")

    @app.get("/health")
    def health():
        # Liveness only, not proof of database/model readiness.
        rag = app.state.rag
        return {"status": "alive", "backend": rag.backend, "mode": rag.mode}

    @app.post("/ask")
    def ask(request: Question):
        try:
            return app.state.rag.ask(request.question, request.k)
        except Exception:
            # Do not return connection URLs, API keys, prompts or stack traces.
            logger.warning("RAG request failed", exc_info=False)
            raise HTTPException(status_code=503, detail="Retrieval/generation unavailable")

    return app


app = create_app()
