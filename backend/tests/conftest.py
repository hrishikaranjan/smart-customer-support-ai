"""
Test setup. Environment variables are set BEFORE the app is imported so the tests use a
throw-away SQLite file and index folder, never your real support.db.
Gemini and embeddings are always mocked: tests need no API key and no internet.
"""

import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="smartsupport-tests-")
os.environ.update({
    "DATABASE_URL": f"sqlite:///{_TMP}/test.db",
    "INDEX_DIR": os.path.join(_TMP, "index"),
    "APP_ENV": "test",
    "GEMINI_API_KEY": "test-key",
    "ADMIN_PASSWORD": "admin-pass-1",
    "AGENT_PASSWORD": "agent-pass-1",
    "AUTH_SECRET": "test-secret",
    "DISABLE_INDEX_BOOT": "1",          # do not build the FAISS index at startup
})

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import ratelimit  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from main import app
    with TestClient(app) as test_client:   # runs the lifespan: creates tables + seeds users/FAQs
        yield test_client


@pytest.fixture(autouse=True)
def _fresh_rate_limits():
    ratelimit.reset()
    yield


def _login(client, username, password):
    response = client.post("/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


@pytest.fixture(scope="session")
def admin_headers(client):
    return _login(client, "admin", "admin-pass-1")


@pytest.fixture(scope="session")
def agent_headers(client):
    return _login(client, "agent", "agent-pass-1")


@pytest.fixture()
def db():
    import database
    session = database.SessionLocal()
    try:
        yield session
    finally:
        session.close()
