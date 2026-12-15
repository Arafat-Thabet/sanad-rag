from __future__ import annotations

import math
from typing import Any, Literal

from haystack import Document
from haystack.document_stores.types import DuplicatePolicy

from sanad_rag.config import embedding_dimension, pg_table_name
from sanad_rag.db import bind_pg_conn_str, connect

StorageBackend = Literal["pgvector", "pg_arrays"]

_META_TABLE = "sanad_meta"
_META_BACKEND_KEY = "storage_backend"


def _table() -> str:
    return pg_table_name()


def _set_backend(database_url: str | None, backend: StorageBackend) -> None:
    with connect(database_url) as conn:
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {_META_TABLE} (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        conn.execute(
            f"""
            INSERT INTO {_META_TABLE} (key, value) VALUES (%s, %s)
            ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
            """,
            (_META_BACKEND_KEY, backend),
        )
        conn.commit()


def _get_backend(database_url: str | None) -> StorageBackend | None:
    try:
        with connect(database_url) as conn:
            row = conn.execute(
                f"SELECT to_regclass('public.{_META_TABLE}') IS NOT NULL"
            ).fetchone()
            if not row or not row[0]:
                return None
            row = conn.execute(
                f"SELECT value FROM {_META_TABLE} WHERE key = %s",
                (_META_BACKEND_KEY,),
            ).fetchone()
        if row and row[0] in ("pgvector", "pg_arrays"):
            return row[0]  # type: ignore[return-value]
    except Exception:
        return None
    return None


def pgvector_extension_available(database_url: str | None = None) -> bool:
    try:
        with connect(database_url) as conn:
            conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            conn.commit()
        return True
    except Exception:
        return False


def _init_array_schema(
    database_url: str | None, *, recreate_table: bool = False
) -> None:
    table = _table()
    dim = embedding_dimension()
    with connect(database_url) as conn:
        if recreate_table:
            conn.execute(f"DROP TABLE IF EXISTS {table}")
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {table} (
                id TEXT PRIMARY KEY,
                source_file TEXT NOT NULL,
                content TEXT NOT NULL,
                embedding DOUBLE PRECISION[{dim}]
            )
            """
        )
        conn.commit()


def init_storage(
    database_url: str | None = None, *, recreate_table: bool = False
) -> StorageBackend:
    if pgvector_extension_available(database_url):
        bind_pg_conn_str(database_url)
        from sanad_rag.store import get_pgvector_document_store

        get_pgvector_document_store(recreate_table=recreate_table, database_url=database_url)
        backend: StorageBackend = "pgvector"
    else:
        _init_array_schema(database_url, recreate_table=recreate_table)
        backend = "pg_arrays"
    _set_backend(database_url, backend)
    return backend


def resolve_backend(database_url: str | None = None) -> StorageBackend:
    known = _get_backend(database_url)
    if known:
        return known
    if pgvector_extension_available(database_url):
        return "pgvector"
    return "pg_arrays"


def count_documents(database_url: str | None = None) -> int:
    backend = resolve_backend(database_url)
    if backend == "pgvector":
        bind_pg_conn_str(database_url)
        from sanad_rag.store import get_pgvector_document_store

        return get_pgvector_document_store(database_url=database_url).count_documents()
    table = _table()
    with connect(database_url) as conn:
        row = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()
    return int(row[0]) if row else 0


def clear_index(database_url: str | None = None) -> None:
    backend = resolve_backend(database_url)
    if backend == "pgvector":
        bind_pg_conn_str(database_url)
        from sanad_rag.store import get_pgvector_document_store

        get_pgvector_document_store(database_url=database_url).delete_all_documents()
        return
    table = _table()
    with connect(database_url) as conn:
        conn.execute(f"DELETE FROM {table}")
        conn.commit()


def write_indexed_documents(
    documents: list[Document],
    *,
    database_url: str | None = None,
) -> int:
    backend = resolve_backend(database_url)
    if backend == "pgvector":
        bind_pg_conn_str(database_url)
        from sanad_rag.store import get_pgvector_document_store

        store = get_pgvector_document_store(database_url=database_url)
        return store.write_documents(documents, policy=DuplicatePolicy.OVERWRITE)

    table = _table()
    written = 0
    with connect(database_url) as conn:
        for doc in documents:
            vec = doc.embedding
            if vec is None:
                continue
            doc_id = doc.id or Document(content=doc.content or "", meta=doc.meta).id
            conn.execute(
                f"""
                INSERT INTO {table} (id, source_file, content, embedding)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    source_file = EXCLUDED.source_file,
                    content = EXCLUDED.content,
                    embedding = EXCLUDED.embedding
                """,
                (
                    doc_id,
                    str(doc.meta.get("source_file", "unknown")),
                    doc.content or "",
                    vec,
                ),
            )
            written += 1
        conn.commit()
    return written


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def search_by_embedding(
    query_embedding: list[float],
    *,
    top_k: int = 3,
    database_url: str | None = None,
) -> list[Document]:
    backend = resolve_backend(database_url)
    if backend == "pgvector":
        bind_pg_conn_str(database_url)
        from haystack import Pipeline
        from haystack_integrations.components.retrievers.pgvector import (
            PgvectorEmbeddingRetriever,
        )

        from sanad_rag.store import get_pgvector_document_store

        store = get_pgvector_document_store(database_url=database_url)
        retriever = PgvectorEmbeddingRetriever(document_store=store, top_k=top_k)
        pipe = Pipeline()
        pipe.add_component("retriever", retriever)
        result = pipe.run({"retriever": {"query_embedding": query_embedding}})
        return result["retriever"]["documents"]

    table = _table()
    scored: list[tuple[float, Document]] = []
    with connect(database_url) as conn:
        rows = conn.execute(
            f"SELECT source_file, content, embedding FROM {table}"
        ).fetchall()
    for source_file, content, embedding in rows:
        if not embedding:
            continue
        score = _cosine(query_embedding, list(embedding))
        scored.append(
            (
                score,
                Document(
                    content=content,
                    meta={"source_file": source_file},
                    score=score,
                ),
            )
        )
    scored.sort(key=lambda item: item[0], reverse=True)
    return [doc for _score, doc in scored[:top_k]]