from __future__ import annotations

import json
import math
import re
import sqlite3
import struct
from pathlib import Path
from typing import Any

EMBEDDING_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
DEFAULT_CHUNK_CHARS = 480
DEFAULT_CHUNK_OVERLAP = 80


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def default_docs_dir() -> Path:
    return project_root() / "data" / "docs"


def default_db_path() -> Path:
    return project_root() / "data" / "index.sqlite3"


def default_questions_path() -> Path:
    return project_root() / "eval" / "questions.json"


_AR_DIACRITICS = re.compile(r"[\u064B-\u065F\u0670]")
_AR_TATWEEL = re.compile(r"\u0640")
_AR_ALEF = str.maketrans("أإآٱ", "اااا")
_AR_YA = str.maketrans("ى", "ي")
_AR_TA_MARBUTA = str.maketrans("ة", "ه")
_STOPWORDS = frozenset(
    {
        "كم",
        "ما",
        "هل",
        "من",
        "في",
        "على",
        "عن",
        "الى",
        "إلى",
        "مع",
        "مسموح",
        "مسموحه",
        "مسموحة",
        "هو",
        "هي",
        "هذا",
        "هذه",
        "التي",
        "الذي",
        "او",
        "أو",
        "و",
        "لا",
        "ان",
        "أن",
        "كل",
        "قبل",
        "خلال",
        "متى",
        "عند",
        "يجب",
        "يمكن",
        "يحق",
        "يحصل",
        "يوم",
        "ايام",
        "أيام",
        "يوما",
    }
)


def normalize_arabic(text: str) -> str:
    text = _AR_DIACRITICS.sub("", text)
    text = _AR_TATWEEL.sub("", text)
    text = text.translate(_AR_ALEF).translate(_AR_YA).translate(_AR_TA_MARBUTA)
    text = text.lower()
    return text


def _stem_arabic_token(token: str) -> str:
    for prefix in ("لل", "بال", "وال", "فال", "كال", "ال", "و", "ف", "ب", "ك", "ل"):
        if token.startswith(prefix) and len(token) > len(prefix) + 2:
            return token[len(prefix) :]
    return token


def tokenize_arabic(text: str, drop_stopwords: bool = True) -> list[str]:
    normalized = normalize_arabic(text)
    tokens = re.findall(r"[\u0600-\u06FFa-zA-Z0-9]+", normalized)
    out: list[str] = []
    for raw in tokens:
        if len(raw) < 2:
            continue
        stem = _stem_arabic_token(raw)
        if len(stem) < 2:
            continue
        out.append(stem)
    if drop_stopwords:
        out = [t for t in out if t not in _STOPWORDS]
    return out


def _question_phrases(question: str) -> list[str]:
    tokens = tokenize_arabic(question, drop_stopwords=True)
    phrases: list[str] = []
    for n in (2, 3):
        for i in range(len(tokens) - n + 1):
            phrases.append(" ".join(tokens[i : i + n]))
    return phrases


def _keyword_idf(rows: list[sqlite3.Row]) -> dict[str, float]:
    n = len(rows)
    doc_freq: dict[str, int] = {}
    for row in rows:
        for token in set(tokenize_arabic(row["chunk_text"])):
            doc_freq[token] = doc_freq.get(token, 0) + 1
    return {t: math.log((n + 1) / (df + 1)) + 1.0 for t, df in doc_freq.items()}


def list_doc_files(docs_dir: Path) -> list[Path]:
    files: list[Path] = []
    for pattern in ("*.txt", "*.md"):
        files.extend(docs_dir.glob(pattern))
    return sorted(files, key=lambda p: p.name)


def chunk_text(text: str, chunk_chars: int = DEFAULT_CHUNK_CHARS, overlap: int = DEFAULT_CHUNK_OVERLAP) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    buffer = ""
    for para in paragraphs:
        if len(para) > chunk_chars:
            if buffer:
                chunks.append(buffer.strip())
                buffer = ""
            start = 0
            while start < len(para):
                piece = para[start : start + chunk_chars]
                chunks.append(piece.strip())
                start += max(chunk_chars - overlap, 1)
            continue
        candidate = f"{buffer}\n\n{para}".strip() if buffer else para
        if len(candidate) <= chunk_chars:
            buffer = candidate
        else:
            if buffer:
                chunks.append(buffer.strip())
            buffer = para
    if buffer:
        chunks.append(buffer.strip())
    return [c for c in chunks if c]


def _connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT NOT NULL,
            chunk_text TEXT NOT NULL,
            embedding BLOB
        )
        """
    )
    conn.commit()


def _pack_embedding(vec: list[float]) -> bytes:
    return struct.pack(f"{len(vec)}f", *vec)


def _unpack_embedding(blob: bytes) -> list[float]:
    count = len(blob) // 4
    return list(struct.unpack(f"{count}f", blob))


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _load_embedder():
    try:
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(EMBEDDING_MODEL)
        return model, "embedding"
    except Exception:
        return None, "keywords"


class DocumentIndex:
    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or default_db_path()
        self._embedder: Any | None = None
        self._mode: str | None = None

    def _get_embedder(self) -> tuple[Any | None, str]:
        if self._mode is None:
            self._embedder, self._mode = _load_embedder()
        return self._embedder, self._mode  # type: ignore[return-value]

    def build(self, docs_dir: Path | None = None) -> dict[str, Any]:
        docs_dir = docs_dir or default_docs_dir()
        files = list_doc_files(docs_dir)
        if not files:
            raise FileNotFoundError(f"لا توجد ملفات .txt أو .md في {docs_dir}")

        embedder, mode = self._get_embedder()

        conn = _connect(self.db_path)
        try:
            _init_schema(conn)
            conn.execute("DELETE FROM chunks")
            conn.execute("DELETE FROM meta")
            conn.execute(
                "INSERT INTO meta (key, value) VALUES (?, ?)",
                ("search_mode", mode),
            )

            total_chunks = 0
            for path in files:
                text = path.read_text(encoding="utf-8")
                source_name = path.name
                for chunk in chunk_text(text):
                    embedding_blob: bytes | None = None
                    if embedder is not None:
                        vec = embedder.encode(chunk, normalize_embeddings=True)
                        embedding_blob = _pack_embedding(vec.tolist())
                    conn.execute(
                        "INSERT INTO chunks (source_file, chunk_text, embedding) VALUES (?, ?, ?)",
                        (source_name, chunk, embedding_blob),
                    )
                    total_chunks += 1
            conn.commit()
        finally:
            conn.close()

        return {"files": len(files), "chunks": total_chunks, "mode": mode}

    def _keyword_score(
        self, question: str, chunk_text: str, idf: dict[str, float]
    ) -> float:
        q_tokens = tokenize_arabic(question)
        if not q_tokens:
            return 0.0
        c_tokens = set(tokenize_arabic(chunk_text, drop_stopwords=False))
        chunk_norm = normalize_arabic(chunk_text)
        score = 0.0
        for token in set(q_tokens):
            if token in c_tokens:
                score += idf.get(token, 1.0)
        for phrase in _question_phrases(question):
            if phrase in chunk_norm:
                score += 4.0 + len(phrase.split()) * 0.5
        return score

    def search(self, question: str, top_k: int = 1) -> list[dict[str, Any]]:
        embedder, mode = self._get_embedder()
        conn = _connect(self.db_path)
        try:
            rows = conn.execute(
                "SELECT id, source_file, chunk_text, embedding FROM chunks"
            ).fetchall()
        finally:
            conn.close()

        if not rows:
            return []

        scored: list[tuple[float, dict[str, Any]]] = []
        idf = _keyword_idf(rows)
        if mode == "embedding" and embedder is not None and rows[0]["embedding"]:
            q_vec = embedder.encode(question, normalize_embeddings=True).tolist()
            embed_scores: list[float] = []
            keyword_scores: list[float] = []
            hits: list[dict[str, Any]] = []
            for row in rows:
                blob = row["embedding"]
                if not blob:
                    continue
                embed_scores.append(_cosine(q_vec, _unpack_embedding(blob)))
                keyword_scores.append(self._keyword_score(question, row["chunk_text"], idf))
                hits.append({"source_file": row["source_file"], "text": row["chunk_text"]})
            if hits:
                max_embed = max(embed_scores) or 1.0
                max_keyword = max(keyword_scores) or 1.0
                for embed_score, keyword_score, hit in zip(
                    embed_scores, keyword_scores, hits, strict=True
                ):
                    combined = (0.5 * (embed_score / max_embed)) + (
                        0.5 * (keyword_score / max_keyword)
                    )
                    scored.append((combined, hit))
        else:
            for row in rows:
                score = self._keyword_score(question, row["chunk_text"], idf)
                scored.append((score, {"source_file": row["source_file"], "text": row["chunk_text"]}))

        if scored:
            by_file: dict[str, tuple[float, dict[str, Any]]] = {}
            for score, hit in scored:
                prev = by_file.get(hit["source_file"])
                if prev is None or score > prev[0]:
                    by_file[hit["source_file"]] = (score, hit)
            scored = list(by_file.values())

        scored.sort(key=lambda item: item[0], reverse=True)
        return [item[1] for item in scored[:top_k]]

    def stored_search_mode(self) -> str | None:
        if not self.db_path.is_file():
            return None
        conn = _connect(self.db_path)
        try:
            row = conn.execute(
                "SELECT value FROM meta WHERE key = 'search_mode'"
            ).fetchone()
        except sqlite3.Error:
            return None
        finally:
            conn.close()
        return row["value"] if row else None


def format_answer(hit: dict[str, Any], excerpt_chars: int = 600) -> str:
    text = hit["text"].strip()
    if len(text) > excerpt_chars:
        text = text[: excerpt_chars - 1].rstrip() + "…"
    return f"المصدر: {hit['source_file']}\n\n{text}"


def run_eval(questions_path: Path | None = None, db_path: Path | None = None) -> dict[str, Any]:
    questions_path = questions_path or default_questions_path()
    data = json.loads(questions_path.read_text(encoding="utf-8"))
    index = DocumentIndex(db_path=db_path)

    correct = 0
    results: list[dict[str, Any]] = []
    for item in data:
        question = item["question"]
        expected = item["expected_file"]
        hits = index.search(question, top_k=1)
        got = hits[0]["source_file"] if hits else None
        ok = got == expected
        if ok:
            correct += 1
        results.append(
            {
                "question": question,
                "expected_file": expected,
                "got_file": got,
                "correct": ok,
            }
        )

    total = len(data)
    accuracy = (correct / total) if total else 0.0
    return {
        "total": total,
        "correct": correct,
        "accuracy": accuracy,
        "results": results,
    }