import os
import time

import fakeredis
import httpx
import jwt
import openai
import pytest
import redis
from fastapi.testclient import TestClient

os.environ.update({
    "LLM_API_KEY": "test-key-not-a-real-credential",
    "LLM_BASE_URL": "https://example.invalid/v1",
    "LLM_MODEL": "test-model",
    "REDIS_URL": "redis://localhost:6379/0",
    "JWT_SECRET": "test-secret-with-more-than-thirty-two-characters",
})

import app as support_app


SECRET = os.environ["JWT_SECRET"]


@pytest.fixture
def client(monkeypatch):
    store = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(support_app, "store", store)
    monkeypatch.setattr(support_app, "chat", lambda *args: "test reply")
    monkeypatch.setattr(support_app, "RATE_LIMIT", 1)
    return TestClient(support_app.app), store


def make_token():
    return jwt.encode({"sub": "cust-test", "exp": int(time.time()) + 60}, SECRET, algorithm="HS256")


def test_missing_token_returns_401(client):
    test_client, _ = client
    response = test_client.post("/chat", json={"message": "hello"})
    assert response.status_code == 401


def test_rate_limit_returns_429(client):
    test_client, _ = client
    headers = {"Authorization": f"Bearer {make_token()}"}
    assert test_client.post("/chat", headers=headers, json={"message": "hello"}).status_code == 200
    response = test_client.post("/chat", headers=headers, json={"message": "again"})
    assert response.status_code == 429


def test_llm_failure_is_logged_and_returns_503(client, monkeypatch, caplog):
    test_client, _ = client
    error = openai.APIError(
        "provider unavailable",
        request=httpx.Request("POST", "https://example.invalid/v1/chat/completions"),
        body=None,
    )
    monkeypatch.setattr(support_app, "chat", lambda *args: (_ for _ in ()).throw(error))

    with caplog.at_level("ERROR"):
        response = test_client.post(
            "/chat",
            headers={"Authorization": f"Bearer {make_token()}"},
            json={"message": "hello"},
        )

    assert response.status_code == 503
    assert response.json()["detail"] == "Language model is temporarily unavailable"
    assert "LLM request failed during chat" in caplog.text


def test_redis_failure_is_logged_and_returns_503(client, monkeypatch, caplog):
    test_client, _ = client

    def fail_incr(_key):
        raise redis.RedisError("redis unavailable")

    monkeypatch.setattr(support_app.store, "incr", fail_incr)
    with caplog.at_level("ERROR"):
        response = test_client.post(
            "/chat",
            headers={"Authorization": f"Bearer {make_token()}"},
            json={"message": "hello"},
        )

    assert response.status_code == 503
    assert response.json()["detail"] == "Chat storage is temporarily unavailable"
    assert "Redis request failed during chat" in caplog.text
