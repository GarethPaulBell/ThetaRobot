from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from theta_mvp.api.schemas.executive_report import ExecutiveReport


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AnalysisResponse(StrictModel):
    run_id: str
    generated_at: datetime
    feasible_count: int = Field(ge=0)
    report: ExecutiveReport
