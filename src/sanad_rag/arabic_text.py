from __future__ import annotations

import re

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
        "هو",
        "هي",
        "يا",
        "و",
        "لا",
        "ان",
        "أن",
        "كل",
        "متى",
        "عند",
        "يوم",
        "ايام",
        "أيام",
    }
)


def normalize_arabic(text: str) -> str:
    text = _AR_DIACRITICS.sub("", text)
    text = _AR_TATWEEL.sub("", text)
    text = text.translate(_AR_ALEF).translate(_AR_YA).translate(_AR_TA_MARBUTA)
    return text.lower()


def _stem(token: str) -> str:
    for prefix in ("لل", "بال", "وال", "فال", "كال", "ال", "و", "ف", "ب", "ك", "ل"):
        if token.startswith(prefix) and len(token) > len(prefix) + 2:
            return token[len(prefix) :]
    return token


def tokenize_arabic(text: str, drop_stopwords: bool = True) -> list[str]:
    normalized = normalize_arabic(text)
    tokens = re.findall(r"[\u0600-\u06FFa-zA-Z0-9]+", normalized)
    out: list[str] = []
    for raw in tokens:
        raw = raw.strip("؟?!.،,؛;:\"'()[]")
        if len(raw) < 2:
            continue
        stem = _stem(raw)
        if len(stem) < 2:
            continue
        out.append(stem)
    if drop_stopwords:
        out = [t for t in out if t not in _STOPWORDS]
    return out


def question_phrases(question: str) -> list[str]:
    tokens = tokenize_arabic(question, drop_stopwords=True)
    phrases: list[str] = []
    for n in (2, 3):
        for i in range(len(tokens) - n + 1):
            phrases.append(" ".join(tokens[i : i + n]))
    return phrases


def has_phrase_overlap(question: str, chunk_text: str) -> bool:
    chunk_norm = normalize_arabic(chunk_text)
    for phrase in question_phrases(question):
        if phrase in chunk_norm:
            return True
    return False


def count_distinct_matched_tokens(question: str, chunk_text: str) -> int:
    q_tokens = set(tokenize_arabic(question))
    if not q_tokens:
        return 0
    c_tokens = set(tokenize_arabic(chunk_text, drop_stopwords=False))
    return len(q_tokens & c_tokens)


def strong_lexical_match(question: str, chunk_text: str, *, min_tokens: int = 2) -> bool:
    if has_phrase_overlap(question, chunk_text):
        return True
    return count_distinct_matched_tokens(question, chunk_text) >= min_tokens