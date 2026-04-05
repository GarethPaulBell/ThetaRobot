from __future__ import annotations

from fastapi.testclient import TestClient

from theta_mvp.api.server import app
from theta_mvp.api.schemas.auth import AuthUserResponse
from theta_mvp.auth import REFRESH_TOKEN_KIND, create_token
from theta_mvp.db.repository import get_user_by_email
from theta_mvp.db.session import create_session
from theta_mvp.settings import get_settings


def test_auth_required_for_analysis_and_health_is_open(client: TestClient, sample_request) -> None:
    health = client.get("/health")
    assert health.status_code == 200

    unauthorized = client.post("/analyse", json=sample_request.model_dump(mode="json"))
    assert unauthorized.status_code == 401


def test_login_me_logout_and_refresh_cookie_flow(client: TestClient) -> None:
    login = client.post(
        "/auth/login",
        json={"email": "operator@theta.local", "password": "theta-operator"},
    )
    assert login.status_code == 200
    user = AuthUserResponse.model_validate(login.json())
    assert user.role == "operator"

    me = client.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "operator@theta.local"

    settings = get_settings()
    with create_session() as session:
        bootstrap_user = get_user_by_email(session, "operator@theta.local")
    client.cookies.pop(settings.access_cookie_name, None)
    client.cookies.set(
        settings.refresh_cookie_name,
        create_token(
            subject=bootstrap_user.id,
            kind=REFRESH_TOKEN_KIND,
            ttl_seconds=settings.refresh_ttl_seconds,
        ),
    )
    refreshed = client.get("/auth/me")
    assert refreshed.status_code == 200
    assert settings.access_cookie_name in client.cookies

    logout = client.post("/auth/logout")
    assert logout.status_code == 204
    assert settings.access_cookie_name not in client.cookies


def test_structured_error_handler_returns_sanitized_payload(operator_client: TestClient, monkeypatch, sample_request) -> None:
    from theta_mvp.api import server
    from theta_mvp.services import analysis

    def boom(_request, **_kwargs):
        raise RuntimeError("test")

    monkeypatch.setattr(server, "execute_analysis", boom)
    with TestClient(app, raise_server_exceptions=False) as safe_client:
        safe_client.post(
            "/auth/login",
            json={"email": "operator@theta.local", "password": "theta-operator"},
        )
        response = safe_client.post("/analyse", json=sample_request.model_dump(mode="json"))
    assert response.status_code == 500
    payload = response.json()
    assert payload["error"] == "internal_error"
    assert "traceback" not in str(payload).lower()

    monkeypatch.setattr(server, "execute_analysis", analysis.execute_analysis)
