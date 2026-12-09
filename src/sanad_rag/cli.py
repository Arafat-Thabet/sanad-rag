from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sanad_rag.index import DocumentIndex, default_db_path, default_docs_dir, format_answer, run_eval


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="sanad-rag",
        description="سند — فهرسة ملفات عربية والإجابة بمقتطف مع المصدر",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_index = sub.add_parser("index", help="فهرسة ملفات data/docs في SQLite")
    p_index.add_argument(
        "--docs",
        type=str,
        default=None,
        help="مسار مجلد المستندات (افتراضي: data/docs)",
    )
    p_index.add_argument(
        "--db",
        type=str,
        default=None,
        help="مسار قاعدة الفهرس (افتراضي: data/index.sqlite3)",
    )

    p_ask = sub.add_parser("ask", help="طرح سؤال والحصول على مقطع مع اسم الملف")
    p_ask.add_argument("question", type=str, help="السؤال بالعربية")
    p_ask.add_argument("--db", type=str, default=None)

    p_eval = sub.add_parser("eval", help="تشغيل أسئلة eval/questions.json")
    p_eval.add_argument("--db", type=str, default=None)

    p_serve = sub.add_parser("serve", help="واجهة ويب محلية لطرح الأسئلة")
    p_serve.add_argument("--host", type=str, default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=4317)
    p_serve.add_argument("--db", type=str, default=None)

    args = parser.parse_args(argv)

    if args.command == "index":
        docs_dir = default_docs_dir() if args.docs is None else Path(args.docs)
        db_path = default_db_path() if args.db is None else Path(args.db)
        index = DocumentIndex(db_path=db_path)
        stats = index.build(docs_dir=docs_dir)
        mode = stats["mode"]
        mode_ar = "تضمين" if mode == "embedding" else "مطابقة كلمات"
        print(
            f"تمت الفهرسة: {stats['files']} ملف، {stats['chunks']} مقطع. وضع البحث: {mode_ar}."
        )
        return

    db_path = default_db_path() if args.db is None else Path(args.db)

    if args.command == "ask":
        index = DocumentIndex(db_path=db_path)
        if not db_path.is_file():
            print("لم يُعثر على فهرس. شغّل: python -m sanad_rag index", file=sys.stderr)
            sys.exit(1)
        hits = index.search(args.question, top_k=1)
        if not hits:
            print("لم أجد مقطعاً مطابقاً.")
            sys.exit(1)
        print(format_answer(hits[0]))
        return

    if args.command == "eval":
        if not db_path.is_file():
            print("لم يُعثر على فهرس. شغّل: python -m sanad_rag index", file=sys.stderr)
            sys.exit(1)
        report = run_eval(db_path=db_path)
        pct = report["accuracy"] * 100
        print(
            f"النتيجة: {report['correct']}/{report['total']} ({pct:.0f}%) من الأسئلة رجعت الملف المتوقع."
        )
        for row in report["results"]:
            if not row["correct"]:
                print(
                    f"  ✗ {row['question']}\n"
                    f"    متوقع: {row['expected_file']} | حصلت: {row['got_file']}"
                )
        sys.exit(0 if report["correct"] == report["total"] else 1)

    if args.command == "serve":
        from sanad_rag.web import serve

        db_path = default_db_path() if args.db is None else Path(args.db)
        serve(host=args.host, port=args.port, db_path=db_path)
        return


if __name__ == "__main__":
    main()