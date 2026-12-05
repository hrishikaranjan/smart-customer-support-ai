def test_health_reports_status_without_leaking_secrets(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok" and body["database"] == "ok"
    assert body["gemini_configured"] is True
    assert "test-key" not in response.text
