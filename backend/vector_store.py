"""
vector_store.py

FAISS index over the knowledge base, kept in memory and cached on disk.

Knowledge base = (1) policy documents: knowledge_base/*.txt (read-only files)
               + (2) FAQ entries stored in the database (admin can add/edit/delete).

Key behaviours (fixes from the audit):
  * The index is rebuilt whenever FAQ entries change (rebuild(db)), so RAG
    really uses updated knowledge. A content fingerprint tells us when the
    index on disk is stale.
  * Searching never calls the embeddings API for documents - only for the
    one user question (cached). Documents are embedded only when rebuilding.
  * A rebuild embeds outside the lock and swaps the new index in atomically,
    so chat keeps working (with the old index) while an admin rebuilds.
"""

import os
import json
import glob
import hashlib
import logging
import threading
from datetime import datetime, timezone
from typing import List, Optional

import faiss
from sqlalchemy.orm import Session

import embeddings
import models

logger = logging.getLogger("smartsupport.vectors")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KB_DIR = os.path.join(BASE_DIR, "knowledge_base")
INDEX_DIR = os.getenv("INDEX_DIR", os.path.join(BASE_DIR, "index_store"))
INDEX_PATH = os.path.join(INDEX_DIR, "kb.index")
CHUNKS_PATH = os.path.join(INDEX_DIR, "chunks.json")
META_PATH = os.path.join(INDEX_DIR, "meta.json")

# faq.txt is only the seed for FAQ entries; the live FAQs come from the database.
FAQ_SEED_FILE = "faq.txt"

CHUNK_SIZE = 700      # characters per chunk
CHUNK_OVERLAP = 100   # characters shared between consecutive chunks

_state_lock = threading.RLock()     # protects the in-memory index/chunks/meta
_rebuild_lock = threading.Lock()    # only one rebuild at a time
_index = None
_chunks: List[dict] = []
_meta: dict = {}
_building = False
_last_error: Optional[str] = None


# ------------------------------------------------------------------ chunking

def _chunk_text(text: str, source: str) -> List[dict]:
    """Split text into overlapping character windows (simple, explainable)."""
    text = " ".join(text.split())
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        piece = text[start:end].strip()
        if piece:
            chunks.append({"text": piece, "source": source})
        if end == len(text):
            break
        start = end - CHUNK_OVERLAP
    return chunks


def policy_files() -> List[str]:
    return [p for p in sorted(glob.glob(os.path.join(KB_DIR, "*.txt")))
            if os.path.basename(p) != FAQ_SEED_FILE]


def collect_chunks(db: Session) -> List[dict]:
    """Everything that should be searchable: policy files + FAQ entries."""
    chunks: List[dict] = []
    for path in policy_files():
        with open(path, "r", encoding="utf-8") as f:
            chunks.extend(_chunk_text(f.read(), os.path.basename(path)))
    for entry in db.query(models.KBEntry).order_by(models.KBEntry.id).all():
        chunks.extend(_chunk_text(f"Q: {entry.title} A: {entry.content}", f"FAQ: {entry.title}"))
    return chunks


def fingerprint(chunks: List[dict]) -> str:
    payload = json.dumps([[c["source"], c["text"]] for c in chunks], ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ build / load

def _save_to_disk(index, chunks: List[dict], meta: dict) -> None:
    os.makedirs(INDEX_DIR, exist_ok=True)
    faiss.write_index(index, INDEX_PATH)
    with open(CHUNKS_PATH, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False)
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump(meta, f)


def load_from_disk() -> bool:
    """Load a previously built index into memory. Returns True if one existed."""
    global _index, _chunks, _meta
    if not all(os.path.exists(p) for p in (INDEX_PATH, CHUNKS_PATH, META_PATH)):
        return False
    try:
        index = faiss.read_index(INDEX_PATH)
        with open(CHUNKS_PATH, "r", encoding="utf-8") as f:
            chunks = json.load(f)
        with open(META_PATH, "r", encoding="utf-8") as f:
            meta = json.load(f)
    except Exception:
        logger.exception("Could not read the saved index; it will be rebuilt.")
        return False
    with _state_lock:
        _index, _chunks, _meta = index, chunks, meta
    return True


def rebuild(db: Session) -> dict:
    """Re-embed the whole knowledge base and swap in the new index.

    Raises GeminiError if embedding fails; the previous index (if any) stays active.
    """
    global _index, _chunks, _meta, _building, _last_error
    with _rebuild_lock:
        with _state_lock:
            _building = True
        try:
            chunks = collect_chunks(db)
            if not chunks:
                with _state_lock:
                    _index, _chunks = None, []
                    _meta = {"chunk_count": 0, "built_at": _now_iso(), "fingerprint": fingerprint([])}
                    _last_error = None
                for path in (INDEX_PATH, CHUNKS_PATH, META_PATH):
                    if os.path.exists(path):
                        os.remove(path)
                return status(db)

            vectors = embeddings.embed_documents([c["text"] for c in chunks])  # network call, no lock held
            faiss.normalize_L2(vectors)
            index = faiss.IndexFlatIP(vectors.shape[1])  # inner product on unit vectors = cosine similarity
            index.add(vectors)
            meta = {"chunk_count": len(chunks), "built_at": _now_iso(), "fingerprint": fingerprint(chunks)}
            _save_to_disk(index, chunks, meta)
            with _state_lock:
                _index, _chunks, _meta = index, chunks, meta
                _last_error = None
            logger.info("Knowledge-base index rebuilt: %d chunks", len(chunks))
            return status(db)
        except Exception as exc:
            with _state_lock:
                _last_error = getattr(exc, "user_message", None) or str(exc)
            raise
        finally:
            with _state_lock:
                _building = False


def ensure_ready(db: Session) -> None:
    """Startup helper: load the saved index, rebuild only if missing or stale."""
    load_from_disk()
    current = fingerprint(collect_chunks(db))
    with _state_lock:
        have_index = _index is not None
        built = _meta.get("fingerprint")
    if not have_index or built != current:
        rebuild(db)


# ------------------------------------------------------------------ search / status

def search(query: str, top_k: int = 3) -> List[dict]:
    """Return the top_k most similar chunks. Empty list if there is no index yet."""
    with _state_lock:
        index, chunks = _index, _chunks
    if index is None or not chunks:
        return []

    query_vector = embeddings.embed_query(query).reshape(1, -1).copy()
    faiss.normalize_L2(query_vector)
    scores, indices = index.search(query_vector, min(top_k, len(chunks)))

    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx == -1:
            continue
        results.append({"text": chunks[idx]["text"], "source": chunks[idx]["source"], "score": float(score)})
    return results


def status(db: Optional[Session] = None) -> dict:
    with _state_lock:
        info = {
            "ready": _index is not None,
            "building": _building,
            "chunk_count": int(_meta.get("chunk_count", 0)),
            "built_at": _meta.get("built_at"),
            "stale": None,
            "error": _last_error,
        }
        built_fingerprint = _meta.get("fingerprint")
    if db is not None:
        try:
            info["stale"] = fingerprint(collect_chunks(db)) != built_fingerprint
        except Exception:
            logger.exception("Could not compute index staleness")
    return info


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
