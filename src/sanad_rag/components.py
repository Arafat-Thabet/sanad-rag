from __future__ import annotations

from haystack_integrations.components.embedders.sentence_transformers import (
    SentenceTransformersDocumentEmbedder,
    SentenceTransformersTextEmbedder,
)
from sanad_rag.config import (
    embedding_model,
    llm_provider,
    llm_api_base,
    llm_api_key_configured,
    llm_model,
    ollama_model,
    ollama_url,
    passage_prefix,
    query_prefix,
)

_text_embedder_cache: SentenceTransformersTextEmbedder | None = None


def make_text_embedder(*, progress_bar: bool = False) -> SentenceTransformersTextEmbedder:
    global _text_embedder_cache
    if _text_embedder_cache is not None:
        return _text_embedder_cache
    embedder = SentenceTransformersTextEmbedder(
        model=embedding_model(),
        prefix=query_prefix(),
        normalize_embeddings=True,
        progress_bar=progress_bar,
    )
    embedder.warm_up()
    _text_embedder_cache = embedder
    return embedder


def make_document_embedder(*, progress_bar: bool = False) -> SentenceTransformersDocumentEmbedder:
    embedder = SentenceTransformersDocumentEmbedder(
        model=embedding_model(),
        prefix=passage_prefix(),
        normalize_embeddings=True,
        progress_bar=progress_bar,
    )
    embedder.warm_up()
    return embedder


def make_ollama_generator():
    from haystack_integrations.components.generators.ollama import OllamaChatGenerator

    return OllamaChatGenerator(
        model=ollama_model(),
        url=ollama_url(),
        generation_kwargs={"temperature": 0.2, "num_predict": 512},
    )


def make_nvidia_generator():
    from haystack.components.generators.chat import OpenAIChatGenerator
    from haystack.utils import Secret

    return OpenAIChatGenerator(
        api_key=Secret.from_env_var("LLM_API_KEY"),
        model=llm_model(),
        api_base_url=llm_api_base(),
        generation_kwargs={"temperature": 0.2, "max_tokens": 512},
    )


def make_chat_generator():
    provider = llm_provider()
    if provider == "retrieval_only":
        return None
    if provider == "ollama":
        return make_ollama_generator()
    if provider == "nvidia":
        if not llm_api_key_configured():
            return None
        return make_nvidia_generator()
    return None