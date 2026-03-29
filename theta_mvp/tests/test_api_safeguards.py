from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from theta_mvp.api.server import app
from theta_mvp.api.schemas.http_request import load_analysis_request

SCENARIOS_DIR = Path(__file__).resolve().parents[2] / "examples" / "reference_scenarios"


def test_auth_middleware_and_health_exemption(isolated_results: Path, monkeypatch) -> None:
    request = load_analysis_request(SCENARIOS_DIR / "scenario_01_standard_packing.yaml")
    monkeypatch.setenv("THETA_REQUIRE_AUTH", "1")
    monkeypatch.setenv("THETA_API_KEY", "secret")
    client = TestClient(app)

    health = client.get("/health")
    assert health.status_code == 200

    unauthorized = client.post("/analyse", json=request.model_dump(mode="json"))
    assert unauthorized.status_code == 401

    authorized = client.post(
        "/analyse",
        json=request.model_dump(mode="json"),
        headers={"X-API-Key": "secret"},
    )
    assert authorized.status_code == 200


def test_structured_error_handler_and_audit_log(isolated_results: Path, monkeypatch) -> None:
    from theta_mvp.api import server
    from theta_mvp.audit.logger import LOG_PATH

    request = load_analysis_request(SCENARIOS_DIR / "scenario_01_standard_packing.yaml")
    client = TestClient(app, raise_server_exceptions=False)

    def boom(_request):
        raise RuntimeError("test")

    monkeypatch.setattr(server, "execute_analysis", boom)
    response = client.post("/analyse", json=request.model_dump(mode="json"))
    assert response.status_code == 500
    payload = response.json()
    assert payload["error"] == "internal_error"
    assert "traceback" not in json.dumps(payload).lower()

    monkeypatch.setattr(server, "execute_analysis", __import__("theta_mvp.services.analysis", fromlist=["execute_analysis"]).execute_analysis)
    success = client.post("/analyse", json=request.model_dump(mode="json"))
    assert success.status_code == 200
    log_lines = LOG_PATH.read_text(encoding="utf-8").strip().splitlines()
    assert log_lines
    parsed = json.loads(log_lines[-1])
    for field in ("timestamp", "run_id", "level", "message"):
        assert field in parsed
