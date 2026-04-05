from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from theta_mvp.api.schemas.executive_report import ExecutiveReport
from theta_mvp.api.schemas.http_request import AnalysisRequest


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RunSummaryResponse(StrictModel):
    run_id: str
    project_name: str
    created_at: datetime
    created_by_id: str
    feasible_count: int = Field(ge=0)
    recommendation_strength: str
    finalised: bool
    finalised_at: datetime | None = None
    operator_note: str | None = None


class RunDetailResponse(RunSummaryResponse):
    request: AnalysisRequest
    report: ExecutiveReport


class RunListResponse(StrictModel):
    items: list[RunSummaryResponse]
