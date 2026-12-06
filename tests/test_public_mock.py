from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
import pytest

from backend.app.config import EMULATOR_VARIABLES, Settings
from backend.app.dependencies import authenticate
from backend.app.main import create_app
from backend.app.public_limits import RequestLimits

from test_cloud_config import CLOUD


@pytest.fixture(autouse=True)
def no_emulator_settings(monkeypatch):
    for variable in EMULATOR_VARIABLES:
        monkeypatch.delenv(variable, raising=False)


def public_settings(**overrides):
    return Settings.from_env({**CLOUD, "APP_PUBLIC_MOCK": "true", "AGENT_PROVIDER": "mock", **overrides})


@pytest.mark.parametrize("overrides", [
    {"AGENT_PROVIDER": ""},
    {"AGENT_PROVIDER": "gemini_live", "GEMINI_API_KEY": "test-only-credential"},
    {"FRONTEND_ORIGINS": "https://other.example"},
])
def test_public_configuration_fails_closed(overrides):
    with pytest.raises(ValueError):
        public_settings(**overrides)


def test_every_public_mock_business_route_requires_employee_authentication():
    app = create_app(public_settings())
    for route in app.routes:
        if isinstance(route, APIRoute) and route.path not in {"/health", "/health/live"}:
            assert any(item.call is authenticate for item in route.dependant.dependencies), route.path


def test_public_mock_denies_docs_caps_body_and_limits_cors(monkeypatch):
    app = create_app(public_settings())
    client = TestClient(app)
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
    large = client.post("/api/v1/contexts", content=b"x" * 65537)
    assert large.status_code == 413
    assert large.json()["error"]["request_id"] == large.headers["X-Request-ID"]
    preflight = {"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "Authorization"}
    allowed = client.options("/api/v1/contexts", headers={**preflight, "Origin": CLOUD["FRONTEND_ORIGINS"]})
    denied = client.options("/api/v1/contexts", headers={**preflight, "Origin": "https://other.example"})
    assert allowed.headers["Access-Control-Allow-Origin"] == CLOUD["FRONTEND_ORIGINS"]
    assert "Access-Control-Allow-Origin" not in denied.headers
    monkeypatch.setattr(app.state.public_limits, "accept", lambda: False)
    throttled = client.get("/health", headers={"Origin": CLOUD["FRONTEND_ORIGINS"]})
    assert throttled.status_code == 429
    assert throttled.headers["Retry-After"] == "60"
    assert throttled.json()["error"]["retryable"] is True


def test_public_rate_limits_are_bounded(monkeypatch):
    monkeypatch.setattr("backend.app.public_limits.monotonic", lambda: 1)
    limits = RequestLimits()
    assert all(limits.accept("employee", mutation=True) for _ in range(24))
    assert not limits.accept("employee", mutation=True)
    assert limits.accept("different-employee", mutation=True)
    assert all(limits.accept() for _ in range(600))
    assert not limits.accept()
    monkeypatch.setattr("backend.app.public_limits.monotonic", lambda: 61)
    assert limits.accept() and limits.accept("employee", mutation=True)
