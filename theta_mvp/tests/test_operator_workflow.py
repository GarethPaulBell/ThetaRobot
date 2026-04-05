from __future__ import annotations

from fastapi.testclient import TestClient

from theta_mvp.audit.run_registry import get_run


def test_rerun_compare_history_export_and_finalise_flow(operator_client: TestClient, sample_request) -> None:
    base_response = operator_client.post("/analyse", json=sample_request.model_dump(mode="json"))
    assert base_response.status_code == 200
    base_payload = base_response.json()

    compare_request = sample_request.model_copy(update={"max_capex_usd": 80000, "project_name": "Lower Budget"})
    compare_response = operator_client.post("/analyse", json=compare_request.model_dump(mode="json"))
    assert compare_response.status_code == 200
    compare_payload = compare_response.json()

    rerun_response = operator_client.post(
        "/rerun",
        json={
            "base_run_id": base_payload["run_id"],
            "overrides": {"max_capex_usd": 90000},
            "note": "Lower budget rerun",
        },
    )
    assert rerun_response.status_code == 200
    rerun_payload = rerun_response.json()
    assert rerun_payload["run_id"] != base_payload["run_id"]

    same_compare = operator_client.post(
        "/compare",
        params={"run_a": base_payload["run_id"], "run_b": base_payload["run_id"]},
    )
    assert same_compare.status_code == 200
    assert same_compare.json()["rank_order_identical"] is True

    diff_compare = operator_client.post(
        "/compare",
        params={"run_a": base_payload["run_id"], "run_b": compare_payload["run_id"]},
    )
    assert diff_compare.status_code == 200
    assert diff_compare.json()["summary"]

    history = operator_client.get("/runs")
    assert history.status_code == 200
    assert len(history.json()["items"]) >= 3

    detail = operator_client.get(f"/runs/{base_payload['run_id']}")
    assert detail.status_code == 200
    assert detail.json()["report"]["recommended_architecture"]

    html = operator_client.get(f"/runs/{base_payload['run_id']}/export/html")
    assert html.status_code == 200
    assert "Standard Packing Cell" in html.text

    finalise = operator_client.post(f"/runs/{base_payload['run_id']}/finalise")
    assert finalise.status_code == 200
    assert get_run(base_payload["run_id"]).finalised is True

    finalised_rerun = operator_client.post(
        "/rerun",
        json={"base_run_id": base_payload["run_id"], "overrides": {"max_capex_usd": 70000}},
    )
    assert finalised_rerun.status_code == 409


def test_viewer_is_read_only(viewer_client: TestClient, sample_request) -> None:
    analyze = viewer_client.post("/analyse", json=sample_request.model_dump(mode="json"))
    assert analyze.status_code == 403
