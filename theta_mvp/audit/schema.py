from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class RunRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str
    project_name: str
    created_at: str
    problem_input_hash: str
    request_path: str
    report_path: str
    feasible_count: int = Field(ge=0)
    recommendation_strength: str
    finalised: bool = False
    finalised_by: str | None = None
    finalised_at: str | None = None
    operator_note: str | None = None
