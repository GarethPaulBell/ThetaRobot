from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class UserRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    email: str
    display_name: str
    password_hash: str
    role: str
    is_active: bool = True
    created_at: str


class RunRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str
    project_name: str
    created_at: str
    created_by_id: str
    problem_input_hash: str
    request_payload: dict
    report_payload: dict
    feasible_count: int = Field(ge=0)
    recommendation_strength: str
    finalised: bool = False
    finalised_by_id: str | None = None
    finalised_at: str | None = None
    operator_note: str | None = None


class AuditEventRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int
    created_at: str
    user_id: str | None = None
    run_id: str | None = None
    level: str
    event_type: str
    message: str
    context: dict = Field(default_factory=dict)
