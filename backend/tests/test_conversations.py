import uuid

import database
import memory


def _make_conversation(texts):
    session = "session_" + uuid.uuid4().hex[:12]
    db = database.SessionLocal()
    try:
        for index, text in enumerate(texts):
            memory.add_message(db, session, "user" if index % 2 == 0 else "assistant", text,
                               sentiment="angry" if index % 2 == 0 else None)
    finally:
        db.close()
    return session


def test_customer_only_sees_the_sessions_they_ask_for(client):
    mine = _make_conversation(["Where is my order?", "It shipped."])
    someone_else = _make_conversation(["Secret question", "Secret answer"])
    response = client.get("/conversations/mine", params={"ids": f"{mine},not valid!,"})
    assert response.status_code == 200
    ids = [c["session_id"] for c in response.json()]
    assert ids == [mine] and someone_else not in ids
    assert response.json()[0]["preview"] == "Where is my order?"
    assert response.json()[0]["last_sentiment"] is None       # internal info hidden from customers


def test_my_conversations_with_no_ids_is_empty(client):
    assert client.get("/conversations/mine").json() == []


def test_staff_can_list_and_open_all_conversations(client, agent_headers):
    session = _make_conversation(["Hello", "Hi!"])
    listed = client.get("/conversations", headers=agent_headers).json()
    assert session in [c["session_id"] for c in listed]
    messages = client.get(f"/conversations/{session}", headers=agent_headers).json()
    assert [m["content"] for m in messages] == ["Hello", "Hi!"]
    assert client.get("/conversations/session_doesnotexist", headers=agent_headers).status_code == 404
    assert client.get(f"/conversations/{session}").status_code == 401


def test_messages_keep_insertion_order(client):
    session = _make_conversation([f"message {i}" for i in range(8)])
    history = client.get(f"/chat/history/{session}").json()
    assert [m["content"] for m in history] == [f"message {i}" for i in range(8)]
