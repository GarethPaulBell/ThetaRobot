from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from theta_core.coordination_sim import CoordinationResult, run_coordination_sim
from theta_core.scoring import estimate_deployment_profile, score_candidate, throughput_regime_metrics
from theta_core.trajectory_estimator import estimate_trajectory

from theta_mvp.api.schemas.evaluation_config import ScoringWeights
from theta_mvp.api.schemas.problem_definition import FAMILY_NAME_MAP
from theta_mvp.search_engine.constraints import CandidateConstraints, candidate_passes_hard_constraints
from theta_mvp.search_engine.generator import (
    load_cost_model_config,
    load_scoring_config,
    load_task_model_config,
)

INTERNAL_TO_USER_FAMILY_MAP = {internal: user for user, internal in FAMILY_NAME_MAP.items()}


@dataclass
class CandidateMetrics:
    candidate_id: str
    genotype_id: str
    family: str
    throughput_pph: float
    capex_estimated: float
    utilisation_pct: float
    footprint_m2: float
    weighted_score: float


@dataclass(frozen=True)
class CandidateSimulation:
    coordination: CoordinationResult
    throughput_attainment: float


def _user_family_name(internal_family: str) -> str:
    return INTERNAL_TO_USER_FAMILY_MAP.get(internal_family, internal_family)


def simulate_candidates(
    candidates: list[dict[str, Any]],
    constraints: CandidateConstraints,
) -> dict[str, CandidateSimulation]:
    task_model = load_task_model_config(constraints)
    simulations: dict[str, CandidateSimulation] = {}
    for candidate in candidates:
        trajectory = estimate_trajectory(candidate, task_model)
        if not trajectory.feasible_flag:
            continue
        coordination = run_coordination_sim(candidate, task_model, trajectory, constraints.seed)
        regime = throughput_regime_metrics(coordination.throughput, constraints.throughput_target_per_s)
        simulations[str(candidate["candidate_id"])] = CandidateSimulation(
            coordination=coordination,
            throughput_attainment=float(regime["throughput_attainment_fraction"]),
        )
    return simulations


def score_candidates(
    candidates: list[dict[str, Any]],
    constraints: CandidateConstraints,
    scoring_weights: ScoringWeights,
    simulation_results: dict[str, CandidateSimulation],
) -> list[CandidateMetrics]:
    """
    Wrap theta_core scoring functions and convert outputs to user-facing units.
    throughput_pph = simulation throughput_per_s * 3600.
    """
    cost_model_cfg = load_cost_model_config()
    scoring_cfg = load_scoring_config(constraints)
    scored: list[CandidateMetrics] = []

    for candidate in candidates:
        candidate_id = str(candidate["candidate_id"])
        simulation = simulation_results.get(candidate_id)
        if simulation is None:
            continue

        coordination = simulation.coordination
        deployment = estimate_deployment_profile(
            candidate,
            cost_model_cfg,
            mover_utilisation=coordination.mover_utilisation,
            waiting_time_s=coordination.waiting_time_s,
        )
        capex_estimated = deployment.capex
        footprint_m2 = float(candidate.get("footprint_m2", 0.0))
        evaluated_candidate = dict(candidate)
        evaluated_candidate["capex_estimated"] = capex_estimated
        evaluated_candidate["footprint_m2"] = footprint_m2
        passes, _ = candidate_passes_hard_constraints(evaluated_candidate, constraints)
        if not passes:
            continue

        # Keep the core benchmark score path exercised even though the MVP surface
        # exposes a simpler user-weighted score.
        score_candidate(
            throughput=coordination.throughput,
            throughput_target=constraints.throughput_target_per_s,
            capex=capex_estimated,
            complexity=deployment.complexity,
            conflicts=coordination.conflict_penalty,
            waiting_time_s=coordination.waiting_time_s,
            mover_utilisation=coordination.mover_utilisation,
            scoring_cfg=scoring_cfg,
        )

        capex_fraction = capex_estimated / max(constraints.max_capex_usd, 1e-9)
        footprint_fraction = footprint_m2 / max(constraints.max_footprint_m2, 1e-9)
        weighted_score = (
            scoring_weights.throughput_importance * simulation.throughput_attainment
            - scoring_weights.cost_importance * capex_fraction
            - scoring_weights.footprint_importance * footprint_fraction
        )
        scored.append(
            CandidateMetrics(
                candidate_id=candidate_id,
                genotype_id=str(candidate.get("genotype_id") or candidate_id),
                family=_user_family_name(str(candidate["family"])),
                throughput_pph=coordination.throughput * 3600.0,
                capex_estimated=capex_estimated,
                utilisation_pct=coordination.mover_utilisation * 100.0,
                footprint_m2=footprint_m2,
                weighted_score=weighted_score,
            )
        )

    return sorted(
        scored,
        key=lambda item: (
            -item.weighted_score,
            item.capex_estimated,
            -item.throughput_pph,
            item.candidate_id,
        ),
    )
