import pytest

import vector_store
from gemini_client import GeminiError


@pytest.fixture()
def fake_rebuild(monkeypatch):
    calls = []

    def rebuild(db):
        calls.append(1)
        return {"ready": True, "building": False, "chunk_count": 9, "built_at": "now", "stale": False, "error": None}

    monkeypatch.setattr(vector_store, "rebuild", rebuild)
    return calls


FAQ = {"title": "Do you sell gift cards?", "content": "Yes, gift cards are sold at checkout in 10 and 25 dollar amounts.",
       "category": "Payments"}


def test_overview_lists_policies_and_seeded_faqs(client, admin_headers):
    body = client.get("/kb", headers=admin_headers).json()
    assert {"refund_policy.txt", "shipping_policy.txt"} <= {p["name"] for p in body["policies"]}
    assert "faq.txt" not in [p["name"] for p in body["policies"]]
    assert len(body["faqs"]) >= 5
    assert "chunk_count" in body["index"]


def test_faq_create_update_delete_rebuilds_the_index(client, admin_headers, fake_rebuild):
    created = client.post("/kb/faqs", headers=admin_headers, json=FAQ)
    assert created.status_code == 201, created.text
    faq_id = created.json()["faq"]["id"]
    assert created.json()["index_updated"] is True and len(fake_rebuild) == 1

    updated = client.put(f"/kb/faqs/{faq_id}", headers=admin_headers,
                         json={**FAQ, "content": "Yes, gift cards are available in 50 dollar amounts too."})
    assert updated.status_code == 200 and "50 dollar" in updated.json()["faq"]["content"]
    assert len(fake_rebuild) == 2

    listed = client.get("/kb", headers=admin_headers).json()["faqs"]
    assert any(f["id"] == faq_id and "50 dollar" in f["content"] for f in listed)      # persisted

    deleted = client.delete(f"/kb/faqs/{faq_id}", headers=admin_headers)
    assert deleted.status_code == 200 and len(fake_rebuild) == 3
    assert all(f["id"] != faq_id for f in client.get("/kb", headers=admin_headers).json()["faqs"])
    assert client.delete(f"/kb/faqs/{faq_id}", headers=admin_headers).status_code == 404


def test_duplicate_question_is_rejected(client, admin_headers, fake_rebuild):
    client.post("/kb/faqs", headers=admin_headers, json={**FAQ, "title": "Unique duplicate check question?"})
    again = client.post("/kb/faqs", headers=admin_headers, json={**FAQ, "title": "unique DUPLICATE check question?"})
    assert again.status_code == 409


def test_faq_validation(client, admin_headers, fake_rebuild):
    assert client.post("/kb/faqs", headers=admin_headers, json={"title": "abc", "content": "too short"}).status_code == 422
    assert client.post("/kb/faqs", headers=admin_headers, json={"title": "Valid question here?"}).status_code == 422


def test_failed_rebuild_is_reported_honestly(client, admin_headers, monkeypatch):
    def failing(db):
        raise GeminiError("The AI assistant is receiving too many requests right now.", 429)

    monkeypatch.setattr(vector_store, "rebuild", failing)
    created = client.post("/kb/faqs", headers=admin_headers,
                          json={**FAQ, "title": "Rebuild failure honesty question?"})
    assert created.status_code == 201                       # the FAQ itself was saved
    assert created.json()["index_updated"] is False
    assert "NOT up to date" in created.json()["message"]

    manual = client.post("/kb/rebuild", headers=admin_headers)
    assert manual.status_code == 429                        # explicit rebuild surfaces the real error


def test_knowledge_base_endpoints_are_admin_only(client, agent_headers):
    assert client.post("/kb/faqs", headers=agent_headers, json=FAQ).status_code == 403
    assert client.post("/kb/rebuild", headers=agent_headers).status_code == 403
    assert client.post("/kb/faqs", json=FAQ).status_code == 401
