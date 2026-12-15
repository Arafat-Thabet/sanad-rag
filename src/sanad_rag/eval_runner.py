from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sanad_rag.paths import default_questions_path
from sanad_rag.query import retrieve_relevant


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def _excerpt_contains_all(hit_text: str, needles: list[str]) -> bool:
    normalized = _normalize(hit_text)
    for needle in needles:
        if _normalize(needle) not in normalized:
            return False
    return True


def _eval_item(
    item: dict[str, Any], database_url: str | None
) -> tuple[bool, str, str | None]:
    question = item["question"]
    expect_no_match = bool(item.get("expect_no_match"))
    docs = retrieve_relevant(question, top_k=1, database_url=database_url)
    got = str(docs[0].meta.get("source_file")) if docs else None
    got_text = docs[0].content if docs else ""

    if expect_no_match:
        if docs:
            return False, f"expected no match, got {got}", got
        return True, "", None

    expected = item.get("expected_file")
    if got != expected:
        return False, f"expected file {expected}, got {got}", got

    needles = item.get("expected_contains")
    if needles and docs:
        if not _excerpt_contains_all(got_text, needles):
            return False, f"excerpt missing {needles}", got

    return True, "", got


def run_eval(
    questions_path: Path | None = None, database_url: str | None = None
) -> dict[str, Any]:
    questions_path = questions_path or default_questions_path()
    data = json.loads(questions_path.read_text(encoding="utf-8"))

    correct = 0
    results: list[dict[str, Any]] = []
    for item in data:
        ok, detail, got = _eval_item(item, database_url)
        if ok:
            correct += 1
        results.append(
            {
                "question": item["question"],
                "expected_file": item.get("expected_file"),
                "got_file": got,
                "correct": ok,
                "detail": detail,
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