from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from theta_mvp.api.schemas.http_request import load_analysis_request
from theta_mvp.services.analysis import execute_analysis

SCENARIOS_DIR = Path(__file__).resolve().parents[2] / "examples" / "reference_scenarios"
EXPECTED = yaml.safe_load((SCENARIOS_DIR / "expected_outcomes.yaml").read_text(encoding="utf-8"))
SCENARIO_NAMES = [name for name in EXPECTED.keys() if name != "product_owner_approved"]


@pytest.mark.parametrize("scenario_name", SCENARIO_NAMES)
def test_reference_scenario_regression(isolated_results: Path, scenario_name: str) -> None:
    request = load_analysis_request(SCENARIOS_DIR / f"{scenario_name}.yaml")
    execution = execute_analysis(request)
    assert execution.report.recommended_architecture.family == EXPECTED[scenario_name]["expected_rank_1_family"]
    assert execution.feasible_count >= EXPECTED[scenario_name]["min_feasible_count"]


@pytest.mark.parametrize("scenario_name", SCENARIO_NAMES)
def test_reference_scenarios_are_seed_stable(isolated_results: Path, scenario_name: str) -> None:
    request = load_analysis_request(SCENARIOS_DIR / f"{scenario_name}.yaml")
    changed_seed = request.model_copy(update={"seed": 73})
    execution = execute_analysis(changed_seed)
    assert execution.report.recommended_architecture.family == EXPECTED[scenario_name]["expected_rank_1_family"]


def test_product_owner_signoff_recorded() -> None:
    assert EXPECTED["product_owner_approved"] is True
