from __future__ import annotations

from pathlib import Path
from typing import Any

from haystack import Document
from haystack.components.preprocessors import DocumentSplitter

from sanad_rag.components import make_document_embedder
from sanad_rag.db import bind_pg_conn_str
from sanad_rag.paths import default_docs_dir
from sanad_rag.storage import clear_index, resolve_backend, write_indexed_documents


def list_doc_files(docs_dir: Path) -> list[Path]:
    files: list[Path] = []
    for pattern in ("*.txt", "*.md"):
        files.extend(docs_dir.glob(pattern))
    return sorted(files, key=lambda p: p.name)


def build_index(
    docs_dir: Path | None = None,
    *,
    database_url: str | None = None,
    progress_bar: bool = True,
) -> dict[str, Any]:
    docs_dir = docs_dir or default_docs_dir()
    files = list_doc_files(docs_dir)
    if not files:
        raise FileNotFoundError(f"No .txt or .md files in {docs_dir}")

    bind_pg_conn_str(database_url)
    clear_index(database_url)
    backend = resolve_backend(database_url)

    raw_docs: list[Document] = []
    for path in files:
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            continue
        raw_docs.append(
            Document(
                content=text,
                meta={"source_file": path.name},
            )
        )

    splitter = DocumentSplitter(
        split_by="word",
        split_length=70,
        split_overlap=12,
    )
    split_result = splitter.run(documents=raw_docs)
    chunks: list[Document] = split_result["documents"]

    embedder = make_document_embedder(progress_bar=progress_bar)
    embedded = embedder.run(documents=chunks)
    documents_with_vectors: list[Document] = embedded["documents"]
    written = write_indexed_documents(
        documents_with_vectors,
        database_url=database_url,
    )

    mode = f"haystack-{backend}"
    return {"files": len(files), "chunks": written, "mode": mode}