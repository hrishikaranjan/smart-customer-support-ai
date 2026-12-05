import uuid

import pytest

import gemini_client
import rag
import sentiment
from tests.fakes import ApiLikeError, FakeClient, text_response, tool_response

NO_MATCH = rag.RagResult(matched=False)


def new_session():
    return "session_" + uuid.uuid4().hex[:12]


@pytest.fixture()
def use_fake_gemini(monkeypatch):
    """Install a scripted fake Gemini client; returns a function(script) -> FakeClient."""
    sentiment._cache.clear()

    def install(script, rag_result=NO_MATCH):
        fake = FakeClient(script)
        monkeypatch.setattr(gemini_client, "get_client", lambda: fake)
        monkeypatch.setattr(rag, "retrieve", lambda message, previous=None: rag_result)
        monkeypatch.setattr(gemini_client.time, "sleep", lambda _seconds: None)  # no real waiting on retries
        return fake

    return install


def test_order_question_runs_a_real_tool_and_returns_a_card(client, use_fake_gemini):
    use_fake_gemini([tool_response("get_order_status", {"order_id": "ORD1001"}),
                     text_response("Your order ORD1001 has shipped.")])
    session = new_session()
    response = client.post("/chat", json={"session_id": session, "message": "Where is ORD1001?"})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["reply"] == "Your order ORD1001 has shipped."
    assert body["cards"][0]["type"] == "order"
    assert body["cards"][0]["data"]["product"] == "Wireless Headphones"
    assert body["cards"][0]["data"]["is_sample_data"] is True
    assert body["response_ms"] >= 0

    history = client.get(f"/chat/history/{session}").json()
    assert [m["role"] for m in history] == ["user", "assistant"]
    assert history[1]["cards"][0]["type"] == "order"      # cards survive a page refresh


def test_invalid_order_id_is_reported_not_invented(client, use_fake_gemini):
    fake = use_fake_gemini([tool_response("get_order_status", {"order_id": "ORD9999"}),
                            text_response("I could not find order ORD9999.")])
    body = client.post("/chat", json={"session_id": new_session(), "message": "Status of ORD9999?"}).json()
    assert body["cards"] == []           # no card for a lookup that found nothing
    assert "could not find" in body["reply"]


def test_tool_failure_does_not_crash_the_chat(client, use_fake_gemini):
    use_fake_gemini([tool_response("get_order_status", {"wrong_argument": 1}),
                     text_response("Sorry, I could not look that up. Shall I create a ticket?")])
    response = client.post("/chat", json={"session_id": new_session(), "message": "Where is my order?"})
    assert response.status_code == 200
    assert "ticket" in response.json()["reply"]


def test_angry_customer_gets_a_ticket_with_ai_summary(client, use_fake_gemini, agent_headers):
    use_fake_gemini([text_response("I understand, let me help.")])
    session = new_session()
    body = client.post("/chat", json={"session_id": session, "message": "This is ridiculous, nobody helps me!"}).json()
    assert body["sentiment"] == "angry"
    assert body["escalated"] is True and body["ticket_id"].startswith("TKT-")
    assert "support ticket" in body["reply"]

    ticket = client.get(f"/tickets/{body['ticket_id']}", headers=agent_headers).json()
    assert ticket["priority"] == "High" and ticket["source"] == "ai_agent"
    assert ticket["summary"] and "upset" in ticket["summary"]


def test_second_angry_message_does_not_create_a_duplicate_ticket(client, use_fake_gemini, agent_headers):
    use_fake_gemini([text_response("Sorry about that."), text_response("Still looking into it.")])
    session = new_session()
    first = client.post("/chat", json={"session_id": session, "message": "This is ridiculous!"}).json()
    second = client.post("/chat", json={"session_id": session, "message": "Ridiculous, still nothing!"}).json()
    assert first["escalated"] is True and second["escalated"] is False
    tickets = [t for t in client.get("/tickets", headers=agent_headers, params={"limit": 500}).json()
               if t["session_id"] == session]
    assert len(tickets) == 1


def test_rate_limit_error_returns_429_and_leaves_no_orphan_message(client, use_fake_gemini):
    use_fake_gemini([ApiLikeError(429), ApiLikeError(429), ApiLikeError(429)])
    session = new_session()
    response = client.post("/chat", json={"session_id": session, "message": "Hello there"})
    assert response.status_code == 429
    assert "too many requests" in response.json()["detail"].lower()
    assert "boom" not in response.text                       # raw error text is never leaked
    assert client.get(f"/chat/history/{session}").json() == []   # failed message removed -> safe retry


def test_service_outage_returns_503(client, use_fake_gemini):
    use_fake_gemini([ApiLikeError(503)] * 3)
    response = client.post("/chat", json={"session_id": new_session(), "message": "Hello there"})
    assert response.status_code == 503


def test_transient_error_is_retried_and_then_succeeds(client, use_fake_gemini):
    use_fake_gemini([ApiLikeError(503), text_response("Hi! How can I help?")])
    response = client.post("/chat", json={"session_id": new_session(), "message": "Hello there"})
    assert response.status_code == 200 and response.json()["reply"].startswith("Hi!")


def test_bad_api_key_gives_a_safe_message(client, use_fake_gemini):
    use_fake_gemini([ApiLikeError(403, "API key not valid: secret-abc")])
    response = client.post("/chat", json={"session_id": new_session(), "message": "Hello there"})
    assert response.status_code == 500
    assert "secret-abc" not in response.text


def test_unavailable_knowledge_base_is_flagged_to_the_model(client, monkeypatch, use_fake_gemini):
    fake = use_fake_gemini([text_response("Sorry, I cannot check our policy right now.")])

    def broken(message, previous=None):
        raise RuntimeError("faiss exploded")

    monkeypatch.setattr(rag, "retrieve", broken)
    response = client.post("/chat", json={"session_id": new_session(), "message": "What is the refund policy?"})
    assert response.status_code == 200
    assert "temporarily unavailable" in fake.models.system_instructions[0]


def test_retrieved_sources_are_returned_and_grounded_in_the_prompt(client, use_fake_gemini):
    result = rag.RagResult(context="[Source: refund_policy.txt]\nRefunds within 14 days.",
                           sources=["refund_policy.txt"], matched=True)
    fake = use_fake_gemini([text_response("Refunds are possible within 14 days.")], rag_result=result)
    body = client.post("/chat", json={"session_id": new_session(), "message": "Refund policy?"}).json()
    assert body["sources"] == ["refund_policy.txt"]
    assert "Refunds within 14 days." in fake.models.system_instructions[0]


def test_no_match_tells_the_model_not_to_guess(client, use_fake_gemini):
    fake = use_fake_gemini([text_response("I do not have that information. Shall I create a ticket?")])
    client.post("/chat", json={"session_id": new_session(), "message": "Do you sell cars?"})
    assert "Do not guess" in fake.models.system_instructions[0]


def test_follow_up_uses_conversation_memory(client, use_fake_gemini):
    fake = use_fake_gemini([text_response("It has shipped."), text_response("Expected on 2026-08-30.")])
    session = new_session()
    client.post("/chat", json={"session_id": session, "message": "Status of ORD1001?"})
    client.post("/chat", json={"session_id": session, "message": "When will it arrive?"})
    assert len(client.get(f"/chat/history/{session}").json()) == 4


def test_chat_input_validation(client):
    assert client.post("/chat", json={"session_id": "x", "message": "hi"}).status_code == 422
    assert client.post("/chat", json={"session_id": new_session(), "message": ""}).status_code == 422
    assert client.post("/chat", json={"session_id": new_session(), "message": "x" * 2001}).status_code == 422
    assert client.post("/chat", json={"message": "hi"}).status_code == 422


def test_chat_is_rate_limited(client, use_fake_gemini):
    use_fake_gemini([text_response("ok")] * 30)
    statuses = [client.post("/chat", json={"session_id": new_session(), "message": "hello"}).status_code
                for _ in range(22)]
    assert statuses[:20] == [200] * 20 and statuses[-1] == 429


def test_missing_api_key_returns_clear_error(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setattr(gemini_client, "_client", None)
    response = client.post("/chat", json={"session_id": new_session(), "message": "Hello there"})
    assert response.status_code == 500 and "GEMINI_API_KEY" in response.json()["detail"]
