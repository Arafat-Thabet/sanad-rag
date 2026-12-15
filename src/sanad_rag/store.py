from __future__ import annotations

from haystack_integrations.document_stores.pgvector import PgvectorDocumentStore

from sanad_rag.config import embedding_dimension, pg_table_name
from sanad_rag.db import bind_pg_conn_str


def get_pgvector_document_store(
    *,
    recreate_table: bool = False,
    database_url: str | None = None,
) -> PgvectorDocumentStore:
    bind_pg_conn_str(database_url)
    return PgvectorDocumentStore(
        table_name=pg_table_name(),
        embedding_dimension=embedding_dimension(),
        vector_function="cosine_similarity",
        search_strategy="exact_nearest_neighbor",
        recreate_table=recreate_table,
    )