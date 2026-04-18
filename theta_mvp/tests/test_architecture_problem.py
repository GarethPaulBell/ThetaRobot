import pytest
from pydantic import ValidationError
from theta_mvp.api.schemas.architecture_problem import ThetaProblemDefinition

def test_minimal_problem_definition_parsing():
    """
    Test that the minimal complete JSON configuration correctly parses into the
    ThetaProblemDefinition Pydantic model without throwing ValidationErrors.
    """
    payload = {
      "kind": "theta.arch_problem",
      "spec_version": "1.0.0",
      "id": "packaging_line_v1",
      "metadata": {
        "name": "Packaging cell architecture selection",
        "created_at": "2026-04-06T10:30:00+13:00"
      },
      "decision_context": {
        "phase": "concept",
        "decision_type": "select_architecture"
      },
      "system_boundary": {
        "in_scope": ["cell layout", "robot count"],
        "out_of_scope": ["building utilities"]
      },
      "metrics": {
        "capex_total": {
          "title": "Total installed CAPEX",
          "unit": { "system": "currency", "code": "USD" },
          "direction": "min"
        }
      },
      "variables": [
        {
          "id": "robot_count",
          "type": "integer",
          "description": "Number of robots in cell",
          "domain": { "min": 0, "max": 6 }
        }
      ],
      "constraints": [
        {
          "kind": "metric_bound",
          "metric": "capex_total",
          "op": "<=",
          "value": { "value": 4500000 }
        }
      ],
      "objectives": [
        { "metric": "capex_total", "priority": "primary" }
      ],
      "scenarios": [
        {
          "id": "nominal",
          "title": "Nominal operation",
          "inputs": {}
        }
      ]
    }

    # Should parse cleanly
    spec = ThetaProblemDefinition.model_validate(payload)
    
    assert spec.id == "packaging_line_v1"
    assert spec.kind == "theta.arch_problem"
    assert "capex_total" in spec.metrics
    assert len(spec.variables) == 1

def test_invalid_kind_rejected():
    """
    Test that an incorrect kind string causes a validation failure.
    """
    payload = {
      "kind": "wrong.kind",
      "spec_version": "1.0.0",
      "id": "test",
      "metadata": { "name": "test", "created_at": "now" },
      "decision_context": { "phase": "concept", "decision_type": "select" },
      "system_boundary": { "in_scope": [], "out_of_scope": [] },
      "metrics": {},
      "variables": [],
      "constraints": [],
      "objectives": [],
      "scenarios": []
    }
    
    with pytest.raises(ValidationError):
        ThetaProblemDefinition.model_validate(payload)
