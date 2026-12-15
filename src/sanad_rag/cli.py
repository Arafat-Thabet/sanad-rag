from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sanad_rag.db import check_connection, has_index_data
from sanad_rag.storage import init_storage
from sanad_rag.index import (
    ask,
    build_index,
    default_docs_dir,
    format_answer,
    resolve_database_url,
    run_eval,
)
from sanad_rag.messages import NO_MATCH_MESSAGE
from sanad_rag.query import NoMatchError


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="sanad-rag",
        description="Sanad — Arabic local RAG over document files",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-db", help="Enable pgvector and create the Haystack document table")
    p_init.add_argument(
        "--database-url",
        type=str,
        default=None,
        help="Override DATABASE_URL from .env",
    )

    p_index = sub.add_parser("index", help="Index files from data/docs into PostgreSQL (pgvector)")
    p_index.add_argument(
        "--docs",
        type=str,
        default=None,
        help="Documents folder (default: data/docs)",
    )
    p_index.add_argument(
        "--database-url",
        type=str,
        default=None,
    )

    p_ask = sub.add_parser("ask", help="Ask a question; print generated answer and source file")
    p_ask.add_argument("question", type=str)
    p_ask.add_argument("--database-url", type=str, default=None)

    p_eval = sub.add_parser("eval", help="Run eval/questions.json (retrieval + score gate)")
    p_eval.add_argument("--database-url", type=str, default=None)

    p_serve = sub.add_parser("serve", help="Run FastAPI (uvicorn)")
    p_serve.add_argument("--host", type=str, default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)

    if args.command == "init-db":
        url = resolve_database_url(args.database_url)
        backend = init_storage(url, recreate_table=True)
        ok = check_connection(url)
        if not ok:
            print("Schema applied but connection check failed.", file=sys.stderr)
            sys.exit(1)
        print(f"Database schema is ready (Laragon PostgreSQL, backend: {backend}).")
        return

    if args.command == "index":
        docs_dir = default_docs_dir() if args.docs is None else Path(args.docs)
        url = resolve_database_url(args.database_url)
        stats = build_index(docs_dir=docs_dir, database_url=url)
        print(
            f"Indexed {stats['files']} file(s), {stats['chunks']} chunk(s). "
            f"Mode: {stats['mode']}."
        )
        return

    db_url = resolve_database_url(getattr(args, "database_url", None))

    if args.command == "ask":
        if not has_index_data(db_url):
            print("No index data. Run: python -m sanad_rag index", file=sys.stderr)
            sys.exit(1)
        try:
            result = ask(args.question, database_url=db_url)
        except NoMatchError:
            print(NO_MATCH_MESSAGE)
            sys.exit(1)
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            sys.exit(1)
        print(format_answer(result))
        return

    if args.command == "eval":
        if not has_index_data(db_url):
            print("No index data. Run: python -m sanad_rag index", file=sys.stderr)
            sys.exit(1)
        report = run_eval(database_url=db_url)
        pct = report["accuracy"] * 100
        print(
            f"Result: {report['correct']}/{report['total']} ({pct:.0f}%) "
            "questions passed all checks."
        )
        for row in report["results"]:
            if not row["correct"]:
                detail = row.get("detail", "")
                suffix = f" ({detail})" if detail else ""
                print(f"  ✗ {row['question']}{suffix}")
        sys.exit(0 if report["correct"] == report["total"] else 1)

    if args.command == "serve":
        import uvicorn

        uvicorn.run(
            "sanad_rag.api:app",
            host=args.host,
            port=args.port,
            reload=False,
        )
        return


if __name__ == "__main__":
    main()