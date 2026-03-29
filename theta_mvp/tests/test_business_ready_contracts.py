from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from theta_mvp.api.schemas.executive_report import validate_executive_report
from theta_mvp.api.server import app
from theta_mvp.services.analysis import execute_analysis, hash_analysis_request, normalize_request_from_yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def _report_without_timestamp(payload: dict) -> dict:
    cloned = json.loads(json.dumps(payload))
    cloned.pop("generated_at", None)
    return cloned


def test_cli_and_http_share_same_report_contract(isolated_results: Path) -> None:
    request = normalize_request_from_yaml(
        REPO_ROOT / "examples" / "problem_definition.yaml",
        REPO_ROOT / "examples" / "evaluation_config.yaml",
        total_candidates=18,
    )
    execution = execute_analysis(request)
    client = TestClient(app)
    response = client.post("/analyse", json=request.model_dump(mode="json"))
    assert response.status_code == 200
    payload = response.json()
    assert payload["feasible_count"] == execution.feasible_count
    assert _report_without_timestamp(payload["report"]) == _report_without_timestamp(
        execution.report.model_dump(mode="json")
    )


def test_hash_changes_only_when_effective_request_changes(isolated_results: Path) -> None:
    request = normalize_request_from_yaml(
        REPO_ROOT / "examples" / "problem_definition.yaml",
        REPO_ROOT / "examples" / "evaluation_config.yaml",
        total_candidates=18,
    )
    same_again = request.model_copy()
    tighter_budget = request.model_copy(update={"max_capex_usd": request.max_capex_usd - 1000})
    assert hash_analysis_request(request) == hash_analysis_request(same_again)
    assert hash_analysis_request(request) != hash_analysis_request(tighter_budget)


def test_cli_writes_valid_canonical_report(isolated_results: Path, tmp_path: Path) -> None:
    report_path = tmp_path / "report.json"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "theta_mvp.api.main",
            "--problem",
            str(REPO_ROOT / "examples" / "problem_definition.yaml"),
            "--config",
            str(REPO_ROOT / "examples" / "evaluation_config.yaml"),
            "--candidates",
            "18",
            "--rank",
            "--output",
            str(report_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == str(report_path)
    report = validate_executive_report(json.loads(report_path.read_text(encoding="utf-8")))
    assert report.recommended_architecture.genotype_id == report.viable_candidates[0].genotype_id
    assert report.assumptions.confidence_level in {"high", "medium", "low"}
    assert report.recommendation_strength in {"decision-ready", "needs-more-study"}


def test_report_schema_is_additive_for_trust_and_decision_fields(isolated_results: Path) -> None:
    request = normalize_request_from_yaml(
        REPO_ROOT / "examples" / "problem_definition.yaml",
        REPO_ROOT / "examples" / "evaluation_config.yaml",
        total_candidates=18,
    )
    report = execute_analysis(request).report
    assert report.assumptions.fixed_assumptions
    assert len(report.scope.in_scope_task_classes) >= 2
    assert report.recommendation_strength in {"decision-ready", "needs-more-study"}
