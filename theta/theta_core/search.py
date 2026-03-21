from __future__ import annotations

import statistics
import time
from collections import defaultdict
from typing import Any

from benchmark.architecture_types import architecture_pareto_score
from .architecture_generator import build_baseline_candidate, generate_family_balanced_candidates
from .architecture_language import parse_family_specs
from .coordination_sim import run_coordination_sim
from .reachability import precheck_reachability
from .scoring import (
    estimate_deployment_profile,
    score_candidate,
    throughput_regime_metrics,
)
from .trajectory_estimator import estimate_trajectory


def evaluate_seed(
    proof_point_cfg: dict[str, Any],
    task_model_cfg: dict[str, Any],
    families_cfg: dict[str, Any],
    scoring_cfg: dict[str, Any],
    cost_model_cfg: dict[str, Any],
    seed: int,
    explicit_candidates: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    benchmark_version = str(proof_point_cfg["benchmark_name"])
    if explicit_candidates is not None:
        candidates = list(explicit_candidates)
    else:
        enabled_families = list(proof_point_cfg["architecture_families"])
        family_specs = parse_family_specs(families_cfg, enabled_families)
        candidates = generate_family_balanced_candidates(
            family_specs=family_specs,
            total_candidates=int(proof_point_cfg["search"]["total_candidates"]),
            seed=seed,
            benchmark_version=benchmark_version,
        )
        baseline_candidate = build_baseline_candidate(
            baseline_cfg=proof_point_cfg["baseline"],
            family_specs=family_specs,
            seed=seed,
            benchmark_version=benchmark_version,
        )
        candidates.append(baseline_candidate)

    evaluated_rows: list[dict[str, Any]] = []
    rejected_rows: list[dict[str, Any]] = []
    candidate_count_per_family: dict[str, int] = defaultdict(int)
    search_count_per_family: dict[str, int] = defaultdict(int)
    feasible_count_per_family: dict[str, int] = defaultdict(int)
    rejection_reason_counts_per_family: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    reachability_stage_counts_per_family: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    param_observations: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    throughput_target = float(scoring_cfg["primary_objective"]["throughput_target_fruit_per_s"])
    nominal_baseline_record: dict[str, Any] | None = None

    for candidate in candidates:
        candidate_eval_start = time.perf_counter()
        family = candidate["family"]
        candidate_count_per_family[family] += 1
        if candidate.get("source") == "search":
            search_count_per_family[family] += 1
        for param_name, value in candidate["parameters"].items():
            param_observations[family][param_name].append(float(value))

        reachability_start = time.perf_counter()
        reach = precheck_reachability(candidate, task_model_cfg)
        reachability_runtime_s = time.perf_counter() - reachability_start
        reachability_stage_counts_per_family[family][reach.evaluation_stage] += 1
        if not reach.feasible:
            if candidate.get("source") == "baseline_nominal":
                nominal_baseline_record = {
                    "candidate": candidate,
                    "feasible": False,
                    "rejection_reason": reach.reason,
                    "reachability_stage": reach.evaluation_stage,
                    "envelope_score": reach.envelope_score,
                }
            rejection_reason_counts_per_family[family][reach.reason] += 1
            rejected_rows.append(
                {
                    "candidate_id": candidate["candidate_id"],
                    "family": family,
                    "seed": seed,
                    "benchmark_version": benchmark_version,
                    "rejection_reason": reach.reason,
                    "reachability_stage": reach.evaluation_stage,
                    "envelope_score": reach.envelope_score,
                    "reachability_runtime_s": round(reachability_runtime_s, 6),
                }
            )
            continue

        trajectory_start = time.perf_counter()
        traj = estimate_trajectory(candidate, task_model_cfg, reach)
        trajectory_runtime_s = time.perf_counter() - trajectory_start
        if not traj.feasible_flag:
            if candidate.get("source") == "baseline_nominal":
                nominal_baseline_record = {
                    "candidate": candidate,
                    "feasible": False,
                    "rejection_reason": "trajectory_infeasible",
                    "dynamic_infeasible_reason": traj.dynamic_infeasible_reason,
                    "reachability_stage": reach.evaluation_stage,
                    "envelope_score": reach.envelope_score,
                }
            rejection_reason_counts_per_family[family]["trajectory_infeasible"] += 1
            rejected_rows.append(
                {
                    "candidate_id": candidate["candidate_id"],
                    "family": family,
                    "seed": seed,
                    "benchmark_version": benchmark_version,
                    "rejection_reason": "trajectory_infeasible",
                    "dynamic_infeasible_reason": traj.dynamic_infeasible_reason,
                    "reachability_stage": reach.evaluation_stage,
                    "envelope_score": reach.envelope_score,
                    "reachability_runtime_s": round(reachability_runtime_s, 6),
                    "trajectory_runtime_s": round(trajectory_runtime_s, 6),
                }
            )
            continue

        coordination_start = time.perf_counter()
        coord = run_coordination_sim(candidate, task_model_cfg, traj, seed)
        coordination_runtime_s = time.perf_counter() - coordination_start
        deployment = estimate_deployment_profile(
            candidate,
            cost_model_cfg,
            mover_utilisation=coord.mover_utilisation,
            waiting_time_s=coord.waiting_time_s,
        )
        capex = deployment.capex
        complexity = deployment.complexity
        breakdown = score_candidate(
            throughput=coord.throughput,
            throughput_target=throughput_target,
            capex=capex,
            complexity=complexity,
            conflicts=coord.conflict_penalty,
            waiting_time_s=coord.waiting_time_s,
            mover_utilisation=coord.mover_utilisation,
            scoring_cfg=scoring_cfg,
        )
        regime_metrics = throughput_regime_metrics(coord.throughput, throughput_target)
        architecture_diagnostics = candidate.get("architecture_diagnostics", {})
        architecture_complexity_score = float(architecture_diagnostics.get("architecture_complexity_score", complexity))
        architecture_footprint_m3 = float(architecture_diagnostics.get("architecture_footprint_m3", 0.0))
        architecture_robustness_margin_min = float(
            architecture_diagnostics.get("architecture_robustness_margin_min", 0.0)
        )
        architecture_score = architecture_pareto_score(
            throughput=coord.throughput,
            collision_risk=coord.conflict_penalty,
            architecture_complexity_score=architecture_complexity_score,
            architecture_footprint_m3=architecture_footprint_m3,
            architecture_robustness_margin_min=architecture_robustness_margin_min,
            weights=candidate.get("architecture_objective_weights"),
        )
        candidate_runtime_s = time.perf_counter() - candidate_eval_start
        coordination_task_count = max(1, int(coord.evaluated_task_count))
        planner_task_count = max(1, int(traj.planned_task_count))

        evaluated_row = {
            "candidate": candidate,
            "metrics": {
                "trajectory_time_s": traj.trajectory_time_s,
                "energy_proxy": traj.energy_proxy,
                "path_length_m": traj.path_length_m,
                "trajectory_calibration_factor": traj.calibration_factor,
                "trajectory_lateral_path_m": traj.lateral_path_m,
                "trajectory_vertical_path_m": traj.vertical_path_m,
                "trajectory_envelope_penalty_m": traj.envelope_penalty_m,
                "trajectory_selected_archetype": traj.selected_archetype,
                "trajectory_planner_mode": traj.planner_mode,
                "trajectory_planned_task_count": traj.planned_task_count,
                "trajectory_planned_scene_count": traj.planned_scene_count,
                "trajectory_scene_obstacle_task_count": traj.scene_obstacle_task_count,
                "trajectory_scene_generalized_geometry_task_count": traj.scene_generalized_geometry_task_count,
                "trajectory_scene_detour_task_count": traj.scene_detour_task_count,
                "trajectory_scene_obstacle_pressure_mean": traj.scene_obstacle_pressure_mean,
                "trajectory_scene_direct_path_blocked_fraction": traj.scene_direct_path_blocked_fraction,
                "trajectory_refinement_task_count": traj.refinement_task_count,
                "trajectory_refinement_iteration_mean": traj.refinement_iteration_mean,
                "trajectory_refinement_selected_tier": traj.refinement_selected_tier,
                "trajectory_segment_count": traj.trajectory_segment_count,
                "trajectory_planner_iteration_count": traj.planner_iteration_count,
                "trajectory_candidate_archetype_count": traj.candidate_archetype_count,
                "trajectory_admissible_archetype_count": traj.admissible_archetype_count,
                "trajectory_clearance_margin": traj.clearance_margin,
                "trajectory_conflict_exposure": traj.conflict_exposure,
                "trajectory_shared_volume_exposure": traj.shared_volume_exposure,
                "trajectory_local_zone_exposure": traj.local_zone_exposure,
                "trajectory_reentry_cost": traj.reentry_cost,
                "trajectory_blocked_release_risk": traj.blocked_release_risk,
                "trajectory_packaging_violation_risk": traj.packaging_violation_risk,
                "trajectory_objective_cost": traj.objective_cost,
                "trajectory_control_effort_integral": traj.control_effort_integral,
                "trajectory_collision_potential_integral": traj.collision_potential_integral,
                "trajectory_strain_penalty_integral": traj.strain_penalty_integral,
                "trajectory_traction_margin_n": traj.traction_margin_n,
                "trajectory_tangential_force_n": traj.tangential_force_n,
                "trajectory_traction_limit_force_n": traj.traction_limit_force_n,
                "trajectory_warp_scale": traj.warp_scale,
                "trajectory_dynamic_infeasible_reason": traj.dynamic_infeasible_reason,
                "coordination_evaluation_mode": coord.evaluation_mode,
                "coordination_evaluated_task_count": coord.evaluated_task_count,
                "coordination_evaluated_scene_count": coord.evaluated_scene_count,
                "coordination_scene_conditioned_conflicts": coord.scene_conditioned_conflicts,
                "coordination_scene_detour_reservations": coord.scene_detour_reservations,
                "coordination_execution_perturbed_task_fraction": coord.execution_perturbed_task_fraction,
                "coordination_execution_recovery_delay_s": coord.execution_recovery_delay_s,
                "coordination_execution_state_error_mean_m": coord.execution_state_error_mean_m,
                "coordination_execution_latency_mean_s": coord.execution_latency_mean_s,
                "coordination_execution_recovery_event_fraction": coord.execution_recovery_event_fraction,
                "coordination_execution_replan_event_fraction": coord.execution_replan_event_fraction,
                "coordination_execution_failure_event_fraction": coord.execution_failure_event_fraction,
                "coordination_execution_recovery_events": coord.execution_recovery_events,
                "coordination_execution_replan_events": coord.execution_replan_events,
                "coordination_execution_failure_events": coord.execution_failure_events,
                "coordination_replanning_optimization_event_fraction": coord.replanning_optimization_event_fraction,
                "coordination_replanning_optimization_events": coord.replanning_optimization_events,
                "coordination_replanning_optimization_selected_tier": coord.replanning_optimization_selected_tier,
                "coordination_occupancy_query_count": coord.occupancy_query_count,
                "coordination_conflict_resolution_count": coord.conflict_resolution_count,
                "coordination_conflict_trace_event_count": len(coord.occupancy_conflict_trace),
                "evaluation_mode": "native_mode"
                if traj.planner_mode == "task_native" and coord.evaluation_mode == "native_mode"
                else "proxy_mode",
                "reachability_runtime_s": round(reachability_runtime_s, 6),
                "trajectory_runtime_s": round(trajectory_runtime_s, 6),
                "coordination_runtime_s": round(coordination_runtime_s, 6),
                "candidate_runtime_s": round(candidate_runtime_s, 6),
                "trajectory_runtime_per_task_s": round(trajectory_runtime_s / planner_task_count, 6),
                "coordination_runtime_per_task_s": round(coordination_runtime_s / coordination_task_count, 6),
                "candidate_runtime_per_task_s": round(candidate_runtime_s / coordination_task_count, 6),
                "runtime_budget_downgrade_applied": False,
                "throughput": coord.throughput,
                "mover_utilisation": coord.mover_utilisation,
                "waiting_time_s": coord.waiting_time_s,
                "conflict_penalty": coord.conflict_penalty,
                "queue_delay_s": coord.queue_delay_s,
                "blocking_delay_s": coord.blocking_delay_s,
                "interference_events": coord.interference_events,
                "queue_event_fraction": coord.queue_event_fraction,
                "blocking_event_fraction": coord.blocking_event_fraction,
                "burst_arrival_fraction": coord.burst_arrival_fraction,
                "place_congestion_delay_s": coord.place_congestion_delay_s,
                "retry_delay_s": coord.retry_delay_s,
                "retry_event_fraction": coord.retry_event_fraction,
                "retry_events": coord.retry_events,
                "skipped_tasks": coord.skipped_tasks,
                "skipped_task_fraction": coord.skipped_task_fraction,
                "reservation_delay_s": coord.reservation_delay_s,
                "shared_zone_delay_s": coord.shared_zone_delay_s,
                "corridor_delay_s": coord.corridor_delay_s,
                "shared_zone_conflicts": coord.shared_zone_conflicts,
                "corridor_conflicts": coord.corridor_conflicts,
                "pick_zone_delay_s": coord.pick_zone_delay_s,
                "place_zone_delay_s": coord.place_zone_delay_s,
                "pick_zone_conflicts": coord.pick_zone_conflicts,
                "place_zone_conflicts": coord.place_zone_conflicts,
                "blocked_release_events": coord.blocked_release_events,
                "shared_zone_occupied_fraction": coord.shared_zone_occupied_fraction,
                "corridor_occupied_fraction": coord.corridor_occupied_fraction,
                "motion_archetype_selection_counts": coord.motion_archetype_selection_counts,
                "motion_non_direct_selection_rate": coord.motion_non_direct_selection_rate,
                "motion_shared_volume_exposure_mean": coord.motion_shared_volume_exposure_mean,
                "motion_local_zone_exposure_mean": coord.motion_local_zone_exposure_mean,
                "motion_blocked_release_risk_mean": coord.motion_blocked_release_risk_mean,
                "motion_packaging_violation_risk_mean": coord.motion_packaging_violation_risk_mean,
                "motion_selected_archetype": coord.motion_selected_archetype,
                "motion_manifold_stiffness_mean": coord.motion_manifold_stiffness_mean,
                "coordination_warp_events_count": coord.coordination_warp_events_count,
                "architecture_complexity_score": round(architecture_complexity_score, 6),
                "architecture_footprint_m3": round(architecture_footprint_m3, 6),
                "architecture_robustness_margin_min": round(architecture_robustness_margin_min, 6),
                "architecture_pareto_score": architecture_score,
                "deployment_mechanical_capex_cost": deployment.mechanical_capex_cost,
                "deployment_controls_capex_cost": deployment.controls_capex_cost,
                "deployment_sensing_capex_cost": deployment.sensing_capex_cost,
                "deployment_commissioning_capex_cost": deployment.commissioning_capex_cost,
                "deployment_controls_architecture_burden": deployment.controls_architecture_burden,
                "deployment_sensing_instrumentation_burden": deployment.sensing_instrumentation_burden,
                "deployment_commissioning_burden": deployment.commissioning_burden,
                "deployment_maintenance_burden": deployment.maintenance_burden,
                "deployment_integration_burden": deployment.integration_burden,
                "deployment_dominant_capex_driver": deployment.dominant_capex_driver,
                "deployment_dominant_complexity_driver": deployment.dominant_complexity_driver,
                "capex": breakdown.capex,
                "complexity": breakdown.complexity,
                "score_mode": breakdown.score_mode,
                "score": breakdown.score,
                "utility_score": breakdown.utility_score,
                "throughput_reward": breakdown.throughput_reward,
                "throughput_deficit_penalty": breakdown.throughput_deficit_penalty,
                "capex_penalty": breakdown.capex_penalty,
                "complexity_penalty": breakdown.complexity_penalty,
                "conflict_penalty_component": breakdown.conflict_penalty_component,
                "waiting_penalty": breakdown.waiting_penalty,
                "utilisation_imbalance_penalty": breakdown.utilisation_imbalance_penalty,
                "reachability_stage": reach.evaluation_stage,
                "reachability_model_kind": reach.model_kind,
                "reachability_envelope_score": reach.envelope_score,
                "reachability_source_access_ratio": reach.source_access_ratio,
                "reachability_destination_access_ratio": reach.destination_access_ratio,
                "reachability_corridor_overlap_ratio": reach.corridor_overlap_ratio,
                "reachability_packaging_loss_ratio": reach.packaging_loss_ratio,
                **regime_metrics,
            },
        }
        evaluated_rows.append(evaluated_row)
        if candidate.get("source") == "baseline_nominal":
            nominal_baseline_record = {
                "candidate": candidate,
                "feasible": True,
                "metrics": evaluated_row["metrics"],
                "reachability_stage": reach.evaluation_stage,
                "envelope_score": reach.envelope_score,
            }
        feasible_count_per_family[family] += 1

    ranked = sorted(evaluated_rows, key=lambda row: row["metrics"]["score"], reverse=True)
    per_family_best = _best_by_family(ranked)
    baseline_best = _best_baseline(ranked, proof_point_cfg["baseline"]["family"])
    nominal_baseline = _nominal_baseline(ranked)
    global_best = ranked[0] if ranked else None
    score_margin = _score_margin(global_best, baseline_best)
    score_margin_nominal = _score_margin(global_best, nominal_baseline)

    audit_payload = {
        "candidate_count_per_family": dict(candidate_count_per_family),
        "search_count_per_family": dict(search_count_per_family),
        "feasible_count_per_family": dict(feasible_count_per_family),
        "rejection_reason_counts_per_family": {
            family: dict(reason_counts)
            for family, reason_counts in rejection_reason_counts_per_family.items()
        },
        "reachability_stage_counts_per_family": {
            family: dict(stage_counts)
            for family, stage_counts in reachability_stage_counts_per_family.items()
        },
        "parameter_diversity_per_family": _parameter_diversity(param_observations),
        "best_per_family": per_family_best,
        "baseline_best_4_cartesian": baseline_best,
        "baseline_nominal_4_cartesian": nominal_baseline_record,
        "global_best": global_best,
        "score_margin_vs_baseline": score_margin,
        "score_margin_vs_nominal_baseline": score_margin_nominal,
    }

    return {
        "seed": seed,
        "generated_candidates": candidates,
        "rejected_candidates": rejected_rows,
        "ranked_results": ranked,
        "family_coverage": dict(candidate_count_per_family),
        "family_search_coverage": dict(search_count_per_family),
        "auditor_inputs": audit_payload,
    }


def summarize_reproducibility(seed_results: list[dict[str, Any]]) -> dict[str, Any]:
    winners = []
    scores = []
    margins = []
    nominal_margins = []
    for result in seed_results:
        ranked = result["ranked_results"]
        if ranked:
            winners.append(ranked[0]["candidate"]["family"])
            scores.append(float(ranked[0]["metrics"]["score"]))
        margin = result["auditor_inputs"]["score_margin_vs_baseline"]
        if margin is not None:
            margins.append(float(margin))
        nominal_margin = result["auditor_inputs"].get("score_margin_vs_nominal_baseline")
        if nominal_margin is not None:
            nominal_margins.append(float(nominal_margin))

    winner_agreement = 0.0
    if winners:
        dominant = max(set(winners), key=winners.count)
        winner_agreement = winners.count(dominant) / len(winners)

    return {
        "seed_count": len(seed_results),
        "winner_family_agreement_fraction": round(winner_agreement, 6),
        "top_score_mean": round(statistics.mean(scores), 6) if scores else None,
        "top_score_stddev": round(statistics.pstdev(scores), 6) if len(scores) > 1 else 0.0,
        "score_margin_vs_baseline_mean": round(statistics.mean(margins), 6) if margins else None,
        "score_margin_vs_nominal_baseline_mean": round(statistics.mean(nominal_margins), 6)
        if nominal_margins
        else None,
    }


def _best_by_family(ranked: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    by_family: dict[str, dict[str, Any]] = {}
    for row in ranked:
        family = row["candidate"]["family"]
        if family not in by_family:
            by_family[family] = row
    return by_family


def _best_baseline(ranked: list[dict[str, Any]], baseline_family: str) -> dict[str, Any] | None:
    baseline_rows = [row for row in ranked if row["candidate"]["family"] == baseline_family]
    if not baseline_rows:
        return None
    return baseline_rows[0]


def _nominal_baseline(ranked: list[dict[str, Any]]) -> dict[str, Any] | None:
    for row in ranked:
        if row["candidate"].get("source") == "baseline_nominal":
            return row
    return None


def _score_margin(
    global_best: dict[str, Any] | None, baseline_best: dict[str, Any] | None
) -> float | None:
    if not global_best or not baseline_best:
        return None
    return round(
        float(global_best["metrics"]["score"]) - float(baseline_best["metrics"]["score"]), 6
    )


def _parameter_diversity(obs: dict[str, dict[str, list[float]]]) -> dict[str, dict[str, dict[str, float]]]:
    out: dict[str, dict[str, dict[str, float]]] = {}
    for family, params in obs.items():
        out[family] = {}
        for param_name, values in params.items():
            if not values:
                continue
            out[family][param_name] = {
                "min": round(min(values), 6),
                "max": round(max(values), 6),
                "mean": round(statistics.mean(values), 6),
            }
    return out
