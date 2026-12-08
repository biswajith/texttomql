"""Tests for API key authentication, startup fail-closed behaviour and CORS."""

import importlib
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

import api_server
from src.core.config import config

KEY = "test-key-123"
ORIGIN = "https://app.example.com"
PROTECTED = [
    ("post", "/query", {"natural_language": "count users"}),
    ("post", "/generate-mql", {"natural_language": "count users"}),
    ("get", "/database-info", None),
]


def make_processor():
    p = MagicMock()
    p.test_connection.return_value = {
        "mongodb": {"connected": True, "database": "db", "collections_count": 3},
        "openai": {"connected": False, "error": "secret-error-text sk-abc"},
        "redis_cache": {"connected": True, "enabled": True, "host": "redis"},
    }
    p.get_database_info.return_value = {"database": "db", "collections": []}
    p.query_engine.generate_mql_only.return_value = {
        "success": True, "mql_query": "db.users.count()", "database": "db",
        "collection": "users", "execution_time": "0.1s",
    }
    p.query_engine.process_query.return_value = {
        "success": True, "natural_response": "3 users", "mql_query": "db.users.count()",
        "database": "db", "collection": "users", "execution_time": "0.1s", "result_count": 3,
    }
    return p


@pytest.fixture
def make_client(monkeypatch):
    """Build a TestClient with a mocked processor; settings are applied before app import."""
    patches = []

    def _make(api_key=KEY, disabled=False, origins=(ORIGIN,)):
        monkeypatch.setattr(config, "API_KEY", api_key)
        monkeypatch.setattr(config, "API_AUTH_DISABLED", disabled)
        monkeypatch.setattr(config, "CORS_ALLOWED_ORIGINS", list(origins))
        importlib.reload(api_server)  # CORS origins are read when the app is built
        for target, kw in (
            (patch.object(api_server, "SimpleTextToMQL", return_value=make_processor()), {}),
            (patch.object(type(config), "validate", return_value=True), {}),
        ):
            target.start()
            patches.append(target)
        return TestClient(api_server.app)

    yield _make
    for p in patches:
        p.stop()


@pytest.mark.parametrize("method,path,body", PROTECTED)
def test_no_key_is_401(make_client, method, path, body):
    with make_client() as client:
        assert getattr(client, method)(path, **({"json": body} if body else {})).status_code == 401


@pytest.mark.parametrize("method,path,body", PROTECTED)
def test_wrong_key_is_401(make_client, method, path, body):
    with make_client() as client:
        kwargs = {"headers": {"X-API-Key": "nope"}, **({"json": body} if body else {})}
        r = getattr(client, method)(path, **kwargs)
        assert r.status_code == 401
        assert KEY not in r.text


@pytest.mark.parametrize("method,path,body", PROTECTED)
def test_right_key_is_200(make_client, method, path, body):
    with make_client() as client:
        kwargs = {"headers": {"X-API-Key": KEY}, **({"json": body} if body else {})}
        assert getattr(client, method)(path, **kwargs).status_code == 200


def test_health_open_and_has_no_error_text(make_client):
    with make_client() as client:
        r = client.get("/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "degraded"
        assert body["connections"]["mongodb"] == {"connected": True}
        assert body["connections"]["openai"] == {"connected": False}
        assert "error" not in r.text and "secret" not in r.text


def test_startup_refuses_without_key(make_client):
    client = make_client(api_key="", disabled=False)
    with pytest.raises(RuntimeError, match="API_KEY"):
        with client:
            pass


def test_auth_disabled_allows_no_key(make_client):
    with make_client(api_key="", disabled=True) as client:
        for method, path, body in PROTECTED:
            assert getattr(client, method)(path, **({"json": body} if body else {})).status_code == 200


def test_cors_preflight(make_client):
    with make_client() as client:
        def preflight(origin):
            return client.options("/query", headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "X-API-Key",
            })

        assert "access-control-allow-origin" not in preflight("https://evil.example").headers
        ok = preflight(ORIGIN)
        assert ok.headers["access-control-allow-origin"] == ORIGIN
        assert "access-control-allow-credentials" not in ok.headers
