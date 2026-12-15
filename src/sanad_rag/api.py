from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from sanad_rag import __version__
from sanad_rag.db import check_connection, has_index_data
from sanad_rag.index import ask, build_index, default_docs_dir, format_answer
from sanad_rag.config import llm_provider
from sanad_rag.messages import NO_MATCH_MESSAGE
from sanad_rag.query import NoMatchError


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
    from sanad_rag.components import make_text_embedder

    make_text_embedder()
    yield


app = FastAPI(title="Sanad API", version=__version__, lifespan=_lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:4317",
        "http://localhost:4317",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str = Field(min_length=1)


class AskResponse(BaseModel):
    source_file: str
    text: str
    formatted: str


class HealthResponse(BaseModel):
    status: str
    database: bool
    indexed: bool


class IndexResponse(BaseModel):
    files: int
    chunks: int
    mode: str


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    db_ok = check_connection()
    indexed = has_index_data() if db_ok else False
    status = "ok" if db_ok and indexed else "degraded"
    return HealthResponse(status=status, database=db_ok, indexed=indexed)


@app.post("/api/ask", response_model=AskResponse)
def api_ask(body: AskRequest) -> AskResponse:
    if not has_index_data():
        raise HTTPException(
            status_code=503,
            detail="Index is empty. Run: python -m sanad_rag index",
        )
    try:
        hit = ask(body.question.strip())
    except NoMatchError:
        raise HTTPException(status_code=404, detail=NO_MATCH_MESSAGE)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=(
                f"Request failed: {exc}. "
                f"LLM provider is {llm_provider()!r}; check LLM_API_KEY, Ollama, or use SANAD_LLM_PROVIDER=retrieval_only."
            ),
        ) from exc
    return AskResponse(
        source_file=hit["source_file"],
        text=hit["text"],
        formatted=format_answer(hit),
    )


@app.post("/api/index", response_model=IndexResponse)
def reindex() -> IndexResponse:
    docs_dir = default_docs_dir()
    if not docs_dir.is_dir():
        raise HTTPException(status_code=400, detail=f"Docs folder missing: {docs_dir}")
    stats = build_index(docs_dir=Path(docs_dir))
    return IndexResponse(files=stats["files"], chunks=stats["chunks"], mode=stats["mode"])