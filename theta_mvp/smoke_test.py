from __future__ import annotations

import sys
from pathlib import Path

from theta_mvp.api.schemas.http_request import load_analysis_request
from theta_mvp.services.analysis import execute_analysis

SMOKE_REQUEST = Path(__file__).resolve().parents[1] / "examples" / "reference_scenarios" / "scenario_01_standard_packing.yaml"


def run_smoke() -> None:
    try:
        request = load_analysis_request(SMOKE_REQUEST)
        execution = execute_analysis(request)
        assert execution.feasible_count > 0, "No feasible candidates returned"
        assert len(execution.report.viable_candidates) >= 1, "Shortlist is empty"
    except Exception as exc:
        print(f"[SMOKE FAIL] {exc}")
        sys.exit(1)
    print("[SMOKE PASS] Theta engine is operational.")


if __name__ == "__main__":
    run_smoke()
