from __future__ import annotations

from dataclasses import dataclass

from theta_mvp.api.schemas.http_request import AnalysisRequest
from theta_mvp.api.schemas.problem_definition import ProblemDefinition


@dataclass(frozen=True)
class CandidateConstraints:
    internal_families: list[str]
    max_capex_usd: float
    max_footprint_m2: float
    throughput_target_per_s: float
    payload_mass_g_range: tuple[float, float]
    payload_diameter_mm_range: tuple[float, float]
    pick_zone_m: tuple[float, float, float]
    place_zone_m: tuple[float, float, float]
    seed: int


def build_constraints(problem: ProblemDefinition, seed: int) -> CandidateConstraints:
    return CandidateConstraints(
        internal_families=problem.constraints.internal_families,
        max_capex_usd=problem.constraints.max_capex_usd,
        max_footprint_m2=problem.constraints.max_footprint_m2,
        throughput_target_per_s=problem.task_model.throughput_target_per_s,
        payload_mass_g_range=problem.task_model.payload_mass_g_range,
        payload_diameter_mm_range=problem.task_model.payload_diameter_mm_range,
        pick_zone_m=problem.task_model.workspace.pick_zone_tuple,
        place_zone_m=problem.task_model.workspace.place_zone_tuple,
        seed=seed,
    )


def build_constraints_from_request(request: AnalysisRequest) -> CandidateConstraints:
    return build_constraints(request.to_problem_definition(), seed=request.seed)


def candidate_passes_hard_constraints(
    candidate: dict,
    constraints: CandidateConstraints,
) -> tuple[bool, str | None]:
    """Returns (passes, rejection_reason). Called after evaluation, before ranking."""
    capex = candidate.get("capex_estimated", float("inf"))
    footprint = candidate.get("footprint_m2", float("inf"))
    if capex > constraints.max_capex_usd:
        return False, f"capex {capex:.0f} exceeds max {constraints.max_capex_usd:.0f}"
    if footprint > constraints.max_footprint_m2:
        return (
            False,
            f"footprint {footprint:.2f}m2 exceeds max {constraints.max_footprint_m2:.2f}m2",
        )
    return True, None
