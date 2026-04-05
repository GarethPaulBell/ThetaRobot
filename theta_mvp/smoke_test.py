from __future__ import annotations

import sys

from theta_mvp.api.schemas.http_request import AnalysisRequest, PayloadInput, SensitivityInput, SimulationInput, WorkspaceInput
from theta_mvp.db.bootstrap import bootstrap_default_user, run_migrations
from theta_mvp.services.analysis import execute_analysis


def _build_smoke_request() -> AnalysisRequest:
    return AnalysisRequest(
        project_name="Theta Smoke Test",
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
        simulation=SimulationInput(),
        sensitivity_analysis=SensitivityInput(),
    )


def run_smoke() -> None:
    try:
        run_migrations()
        bootstrap_default_user()
        request = _build_smoke_request()
        execution = execute_analysis(request)
        assert execution.feasible_count > 0, "No feasible candidates returned"
        assert len(execution.report.viable_candidates) >= 1, "Shortlist is empty"
    except Exception as exc:
        print(f"[SMOKE FAIL] {exc}")
        sys.exit(1)
    print("[SMOKE PASS] Theta engine is operational.")


if __name__ == "__main__":
    run_smoke()
