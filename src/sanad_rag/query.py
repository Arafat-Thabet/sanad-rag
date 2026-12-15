from __future__ import annotations

from typing import Any

from haystack import Pipeline
from haystack.components.builders import PromptBuilder
from haystack.dataclasses import Document

from sanad_rag.arabic_text import strong_lexical_match
from sanad_rag.components import make_chat_generator, make_text_embedder
from sanad_rag.config import min_retrieval_score
from sanad_rag.messages import NO_MATCH_MESSAGE
from sanad_rag.storage import search_by_embedding

_GENERATION_TEMPLATE = """
أنت مساعد سياسات الشركة. أجب بالعربية اعتماداً على المقتطفات فقط.
إن لم تجد جواباً كافياً في المقتطفات، قل: لا أجد في سياسات الشركة جواباً واضحاً لهذا السؤال.
اذكر اسم الملف الأنسب كمصدر في نهاية إجابتك بصيغة: المصدر: اسم-الملف

{% for document in documents %}
--- {{ document.meta.source_file }} ---
{{ document.content }}
{% endfor %}

السؤال: {{ query }}
"""


class NoMatchError(Exception):
    def __init__(self) -> None:
        super().__init__(NO_MATCH_MESSAGE)


def retrieve(
    question: str,
    *,
    top_k: int = 3,
    database_url: str | None = None,
) -> list[Document]:
    question = question.strip()
    if not question:
        return []
    text_embedder = make_text_embedder()
    embedded = text_embedder.run(question)
    query_vec = embedded["embedding"]
    return search_by_embedding(
        query_vec,
        top_k=top_k,
        database_url=database_url,
    )


def _passes_score_gate(documents: list[Document], question: str) -> bool:
    if not documents:
        return False
    best = documents[0]
    score = best.score
    if score is None:
        return False
    if not strong_lexical_match(question, best.content or ""):
        return False
    return score >= min_retrieval_score()


def _answer_from_retrieval(
    documents: list[Document],
    *,
    excerpt_chars: int = 600,
) -> dict[str, Any]:
    primary = documents[0]
    source_file = str(primary.meta.get("source_file", "unknown"))
    body = (primary.content or "").strip()
    if len(body) > excerpt_chars:
        body = body[: excerpt_chars - 1].rstrip() + "…"
    return {
        "source_file": source_file,
        "text": body,
        "formatted": f"المصدر: {source_file}\n\n{body}",
    }


def retrieve_relevant(
    question: str,
    *,
    top_k: int = 3,
    database_url: str | None = None,
) -> list[Document]:
    documents = retrieve(question, top_k=top_k, database_url=database_url)
    if not _passes_score_gate(documents, question):
        return []
    return documents


def ask(
    question: str,
    *,
    database_url: str | None = None,
    top_k: int = 3,
) -> dict[str, Any]:
    documents = retrieve(question, top_k=top_k, database_url=database_url)
    if not _passes_score_gate(documents, question):
        raise NoMatchError()

    llm = make_chat_generator()
    if llm is None:
        return _answer_from_retrieval(documents)

    pipe = Pipeline()
    pipe.add_component("prompt_builder", PromptBuilder(template=_GENERATION_TEMPLATE))
    pipe.add_component("llm", llm)
    pipe.connect("prompt_builder", "llm")

    try:
        gen = pipe.run(
            {
                "prompt_builder": {
                    "query": question,
                    "documents": documents,
                }
            }
        )
        replies = gen["llm"]["replies"]
        answer_text = replies[0].text.strip() if replies else ""
    except Exception:
        return _answer_from_retrieval(documents)

    if not answer_text:
        return _answer_from_retrieval(documents)

    primary = documents[0]
    source_file = str(primary.meta.get("source_file", "unknown"))
    return {
        "source_file": source_file,
        "text": answer_text,
        "formatted": f"المصدر: {source_file}\n\n{answer_text}",
    }


def format_answer(hit: dict[str, Any], excerpt_chars: int = 600) -> str:
    formatted = hit.get("formatted")
    if formatted:
        return str(formatted)
    text = str(hit.get("text", "")).strip()
    if len(text) > excerpt_chars:
        text = text[: excerpt_chars - 1].rstrip() + "…"
    source_file = str(hit.get("source_file", "unknown"))
    return f"المصدر: {source_file}\n\n{text}"