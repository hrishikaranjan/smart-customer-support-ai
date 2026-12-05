"""
embeddings.py

Gemini embeddings with batching, retries and a small query cache.

  * embed_documents(): knowledge-base chunks, sent in batches.
  * embed_query(): one user question. Repeated questions are served from an
    in-memory LRU cache, so they do not cost another API call.
"""

from functools import lru_cache
from typing import List

import numpy as np
from google.genai import types

import gemini_client

BATCH_SIZE = 50  # chunks per embed_content request


def _embed(texts: List[str], task_type: str) -> List[List[float]]:
    client = gemini_client.get_client()

    def call():
        response = client.models.embed_content(
            model=gemini_client.EMBEDDING_MODEL,
            contents=texts,
            config=types.EmbedContentConfig(task_type=task_type),
        )
        return [list(e.values) for e in response.embeddings]

    return gemini_client.call_with_retry(call, label=f"embed[{task_type}]")


def embed_documents(texts: List[str]) -> np.ndarray:
    """Embed knowledge-base chunks (task type RETRIEVAL_DOCUMENT)."""
    vectors: List[List[float]] = []
    for start in range(0, len(texts), BATCH_SIZE):
        vectors.extend(_embed(texts[start:start + BATCH_SIZE], "RETRIEVAL_DOCUMENT"))
    return np.array(vectors, dtype="float32")


@lru_cache(maxsize=256)
def _embed_query_cached(normalized_text: str) -> tuple:
    return tuple(_embed([normalized_text], "RETRIEVAL_QUERY")[0])


def embed_query(text: str) -> np.ndarray:
    """Embed one user question (task type RETRIEVAL_QUERY), cached by text."""
    normalized = " ".join(text.lower().split())[:500]
    return np.array(_embed_query_cached(normalized), dtype="float32")
