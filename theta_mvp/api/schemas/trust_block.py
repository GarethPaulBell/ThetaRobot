from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AssumptionsBlock(StrictModel):
    fixed_assumptions: list[str]
    confidence_level: Literal["high", "medium", "low"]
    confidence_rationale: str
    advisory_conditions: list[str]


class ScopeBlock(StrictModel):
    in_scope_task_classes: list[str]
    out_of_scope_task_classes: list[str]
    out_of_scope_rationale: str
