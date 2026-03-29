from __future__ import annotations

from os import PathLike
from pathlib import Path
from typing import Annotated, Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from theta_mvp.api.schemas.evaluation_config import (
    EvaluationConfig,
    ScoringWeights,
    SensitivitySpec,
    SimulationSpec,
)
from theta_mvp.api.schemas.problem_definition import (
    ConstraintSpec,
    FloatPair,
    FloatTriple,
    PayloadSpec,
    ProblemDefinition,
    TaskModelSpec,
    WorkspaceSpec,
)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PayloadInput(StrictModel):
    mass_kg_range: FloatPair
    dimensions_mm_max: FloatTriple

    @model_validator(mode="after")
    def validate_mass_range(self) -> "PayloadInput":
        min_mass, max_mass = self.mass_kg_range
        if min_mass > max_mass:
            raise ValueError("payload.mass_kg_range must be ordered [min, max]")
        return self


class WorkspaceInput(StrictModel):
    pick_zone_m: FloatTriple
    place_zone_m: FloatTriple


class SimulationInput(StrictModel):
    time_horizon_s: float = Field(gt=0, default=3600.0)
    contention_model: str = Field(default="kinodynamic_replanning")


class SensitivityInput(StrictModel):
    payload_variance_pct: float = Field(ge=0.0, le=100.0, default=15.0)


class AnalysisRequest(StrictModel):
    schema_version: str = "1.0"
    project_name: str
    throughput_target_pph: float = Field(gt=0)
    payload: PayloadInput
    workspace: WorkspaceInput
    max_capex_usd: float = Field(gt=0)
    max_footprint_m2: float = Field(gt=0)
    allowed_families: list[str] | None = None
    throughput_importance: float = Field(ge=0.0, le=1.0, default=0.5)
    cost_importance: float = Field(ge=0.0, le=1.0, default=0.3)
    footprint_importance: float = Field(ge=0.0, le=1.0, default=0.2)
    seed: int = Field(default=42)
    total_candidates: int = Field(ge=1, le=200, default=30)
    simulation: SimulationInput = Field(default_factory=SimulationInput)
    sensitivity_analysis: SensitivityInput = Field(default_factory=SensitivityInput)

    @model_validator(mode="after")
    def validate_weights(self) -> "AnalysisRequest":
        total = (
            self.throughput_importance + self.cost_importance + self.footprint_importance
        )
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"scoring weights must sum to 1.0, got {total:.6f}")
        return self

    @classmethod
    def from_problem_and_config(
        cls,
        problem: ProblemDefinition,
        config: EvaluationConfig,
        *,
        total_candidates: int = 30,
    ) -> "AnalysisRequest":
        return cls(
            schema_version=problem.schema_version,
            project_name=problem.project_name,
            throughput_target_pph=problem.task_model.throughput_target_pph,
            payload=PayloadInput.model_validate(problem.task_model.payload.model_dump()),
            workspace=WorkspaceInput.model_validate(problem.task_model.workspace.model_dump()),
            max_capex_usd=problem.constraints.max_capex_usd,
            max_footprint_m2=problem.constraints.max_footprint_m2,
            allowed_families=problem.constraints.allowed_families,
            throughput_importance=config.scoring_weights.throughput_importance,
            cost_importance=config.scoring_weights.cost_importance,
            footprint_importance=config.scoring_weights.footprint_importance,
            seed=config.simulation.seed,
            total_candidates=total_candidates,
            simulation=SimulationInput(
                time_horizon_s=config.simulation.time_horizon_s,
                contention_model=config.simulation.contention_model,
            ),
            sensitivity_analysis=SensitivityInput(
                payload_variance_pct=config.sensitivity_analysis.payload_variance_pct
            ),
        )

    def to_problem_definition(self) -> ProblemDefinition:
        return ProblemDefinition.model_validate(
            {
                "schema_version": self.schema_version,
                "project_name": self.project_name,
                "task_model": TaskModelSpec(
                    throughput_target_pph=self.throughput_target_pph,
                    payload=PayloadSpec.model_validate(self.payload.model_dump()),
                    workspace=WorkspaceSpec.model_validate(self.workspace.model_dump()),
                ).model_dump(),
                "constraints": ConstraintSpec(
                    max_capex_usd=self.max_capex_usd,
                    max_footprint_m2=self.max_footprint_m2,
                    allowed_families=self.allowed_families,
                ).model_dump(exclude_none=True),
            }
        )

    def to_evaluation_config(self) -> EvaluationConfig:
        return EvaluationConfig.model_validate(
            {
                "schema_version": self.schema_version,
                "problem_ref": "analysis_request",
                "simulation": SimulationSpec(
                    time_horizon_s=self.simulation.time_horizon_s,
                    seed=self.seed,
                    contention_model=self.simulation.contention_model,
                ).model_dump(),
                "scoring_weights": ScoringWeights(
                    throughput_importance=self.throughput_importance,
                    cost_importance=self.cost_importance,
                    footprint_importance=self.footprint_importance,
                ).model_dump(),
                "sensitivity_analysis": SensitivitySpec(
                    variance_injection=True,
                    payload_variance_pct=self.sensitivity_analysis.payload_variance_pct,
                ).model_dump(),
            }
        )

    def effective_payload(self) -> dict[str, Any]:
        payload = self.model_dump(mode="json")
        allowed = payload.get("allowed_families")
        if allowed is not None:
            payload["allowed_families"] = sorted(allowed)
        return payload


def load_analysis_request(path: str | PathLike[str]) -> AnalysisRequest:
    request_path = Path(path)
    try:
        raw = yaml.safe_load(request_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {request_path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ValueError(f"Expected a mapping at the top level of {request_path}")
    try:
        return AnalysisRequest.model_validate(raw)
    except ValidationError as exc:
        raise ValueError(f"Invalid analysis request in {request_path}: {exc}") from exc
