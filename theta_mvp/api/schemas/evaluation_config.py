from __future__ import annotations

from os import PathLike
from pathlib import Path
from typing import Any

import yaml
from pydantic import Field, model_validator

from theta_mvp.api.schemas._base import FriendlyValidationModel


def _load_yaml_mapping(path: str | PathLike[str]) -> dict[str, Any]:
    yaml_path = Path(path)
    try:
        raw = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {yaml_path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ValueError(f"Expected a mapping at the top level of {yaml_path}")
    return raw


class SimulationSpec(FriendlyValidationModel):
    time_horizon_s: float = Field(gt=0, default=3600.0)
    seed: int = Field(default=42)
    contention_model: str = Field(default="kinodynamic_replanning")


class ScoringWeights(FriendlyValidationModel):
    throughput_importance: float = Field(ge=0.0, le=1.0)
    cost_importance: float = Field(ge=0.0, le=1.0)
    footprint_importance: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def weights_sum_to_one(self) -> "ScoringWeights":
        total = (
            self.throughput_importance + self.cost_importance + self.footprint_importance
        )
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"scoring_weights must sum to 1.0, got {total:.6f}")
        return self


class SensitivitySpec(FriendlyValidationModel):
    variance_injection: bool = True
    payload_variance_pct: float = Field(ge=0.0, le=100.0, default=15.0)


class EvaluationConfig(FriendlyValidationModel):
    schema_version: str
    problem_ref: str
    simulation: SimulationSpec = Field(default_factory=SimulationSpec)
    scoring_weights: ScoringWeights
    sensitivity_analysis: SensitivitySpec = Field(default_factory=SensitivitySpec)


def load_evaluation_config(path: str | PathLike[str]) -> EvaluationConfig:
    raw = _load_yaml_mapping(path)
    try:
        return EvaluationConfig.model_validate(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid evaluation config in {Path(path)}: {exc}") from exc
