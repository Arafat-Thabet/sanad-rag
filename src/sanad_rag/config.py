from __future__ import annotations

import os

DEFAULT_EMBEDDING_MODEL = "intfloat/multilingual-e5-small"
DEFAULT_EMBEDDING_DIM = 384
DEFAULT_MIN_RETRIEVAL_SCORE = 0.45
DEFAULT_PG_TABLE = "sanad_documents"
DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"
DEFAULT_OLLAMA_MODEL = "qwen2.5:3b"
DEFAULT_LLM_API_BASE = "https://integrate.api.nvidia.com/v1"
DEFAULT_LLM_MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"
_VALID_LLM_PROVIDERS = frozenset({"nvidia", "ollama", "retrieval_only"})

os.environ.setdefault("HAYSTACK_TELEMETRY_ENABLED", "false")


def embedding_model() -> str:
    return os.getenv("SANAD_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)


def embedding_dimension() -> int:
    raw = os.getenv("SANAD_EMBEDDING_DIM")
    if raw is None:
        return DEFAULT_EMBEDDING_DIM
    return int(raw)


def min_retrieval_score() -> float:
    raw = os.getenv("SANAD_MIN_RETRIEVAL_SCORE")
    if raw is None:
        return DEFAULT_MIN_RETRIEVAL_SCORE
    return float(raw)


def pg_table_name() -> str:
    return os.getenv("SANAD_PG_TABLE", DEFAULT_PG_TABLE)


def ollama_url() -> str:
    return os.getenv("OLLAMA_URL", DEFAULT_OLLAMA_URL)


def ollama_model() -> str:
    return os.getenv("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL)


def llm_api_base() -> str:
    return os.getenv("LLM_API_BASE", DEFAULT_LLM_API_BASE)


def llm_model() -> str:
    return os.getenv("LLM_MODEL", DEFAULT_LLM_MODEL)


def llm_api_key_configured() -> bool:
    return bool(os.getenv("LLM_API_KEY", "").strip())


def llm_provider() -> str:
    raw = os.getenv("SANAD_LLM_PROVIDER", "").strip().lower()
    if raw in _VALID_LLM_PROVIDERS:
        return raw
    if llm_api_key_configured():
        return "nvidia"
    return "retrieval_only"


def query_prefix() -> str:
    model = embedding_model().lower()
    if "e5" in model or "bge" in model:
        return "query: "
    return ""


def passage_prefix() -> str:
    model = embedding_model().lower()
    if "e5" in model or "bge" in model:
        return "passage: "
    return ""