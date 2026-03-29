from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from theta_mvp.api.schemas.executive_report import ExecutiveReport
from theta_mvp.api.server import app
from theta_mvp.api.schemas.http_request import load_analysis_request
from theta_mvp.audit.run_registry import get_run
from theta_mvp.reporting.exporter import export_to_html, mark_finalised
from theta_mvp.services.analysis import execute_analysis

SCENARIOS_DIR = Path(__file__).resolve().parents[2] / "examples" / "reference_scenarios"


def test_rerun_compare_export_and_finalise_flow(isolated_results: Path, tmp_path: Path) -> None:
    base_request = load_analysis_request(SCENARIOS_DIR / "scenario_01_standard_packing.yaml")
    compare_request = load_analysis_request(SCENARIOS_DIR / "scenario_03_cartesian_lane.yaml")
    base_execution = execute_analysis(base_request)
    compare_execution = execute_analysis(compare_request)

    client = TestClient(app)

    rerun_response = client.post(
        "/rerun",
        json={
            "base_run_id": base_execution.run_id,
            "overrides": {"max_capex_usd": 80000},
            "note": "Lower budget rerun",
        },
    )
    assert rerun_response.status_code == 200
    rerun_payload = rerun_response.json()
    assert rerun_payload["run_id"] != base_execution.run_id

    same_compare = client.post(
        "/compare",
        params={"run_a": base_execution.run_id, "run_b": base_execution.run_id},
    )
    assert same_compare.status_code == 200
    assert same_compare.json()["rank_order_identical"] is True

    diff_compare = client.post(
        "/compare",
        params={"run_a": base_execution.run_id, "run_b": compare_execution.run_id},
    )
    assert diff_compare.status_code == 200
    assert diff_compare.json()["rank_order_identical"] is False

    report = ExecutiveReport.model_validate(
        json.loads(Path(base_execution.report_path).read_text(encoding="utf-8"))
    )
    html_path = tmp_path / "report.html"
    export_to_html(report, html_path)
    html = html_path.read_text(encoding="utf-8")
    assert report.project_name in html
    assert report.recommendation_strength in html

    mark_finalised(base_execution.run_id, "operator")
    assert get_run(base_execution.run_id).finalised is True
    finalised_rerun = client.post(
        "/rerun",
        json={"base_run_id": base_execution.run_id, "overrides": {"max_capex_usd": 70000}},
    )
    assert finalised_rerun.status_code == 409
