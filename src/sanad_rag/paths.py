from __future__ import annotations

from pathlib import Path

from sanad_rag.db import project_root


def default_docs_dir() -> Path:
    return project_root() / "data" / "docs"


def default_questions_path() -> Path:
    return project_root() / "eval" / "questions.json"