from __future__ import annotations

from typing import Any

from theta_core.architecture_generator import generate_family_balanced_candidates
from theta_core.architecture_language import parse_family_specs
from theta_core.reachability import precheck_reachability
from theta_core.scoring import estimate_capex, estimate_footprint_m2

from theta_mvp.search_engine.constraints import (
    CandidateConstraints,
    candidate_passes_hard_constraints,
)
from theta_mvp.config_loader import load_named_benchmark_yaml

_DEFAULT_TOTAL_CANDIDATES = 30


def _build_task_model(constraints: CandidateConstraints) -> dict[str, Any]:
    task_model_raw = load_named_benchmark_yaml("task_model")
    task_model_raw["throughput_target_fruit_per_s"] = constraints.throughput_target_per_s
    task_model_raw["pick_region_m"] = list(constraints.pick_zone_m)
    task_model_raw["place_region_m"] = list(constraints.place_zone_m)
    task_model_raw["mass_g"] = [round(value, 6) for value in constraints.payload_mass_g_range]
    task_model_raw["diameter_mm"] = [round(value, 6) for value in constraints.payload_diameter_mm_range]
    arrival_process = dict(task_model_raw.get("arrival_process", {}))
    arrival_process["rate_fruit_per_s"] = constraints.throughput_target_per_s
    task_model_raw["arrival_process"] = arrival_process
    return task_model_raw


def load_task_model_config(constraints: CandidateConstraints) -> dict[str, Any]:
    return _build_task_model(constraints)


def load_cost_model_config() -> dict[str, Any]:
    return load_named_benchmark_yaml("cost_model")


def load_scoring_config(constraints: CandidateConstraints) -> dict[str, Any]:
    scoring_raw = load_named_benchmark_yaml("scoring")
    primary_objective = dict(scoring_raw.get("primary_objective", {}))
    primary_objective["throughput_target_fruit_per_s"] = constraints.throughput_target_per_s
    scoring_raw["primary_objective"] = primary_objective
    return scoring_raw


def generate_feasible_candidates(
    constraints: CandidateConstraints,
    total_candidates: int = _DEFAULT_TOTAL_CANDIDATES,
) -> list[dict[str, Any]]:
    """
    Returns candidates that pass reachability pre-check AND hard constraints.
    Does not score. Order is deterministic for a given seed.
    """
    families_raw = load_named_benchmark_yaml("families")
    task_model_raw = _build_task_model(constraints)
    cost_model_raw = load_named_benchmark_yaml("cost_model")

    family_specs = parse_family_specs(families_raw, constraints.internal_families)
    candidates = generate_family_balanced_candidates(
        family_specs=family_specs,
        total_candidates=total_candidates,
        seed=constraints.seed,
        benchmark_version="mvp_v1",
    )

    feasible: list[dict[str, Any]] = []
    for candidate in candidates:
        reach = precheck_reachability(candidate, task_model_raw)
        if not reach.feasible:
            continue

        evaluated_candidate = dict(candidate)
        evaluated_candidate["footprint_m2"] = estimate_footprint_m2(evaluated_candidate)
        evaluated_candidate["capex_estimated"] = estimate_capex(evaluated_candidate, cost_model_raw)

        passes, _ = candidate_passes_hard_constraints(evaluated_candidate, constraints)
        if passes:
            feasible.append(evaluated_candidate)
    return feasible
