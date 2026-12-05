"""
rag.py

Retrieval step of RAG. Given the customer's message it returns the knowledge
chunks that are similar enough, plus their sources (shown in the chat UI).

Improvements over the first version:
  * Short follow-ups ("what about damaged items?") are combined with the
    previous customer message so retrieval has enough context.
  * The similarity threshold is configurable (RAG_MIN_SCORE).
  * The result says whether the knowledge base was available at all, so the
    agent can tell "nothing matched" apart from "search is broken".
"""

import os
import logging
from dataclasses import dataclass, field
from typing import List, Optional

import vector_store

logger = logging.getLogger("smartsupport.rag")

MIN_SCORE = float(os.getenv("RAG_MIN_SCORE", "0.55"))
TOP_K = int(os.getenv("RAG_TOP_K", "3"))


@dataclass
class RagResult:
    context: str = ""
    sources: List[str] = field(default_factory=list)
    available: bool = True       # False when retrieval itself failed
    matched: bool = False        # True when at least one chunk passed the threshold


def build_query(message: str, previous_user_message: Optional[str]) -> str:
    """Follow-ups of 5 words or fewer get the previous question prepended."""
    if previous_user_message and len(message.split()) <= 5:
        return f"{previous_user_message} {message}"
    return message


def retrieve(message: str, previous_user_message: Optional[str] = None) -> RagResult:
    """Search the knowledge base. Raises on failure; callers decide how to degrade."""
    results = vector_store.search(build_query(message, previous_user_message), top_k=TOP_K)
    relevant = [r for r in results if r["score"] >= MIN_SCORE]
    if not relevant:
        return RagResult(matched=False)

    blocks = [f"[Source: {r['source']}]\n{r['text']}" for r in relevant]
    sources: List[str] = []
    for r in relevant:
        if r["source"] not in sources:
            sources.append(r["source"])
    return RagResult(context="\n\n".join(blocks), sources=sources, matched=True)
