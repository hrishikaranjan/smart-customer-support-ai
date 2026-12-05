"""RAG tests with deterministic fake embeddings (bag-of-words hashing) - real FAISS, no network."""

import re
import zlib

import numpy as np
import pytest

import database
import embeddings
import models
import rag
import seed
import vector_store


def _vector(text, dim=512):
    vector = np.zeros(dim, dtype="float32")
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        vector[zlib.crc32(word.encode()) % dim] += 1.0
    return vector


@pytest.fixture(autouse=True)
def fake_embeddings(monkeypatch):
    monkeypatch.setattr(embeddings, "embed_documents", lambda texts: np.vstack([_vector(t) for t in texts]))
    monkeypatch.setattr(embeddings, "embed_query", lambda text: _vector(text))


@pytest.fixture()
def session(client):
    db = database.SessionLocal()
    yield db
    db.close()


def test_chunking_overlap_and_limits():
    text = "word " * 600
    chunks = vector_store._chunk_text(text, "demo.txt")
    assert len(chunks) >= 4
    assert all(len(c["text"]) <= vector_store.CHUNK_SIZE for c in chunks)
    assert all(c["source"] == "demo.txt" for c in chunks)
    assert vector_store._chunk_text("   ", "empty.txt") == []


def test_faq_file_is_parsed_into_question_answer_pairs():
    path = vector_store.os.path.join(vector_store.KB_DIR, vector_store.FAQ_SEED_FILE)
    pairs = seed.parse_faq_file(open(path, encoding="utf-8").read())
    assert len(pairs) >= 5
    assert all(question and answer for question, answer in pairs)


def test_index_is_built_and_search_finds_the_right_document(session):
    status = vector_store.rebuild(session)
    assert status["ready"] and status["chunk_count"] > 5 and status["stale"] is False
    # Toy bag-of-words embeddings: the right document must be among the top 3 results.
    top = vector_store.search("how long does a refund take to be processed", top_k=3)
    assert "refund_policy.txt" in [r["source"] for r in top]
    top = vector_store.search("warranty claim for a defective product", top_k=3)
    assert "warranty_policy.txt" in [r["source"] for r in top]


def test_updated_faq_is_used_after_rebuild(session):
    vector_store.rebuild(session)
    assert not [r for r in vector_store.search("zebracorn quarantine procedure", 3) if "zebracorn" in r["text"].lower()]

    entry = models.KBEntry(title="What is the zebracorn quarantine procedure?",
                           content="Zebracorn orders are quarantined for 48 hours before dispatch.", updated_by="test")
    session.add(entry)
    session.commit()
    assert vector_store.status(session)["stale"] is True        # DB changed, index not yet

    vector_store.rebuild(session)
    assert vector_store.status(session)["stale"] is False
    top = vector_store.search("zebracorn quarantine procedure", 3)
    assert top[0]["source"].startswith("FAQ:") and "zebracorn" in top[0]["text"].lower()

    session.delete(entry)                                         # deleted FAQ disappears again
    session.commit()
    vector_store.rebuild(session)
    assert not [r for r in vector_store.search("zebracorn quarantine procedure", 3) if "zebracorn" in r["text"].lower()]


def test_index_survives_restart_by_loading_from_disk(session):
    vector_store.rebuild(session)
    vector_store._index, vector_store._chunks, vector_store._meta = None, [], {}
    assert vector_store.load_from_disk() is True
    assert vector_store.search("shipping time", 1)


def test_retrieve_applies_threshold_and_returns_sources(session, monkeypatch):
    monkeypatch.setattr(rag, "MIN_SCORE", 0.2)   # toy embeddings score lower than real Gemini ones
    vector_store.rebuild(session)
    matched = rag.retrieve("how long does a refund take to be processed")
    assert matched.matched and "refund_policy.txt" in matched.sources and "[Source:" in matched.context
    unrelated = rag.retrieve("qwxzv plmkjh")
    assert not unrelated.matched and unrelated.context == "" and unrelated.available


def test_short_follow_up_is_combined_with_the_previous_question():
    assert rag.build_query("and for damaged items?", "What is your refund policy?") == \
        "What is your refund policy? and for damaged items?"
    long_question = "Please tell me everything about your shipping options to Canada"
    assert rag.build_query(long_question, "previous") == long_question
    assert rag.build_query("hello", None) == "hello"


def test_empty_knowledge_base_gives_no_results(session, monkeypatch):
    monkeypatch.setattr(vector_store, "collect_chunks", lambda db: [])
    status = vector_store.rebuild(session)
    assert status["ready"] is False and status["chunk_count"] == 0
    assert vector_store.search("anything", 3) == []
