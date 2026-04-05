from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from theta_mvp.api.schemas.http_request import AnalysisRequest, PayloadInput, SensitivityInput, SimulationInput, WorkspaceInput
from theta_mvp.auth import hash_password
from theta_mvp.db.bootstrap import bootstrap_default_user, run_migrations
from theta_mvp.db.repository import save_user
from theta_mvp.db.session import create_session, reset_database_state
from theta_mvp.settings import reset_settings_cache


@pytest.fixture()
def isolated_db(monkeypatch: pytest.MonkeyPatch, tmp_path) -> str:
    db_path = tmp_path / "theta_mvp_test.db"
    monkeypatch.setenv("THETA_DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("THETA_BOOTSTRAP_EMAIL", "operator@theta.local")
    monkeypatch.setenv("THETA_BOOTSTRAP_PASSWORD", "theta-operator")
    monkeypatch.setenv("THETA_BOOTSTRAP_DISPLAY_NAME", "Operator")
    monkeypatch.setenv("THETA_AUTH_SECRET", "test-secret-with-sufficient-length-123456")
    reset_settings_cache()
    reset_database_state()
    run_migrations()
    bootstrap_default_user()
    yield str(db_path)
    reset_database_state()
    reset_settings_cache()


@pytest.fixture()
def sample_request() -> AnalysisRequest:
    return AnalysisRequest(
        project_name="Standard Packing Cell",
        throughput_target_pph=2400,
        payload=PayloadInput(mass_kg_range=(0.10, 0.25), dimensions_mm_max=(90, 70, 60)),
        workspace=WorkspaceInput(pick_zone_m=(1.0, 0.8, 0.3), place_zone_m=(0.5, 0.8, 0.25)),
        max_capex_usd=120000,
        max_footprint_m2=5.0,
        allowed_families=["cartesian", "gantry", "rod_link"],
        throughput_importance=0.5,
        cost_importance=0.3,
        footprint_importance=0.2,
        seed=42,
        total_candidates=18,
        simulation=SimulationInput(time_horizon_s=3600.0, contention_model="kinodynamic_replanning"),
        sensitivity_analysis=SensitivityInput(payload_variance_pct=15.0),
    )


@pytest.fixture()
def client(isolated_db: str) -> Iterator[TestClient]:
    from theta_mvp.api.server import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def operator_client(client: TestClient) -> TestClient:
    response = client.post(
        "/auth/login",
        json={"email": "operator@theta.local", "password": "theta-operator"},
    )
    assert response.status_code == 200
    return client


@pytest.fixture()
def viewer_client(client: TestClient) -> TestClient:
    with create_session() as session:
        save_user(
            session,
            email="viewer@theta.local",
            display_name="Viewer",
            password_hash=hash_password("viewer-pass"),
            role="viewer",
        )
    response = client.post(
        "/auth/login",
        json={"email": "viewer@theta.local", "password": "viewer-pass"},
    )
    assert response.status_code == 200
    return client
