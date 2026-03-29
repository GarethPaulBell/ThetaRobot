from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from theta_mvp.api.schemas.trust_block import AssumptionsBlock, ScopeBlock


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ArchitectureRef(StrictModel):
    genotype_id: str
    family: str


class CandidateReportMetrics(StrictModel):
    throughput_pph: float = Field(gt=0)
    capex_estimated: float = Field(gt=0)
    utilisation_pct: float = Field(ge=0)
    footprint_m2: float = Field(ge=0)


class CandidateEntry(StrictModel):
    rank: int = Field(ge=1)
    genotype_id: str
    family: str
    metrics: CandidateReportMetrics
    tradeoffs: list[str]
    failure_modes: list[str]


class ExecutiveReport(StrictModel):
    schema_version: str
    generated_at: datetime
    project_name: str
    recommended_architecture: ArchitectureRef
    viable_candidates: list[CandidateEntry]
    assumptions: AssumptionsBlock
    scope: ScopeBlock
    recommendation_strength: Literal["decision-ready", "needs-more-study"]


def validate_executive_report(report: dict) -> ExecutiveReport:
    try:
        return ExecutiveReport.model_validate(report)
    except ValidationError as exc:
        raise ValueError(str(exc)) from exc
