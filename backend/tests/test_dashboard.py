def _overview(client, headers):
    response = client.get("/dashboard/overview", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def _ticket_form(**overrides):
    return {"customer_name": "Dash Board", "customer_email": "dash@example.com",
            "subject": "Dashboard test", "issue": "Testing that the dashboard numbers move.", **overrides}


def test_dashboard_numbers_come_from_the_database(client, agent_headers):
    before = _overview(client, agent_headers)
    ticket_id = client.post("/tickets/public", json=_ticket_form()).json()["ticket_id"]
    after_create = _overview(client, agent_headers)
    assert after_create["total_tickets"] == before["total_tickets"] + 1
    assert after_create["open_tickets"] == before["open_tickets"] + 1

    client.patch(f"/tickets/{ticket_id}", headers=agent_headers, json={"status": "Resolved", "priority": "High"})
    after_update = _overview(client, agent_headers)
    assert after_update["open_tickets"] == before["open_tickets"]
    assert after_update["resolved_tickets"] == before["resolved_tickets"] + 1
    assert after_update["total_tickets"] == after_create["total_tickets"]


def test_distributions_always_list_every_label(client, agent_headers):
    data = _overview(client, agent_headers)
    assert [i["label"] for i in data["status_distribution"]] == ["Open", "In Progress", "Pending", "Resolved"]
    assert [i["label"] for i in data["priority_distribution"]] == ["Low", "Medium", "High"]
    assert sum(i["count"] for i in data["status_distribution"]) == data["total_tickets"]
    assert len(data["recent_tickets"]) <= 6


def test_legacy_stats_endpoint_still_works(client, agent_headers):
    response = client.get("/dashboard/stats", headers=agent_headers)
    assert response.status_code == 200 and "escalated_tickets" in response.json()
