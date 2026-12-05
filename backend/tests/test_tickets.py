VALID_FORM = {
    "customer_name": "Asha Rao", "customer_email": "asha@example.com",
    "subject": "Wrong item delivered", "issue": "I received a USB-C hub instead of the laptop stand.",
    "order_id": "ord1002",
}


def _create_public(client, **overrides):
    return client.post("/tickets/public", json={**VALID_FORM, **overrides})


def test_public_ticket_creation_and_sequential_ids(client):
    first = _create_public(client)
    second = _create_public(client)
    assert first.status_code == 201, first.text
    a, b = first.json()["ticket_id"], second.json()["ticket_id"]
    assert a.startswith("TKT-1") and b.startswith("TKT-1")
    assert int(b[4:]) == int(a[4:]) + 1


def test_public_ticket_validation(client):
    assert _create_public(client, issue="too short").status_code == 422
    assert _create_public(client, customer_email="not-an-email").status_code == 422
    assert _create_public(client, customer_name="A").status_code == 422
    assert _create_public(client, order_id="12345").status_code == 422


def test_customer_can_track_own_ticket_only(client, agent_headers):
    ticket_id = _create_public(client).json()["ticket_id"]
    ok = client.post("/tickets/track", json={"ticket_id": ticket_id, "email": "ASHA@example.com"})
    assert ok.status_code == 200 and ok.json()["status"] == "Open"
    wrong = client.post("/tickets/track", json={"ticket_id": ticket_id, "email": "other@example.com"})
    assert wrong.status_code == 404
    assert client.post("/tickets/track", json={"ticket_id": "TKT-99999", "email": "a@b.co"}).status_code == 404
    assert client.post("/tickets/track", json={"ticket_id": ticket_id}).status_code == 422


def test_internal_notes_are_hidden_from_customers(client, agent_headers):
    ticket_id = _create_public(client).json()["ticket_id"]
    client.post(f"/tickets/{ticket_id}/notes", headers=agent_headers, json={"text": "internal only", "internal": True})
    client.post(f"/tickets/{ticket_id}/notes", headers=agent_headers, json={"text": "We are checking.", "internal": False})
    tracked = client.post("/tickets/track", json={"ticket_id": ticket_id, "email": "asha@example.com"}).json()
    details = [e["detail"] for e in tracked["events"]]
    assert "We are checking." in details and "internal only" not in details


def test_staff_can_list_search_filter_and_update(client, agent_headers):
    ticket_id = _create_public(client, subject="Zebracorn glitch report").json()["ticket_id"]

    found = client.get("/tickets", headers=agent_headers, params={"q": "zebracorn"}).json()
    assert [t["ticket_id"] for t in found] == [ticket_id]

    updated = client.patch(f"/tickets/{ticket_id}", headers=agent_headers,
                           json={"status": "In Progress", "priority": "High"})
    assert updated.status_code == 200
    body = updated.json()
    assert body["status"] == "In Progress" and body["priority"] == "High"
    event_types = [e["event_type"] for e in body["events"]]
    assert "status_changed" in event_types and "priority_changed" in event_types

    assert ticket_id in [t["ticket_id"] for t in client.get("/tickets", headers=agent_headers, params={"status": "In Progress"}).json()]
    assert ticket_id not in [t["ticket_id"] for t in client.get("/tickets", headers=agent_headers, params={"status": "Open"}).json()]
    assert ticket_id in [t["ticket_id"] for t in client.get("/tickets", headers=agent_headers, params={"priority": "High"}).json()]

    # persisted: a fresh GET returns the saved values
    again = client.get(f"/tickets/{ticket_id}", headers=agent_headers).json()
    assert again["status"] == "In Progress" and again["priority"] == "High"


def test_update_validation_and_not_found(client, agent_headers):
    ticket_id = _create_public(client).json()["ticket_id"]
    assert client.patch(f"/tickets/{ticket_id}", headers=agent_headers, json={"status": "Done"}).status_code == 422
    assert client.patch(f"/tickets/{ticket_id}", headers=agent_headers, json={}).status_code == 400
    assert client.patch(f"/tickets/{ticket_id}", headers=agent_headers, json={"bogus": 1}).status_code == 422
    assert client.patch("/tickets/TKT-00000", headers=agent_headers, json={"status": "Open"}).status_code == 404
    assert client.get("/tickets/TKT-00000", headers=agent_headers).status_code == 404


def test_staff_can_create_ticket_with_priority(client, agent_headers):
    response = client.post("/tickets", headers=agent_headers, json={**VALID_FORM, "priority": "High"})
    assert response.status_code == 201
    assert response.json()["priority"] == "High" and response.json()["source"] == "staff"


def test_csv_export_requires_login_and_neutralises_formulas(client, agent_headers):
    _create_public(client, subject="=HYPERLINK(evil)")
    assert client.get("/tickets/export/csv").status_code == 401
    exported = client.get("/tickets/export/csv", headers=agent_headers)
    assert exported.status_code == 200 and "text/csv" in exported.headers["content-type"]
    assert "'=HYPERLINK(evil)" in exported.text
