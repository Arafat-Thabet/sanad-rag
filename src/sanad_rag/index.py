"""Stable public imports for indexing, retrieval, eval, and paths."""

from sanad_rag.db import project_root, resolve_database_url
from sanad_rag.eval_runner import run_eval
from sanad_rag.indexing import build_index
from sanad_rag.paths import default_docs_dir, default_questions_path
from sanad_rag.query import ask, format_answer, retrieve_relevant

__all__ = [
    "ask",
    "build_index",
    "default_docs_dir",
    "default_questions_path",
    "format_answer",
    "project_root",
    "resolve_database_url",
    "retrieve_relevant",
    "run_eval",
]