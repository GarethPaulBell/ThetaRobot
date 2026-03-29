from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MetricDelta(StrictModel):
    metric: str
    run_a_value: float
    run_b_value: float
    delta_pct: float


class CandidateDiff(StrictModel):
    genotype_id: str
    family: str
    rank_in_a: int | None
    rank_in_b: int | None
    rank_changed: bool
    metric_deltas: list[MetricDelta]


class ComparisonResponse(StrictModel):
    run_a_id: str
    run_b_id: str
    rank_order_identical: bool
    top_candidate_changed: bool
    candidate_diffs: list[CandidateDiff]
    summary: str
