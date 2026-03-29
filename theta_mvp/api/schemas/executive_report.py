from __future__ import annotations

from datetime import datetime

from pydantic import Field

from theta_mvp.api.schemas._base import FriendlyValidationModel


class ArchitectureRef(FriendlyValidationModel):
    genotype_id: str
    family: str


class CandidateReportMetrics(FriendlyValidationModel):
    throughput_pph: float = Field(gt=0)
    capex_estimated: float = Field(gt=0)
    utilisation_pct: float = Field(ge=0)


class CandidateEntry(FriendlyValidationModel):
    rank: int
    genotype_id: str
    metrics: CandidateReportMetrics
    tradeoffs: list[str]
    failure_modes: list[str]


class ExecutiveReport(FriendlyValidationModel):
    schema_version: str
    generated_at: datetime
    problem_ref: str
    project_name: str
    recommended_architecture: ArchitectureRef
    viable_candidates: list[CandidateEntry]


def validate_executive_report(report: dict) -> ExecutiveReport:
    return ExecutiveReport.model_validate(report)
