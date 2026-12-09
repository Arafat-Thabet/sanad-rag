from __future__ import annotations

import html
import json
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from sanad_rag.index import DocumentIndex, default_db_path, format_answer

_INDEX_HTML = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>سند</title>
  <style>
    body { font-family: system-ui, "Segoe UI", Tahoma, sans-serif; max-width: 42rem; margin: 2rem auto; padding: 0 1rem; line-height: 1.6; }
    h1 { font-size: 1.5rem; }
    textarea { width: 100%; min-height: 4rem; font-size: 1rem; padding: 0.5rem; }
    button { margin-top: 0.5rem; padding: 0.5rem 1rem; font-size: 1rem; cursor: pointer; }
    pre { white-space: pre-wrap; background: #f4f4f5; padding: 1rem; border-radius: 6px; }
    .muted { color: #71717a; font-size: 0.9rem; }
  </style>
</head>
<body>
  <h1>سند</h1>
  <p class="muted">اسأل عن سياسات الشركة من الملفات المحلية — الإجابة مقتطف مع اسم المصدر.</p>
  <form method="get" action="/">
    <label for="q">سؤالك</label>
    <textarea id="q" name="q" required placeholder="مثال: كم يوم إجازة سنوية؟">{question}</textarea>
    <button type="submit">بحث</button>
  </form>
  {answer_block}
</body>
</html>
"""


def _render_page(question: str, answer_block: str) -> bytes:
    page = (
        _INDEX_HTML.replace("{question}", html.escape(question)).replace(
            "{answer_block}", answer_block
        )
    )
    return page.encode("utf-8")


def make_handler(db_path: Path) -> type[BaseHTTPRequestHandler]:
    index = DocumentIndex(db_path=db_path)

    class SanadHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path not in ("/", "/index.html"):
                self.send_error(404)
                return

            params = urllib.parse.parse_qs(parsed.query)
            question = (params.get("q") or [""])[0].strip()
            answer_block = ""
            if question:
                if not db_path.is_file():
                    answer_block = (
                        '<p role="alert" style="color:#b91c1c">'
                        "لم يُعثر على فهرس. شغّل: python -m sanad_rag index</p>"
                    )
                else:
                    hits = index.search(question, top_k=1)
                    if not hits:
                        answer_block = (
                            '<p role="alert" style="color:#b91c1c">'
                            "لم أجد مقطعاً مطابقاً.</p>"
                        )
                    else:
                        answer_block = (
                            f"<h2>النتيجة</h2><pre>{html.escape(format_answer(hits[0]))}</pre>"
                        )

            body = _render_page(question, answer_block)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            if urllib.parse.urlparse(self.path).path != "/api/ask":
                self.send_error(404)
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            params = urllib.parse.parse_qs(raw)
            question = (params.get("q") or [""])[0].strip()
            if not db_path.is_file():
                payload = {"error": "لم يُعثر على فهرس. شغّل: python -m sanad_rag index"}
                code = 503
            elif not question:
                payload = {"error": "السؤال مطلوب."}
                code = 400
            else:
                hits = index.search(question, top_k=1)
                if not hits:
                    payload = {"error": "لم أجد مقطعاً مطابقاً."}
                    code = 404
                else:
                    hit = hits[0]
                    payload = {
                        "source_file": hit["source_file"],
                        "text": hit["text"],
                        "formatted": format_answer(hit),
                    }
                    code = 200
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return SanadHandler


def serve(host: str = "127.0.0.1", port: int = 4317, db_path: Path | None = None) -> None:
    db_path = db_path or default_db_path()
    handler = make_handler(db_path)
    server = ThreadingHTTPServer((host, port), handler)
    print(f"سند يعمل على http://{host}:{port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nإيقاف الخادم.")
        server.shutdown()