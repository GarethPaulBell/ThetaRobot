from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from theta_mvp.api.server import app
from theta_mvp.services.analysis import execute_analysis, hash_analysis_request


def _report_without_timestamp(payload: dict) -> dict:
    cloned = json.loads(json.dumps(payload))
    cloned.pop("generated_at", None)
    return cloned


def test_direct_execution_and_http_share_same_report_contract(operator_client: TestClient, sample_request) -> None:
    execution = execute_analysis(sample_request)
    response = operator_client.post("/analyse", json=sample_request.model_dump(mode="json"))
    assert response.status_code == 200
    payload = response.json()
    assert payload["feasible_count"] == execution.feasible_count
    assert _report_without_timestamp(payload["report"]) == _report_without_timestamp(
        execution.report.model_dump(mode="json")
    )


def test_hash_changes_only_when_effective_request_changes(sample_request) -> None:
    same_again = sample_request.model_copy()
    tighter_budget = sample_request.model_copy(update={"max_capex_usd": sample_request.max_capex_usd - 1000})
    assert hash_analysis_request(sample_request) == hash_analysis_request(same_again)
    assert hash_analysis_request(sample_request) != hash_analysis_request(tighter_budget)


def test_packaged_smoke_test_runs_without_repo_relative_inputs(isolated_db: str) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "theta_mvp.smoke_test"],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "[SMOKE PASS]" in result.stdout
