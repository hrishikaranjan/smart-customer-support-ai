import auth


def test_password_hash_roundtrip():
    password_hash, salt = auth.hash_password("secret-123")
    assert password_hash != "secret-123"
    assert auth.verify_password("secret-123", password_hash, salt)
    assert not auth.verify_password("wrong", password_hash, salt)


def test_token_roundtrip_and_tamper_detection():
    token = auth.create_token("alice", "agent")
    user = auth.verify_token(token)
    assert user and user.username == "alice" and user.role == "agent"
    assert auth.verify_token(token + "x") is None
    assert auth.verify_token("garbage") is None


def test_expired_token_is_rejected():
    assert auth.verify_token(auth.create_token("alice", "agent", ttl=-5)) is None


def test_login_success_and_failure(client):
    ok = client.post("/auth/login", json={"username": "admin", "password": "admin-pass-1"})
    assert ok.status_code == 200 and ok.json()["role"] == "admin"
    bad = client.post("/auth/login", json={"username": "admin", "password": "nope"})
    assert bad.status_code == 401


def test_login_is_rate_limited(client):
    statuses = [client.post("/auth/login", json={"username": "x", "password": "y"}).status_code for _ in range(12)]
    assert statuses[-1] == 429


def test_protected_endpoints_require_login(client):
    assert client.get("/tickets").status_code == 401
    assert client.get("/dashboard/overview").status_code == 401
    assert client.get("/conversations").status_code == 401
    assert client.get("/kb").status_code == 401
    assert client.get("/tickets", headers={"Authorization": "Bearer invalid"}).status_code == 401


def test_agent_cannot_use_admin_endpoints(client, agent_headers, admin_headers):
    assert client.get("/kb", headers=agent_headers).status_code == 403
    assert client.get("/tickets", headers=agent_headers).status_code == 200
    assert client.get("/kb", headers=admin_headers).status_code == 200
