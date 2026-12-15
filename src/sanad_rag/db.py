from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from dotenv import load_dotenv

_project_root = Path(__file__).resolve().parents[2]
load_dotenv(_project_root / ".env")


def project_root() -> Path:
    return _project_root


def get_database_url(*, for_tests: bool = False) -> str:
    if for_tests:
        url = os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL")
    else:
        url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Copy .env.example to .env and configure PostgreSQL."
        )
    return url


def resolve_database_url(cli_override: str | None = None, *, for_tests: bool = False) -> str:
    if cli_override:
        return cli_override
    return get_database_url(for_tests=for_tests)


def bind_pg_conn_str(database_url: str | None = None) -> str:
    url = database_url or get_database_url()
    os.environ["PG_CONN_STR"] = url
    return url


@contextmanager
def connect(database_url: str | None = None) -> Iterator:
    import psycopg

    dsn = database_url or get_database_url()
    with psycopg.connect(dsn) as conn:
        yield conn


def check_connection(database_url: str | None = None) -> bool:
    try:
        with connect(database_url) as conn:
            conn.execute("SELECT 1")
        return True
    except Exception:
        return False


def has_index_data(database_url: str | None = None) -> bool:
    try:
        from sanad_rag.storage import count_documents

        return count_documents(database_url) > 0
    except Exception:
        return False