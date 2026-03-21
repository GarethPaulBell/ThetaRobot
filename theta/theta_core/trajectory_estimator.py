from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
import statistics
from typing import Any

from benchmark.architecture_types import instantiate_candidate_machine_runtime

from .geometry import (
    DynamicallyInfeasible,
    enforce_centripetal_limit,
    enforce_internal_reaction_limit,
    enforce_traction_limit,
    generate_spatiotemporal_buffer,
    inverse_manipulability_penalty,
    manipulability_index,
)
from .motion_archetypes import (
    MotionArchetypeCandidate,
    build_motion_actuator_geometry,
    direct_corridor_only,
    evaluate_transfer_motion,
    representative_task_instance,
    representative_transfer_task,
)
from .task_sampler import sample_feasibility_tasks
from .trajectory_solver import plan_machine_task_trajectory


Vector3 = tuple[float, float, float]


@dataclass(frozen=True)
class TrajectoryEstimate:
    trajectory_time_s: float
    energy_proxy: float
    feasible_flag: bool
    path_length_m: float
    calibration_factor: float
    lateral_path_m: float
    vertical_path_m: float
    envelope_penalty_m: float
    selected_archetype: str
    planner_mode: str
    planned_task_count: int
    planned_scene_count: int
    scene_obstacle_task_count: int
    scene_generalized_geometry_task_count: int
    scene_detour_task_count: int
    scene_obstacle_pressure_mean: float
    scene_direct_path_blocked_fraction: float
    refinement_task_count: int
    refinement_iteration_mean: float
    refinement_selected_tier: str
    trajectory_segment_count: int
    planner_iteration_count: int
    candidate_archetype_count: int
    admissible_archetype_count: int
    clearance_margin: float
    conflict_exposure: float
    shared_volume_exposure: float
    local_zone_exposure: float
    reentry_cost: float
    blocked_release_risk: float
    packaging_violation_risk: float
    objective_cost: float
    control_effort_integral: float
    collision_potential_integral: float
    strain_penalty_integral: float
    traction_margin_n: float
    tangential_force_n: float
    traction_limit_force_n: float
    warp_scale: float
    dynamic_infeasible_reason: str


@dataclass(frozen=True)
class _TrajectoryPlanCandidate:
    archetype: str
    waypoints: tuple[Vector3, ...]
    base_travel_time_s: float
    base_energy_proxy: float
    path_length_m: float
    calibration_factor: float
    lateral_path_m: float
    vertical_path_m: float
    envelope_penalty_m: float
    clearance_margin: float
    conflict_exposure: float
    shared_volume_exposure: float
    local_zone_exposure: float
    reentry_cost: float
    blocked_release_risk: float
    packaging_violation_risk: float


@dataclass(frozen=True)
class _KinodynamicEvaluation:
    feasible: bool
    archetype: str
    warped_time_s: float
    energy_proxy: float
    objective_cost: float
    control_effort_integral: float
    collision_potential_integral: float
    strain_penalty_integral: float
    traction_margin_n: float
    tangential_force_n: float
    traction_limit_force_n: float
    warp_scale: float
    dynamic_infeasible_reason: str


def estimate_trajectory(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    reachability: Any | None = None,
) -> TrajectoryEstimate:
    native_estimate = _estimate_native_trajectory(candidate, task_model, reachability)
    if native_estimate is not None:
        return native_estimate

    if not direct_corridor_only(task_model):
        bundle = evaluate_transfer_motion(
            candidate=candidate,
            task_model=task_model,
            task=representative_transfer_task(task_model),
            reachability=reachability,
        )
        plans = tuple(_plan_from_motion_candidate(item) for item in bundle.candidates)
        evaluations = tuple(
            _optimize_kinodynamic_plan(candidate, plan, task_model, reachability)
            for plan in plans
        )
        feasible = tuple(item for item in evaluations if item.feasible)
        selected = min(feasible, key=_evaluation_selection_cost) if feasible else None
        fallback = min(evaluations, key=_evaluation_fallback_cost) if evaluations else None
        return _trajectory_estimate_from_selection(
            plans=plans,
            evaluations=evaluations,
            selected=selected,
            fallback=fallback,
        )

    direct_plan = _direct_corridor_plan(candidate, task_model, reachability)
    evaluation = _optimize_kinodynamic_plan(candidate, direct_plan, task_model, reachability)
    return _trajectory_estimate_from_selection(
        plans=(direct_plan,),
        evaluations=(evaluation,),
        selected=evaluation if evaluation.feasible else None,
        fallback=evaluation,
    )


def _trajectory_estimate_from_selection(
    *,
    plans: tuple[_TrajectoryPlanCandidate, ...],
    evaluations: tuple[_KinodynamicEvaluation, ...],
    selected: _KinodynamicEvaluation | None,
    fallback: _KinodynamicEvaluation | None,
) -> TrajectoryEstimate:
    plan_count = len(plans)
    evaluation = selected or fallback
    if evaluation is None:
        return _infeasible_estimate(
            selected_archetype="none",
            candidate_archetype_count=plan_count,
            admissible_archetype_count=0,
            dynamic_reason="no_trajectory_plans_available",
        )
    selected_plan = next((plan for plan in plans if plan.archetype == evaluation.archetype), None)
    if selected_plan is None:
        return _infeasible_estimate(
            selected_archetype=evaluation.archetype,
            candidate_archetype_count=plan_count,
            admissible_archetype_count=0,
            dynamic_reason=evaluation.dynamic_infeasible_reason or "trajectory_plan_lookup_failed",
        )
    feasible_count = sum(1 for item in evaluations if item.feasible)
    if selected is not None:
        return TrajectoryEstimate(
            trajectory_time_s=round(evaluation.warped_time_s, 6),
            energy_proxy=round(evaluation.energy_proxy, 6),
            feasible_flag=True,
            path_length_m=selected_plan.path_length_m,
            calibration_factor=selected_plan.calibration_factor,
            lateral_path_m=selected_plan.lateral_path_m,
            vertical_path_m=selected_plan.vertical_path_m,
            envelope_penalty_m=selected_plan.envelope_penalty_m,
            selected_archetype=selected_plan.archetype,
            planner_mode="proxy_kinodynamic",
            planned_task_count=1,
            planned_scene_count=1,
            scene_obstacle_task_count=0,
            scene_generalized_geometry_task_count=0,
            scene_detour_task_count=0,
            scene_obstacle_pressure_mean=0.0,
            scene_direct_path_blocked_fraction=0.0,
            refinement_task_count=0,
            refinement_iteration_mean=0.0,
            refinement_selected_tier="topology_only",
            trajectory_segment_count=max(1, len(selected_plan.waypoints) - 1),
            planner_iteration_count=len(evaluations),
            candidate_archetype_count=plan_count,
            admissible_archetype_count=max(1, feasible_count),
            clearance_margin=selected_plan.clearance_margin,
            conflict_exposure=selected_plan.conflict_exposure,
            shared_volume_exposure=selected_plan.shared_volume_exposure,
            local_zone_exposure=selected_plan.local_zone_exposure,
            reentry_cost=selected_plan.reentry_cost,
            blocked_release_risk=selected_plan.blocked_release_risk,
            packaging_violation_risk=selected_plan.packaging_violation_risk,
            objective_cost=round(selected.objective_cost, 6),
            control_effort_integral=round(selected.control_effort_integral, 6),
            collision_potential_integral=round(selected.collision_potential_integral, 6),
            strain_penalty_integral=round(selected.strain_penalty_integral, 6),
            traction_margin_n=round(selected.traction_margin_n, 6),
            tangential_force_n=round(selected.tangential_force_n, 6),
            traction_limit_force_n=round(selected.traction_limit_force_n, 6),
            warp_scale=round(selected.warp_scale, 6),
            dynamic_infeasible_reason="",
        )
    return TrajectoryEstimate(
        trajectory_time_s=float("inf"),
        energy_proxy=float("inf"),
        feasible_flag=False,
        path_length_m=selected_plan.path_length_m,
        calibration_factor=selected_plan.calibration_factor,
        lateral_path_m=selected_plan.lateral_path_m,
        vertical_path_m=selected_plan.vertical_path_m,
        envelope_penalty_m=selected_plan.envelope_penalty_m,
        selected_archetype=selected_plan.archetype,
        planner_mode="proxy_kinodynamic",
        planned_task_count=0,
        planned_scene_count=1,
        scene_obstacle_task_count=0,
        scene_generalized_geometry_task_count=0,
        scene_detour_task_count=0,
        scene_obstacle_pressure_mean=0.0,
        scene_direct_path_blocked_fraction=0.0,
        refinement_task_count=0,
        refinement_iteration_mean=0.0,
        refinement_selected_tier="topology_only",
        trajectory_segment_count=max(1, len(selected_plan.waypoints) - 1),
        planner_iteration_count=len(evaluations),
        candidate_archetype_count=plan_count,
        admissible_archetype_count=0,
        clearance_margin=selected_plan.clearance_margin,
        conflict_exposure=selected_plan.conflict_exposure,
        shared_volume_exposure=selected_plan.shared_volume_exposure,
        local_zone_exposure=selected_plan.local_zone_exposure,
        reentry_cost=selected_plan.reentry_cost,
        blocked_release_risk=selected_plan.blocked_release_risk,
        packaging_violation_risk=selected_plan.packaging_violation_risk,
        objective_cost=float("inf"),
        control_effort_integral=float("inf"),
        collision_potential_integral=float("inf"),
        strain_penalty_integral=float("inf"),
        traction_margin_n=round(evaluation.traction_margin_n, 6),
        tangential_force_n=round(evaluation.tangential_force_n, 6),
        traction_limit_force_n=round(evaluation.traction_limit_force_n, 6),
        warp_scale=round(evaluation.warp_scale, 6),
        dynamic_infeasible_reason=evaluation.dynamic_infeasible_reason or "trajectory_dynamically_infeasible",
    )


def _infeasible_estimate(
    *,
    selected_archetype: str,
    candidate_archetype_count: int,
    admissible_archetype_count: int,
    dynamic_reason: str,
) -> TrajectoryEstimate:
    return TrajectoryEstimate(
        trajectory_time_s=float("inf"),
        energy_proxy=float("inf"),
        feasible_flag=False,
        path_length_m=float("inf"),
        calibration_factor=1.0,
        lateral_path_m=float("inf"),
        vertical_path_m=float("inf"),
        envelope_penalty_m=float("inf"),
        selected_archetype=selected_archetype,
        planner_mode="proxy_kinodynamic",
        planned_task_count=0,
        planned_scene_count=0,
        scene_obstacle_task_count=0,
        scene_generalized_geometry_task_count=0,
        scene_detour_task_count=0,
        scene_obstacle_pressure_mean=0.0,
        scene_direct_path_blocked_fraction=0.0,
        refinement_task_count=0,
        refinement_iteration_mean=0.0,
        refinement_selected_tier="topology_only",
        trajectory_segment_count=0,
        planner_iteration_count=0,
        candidate_archetype_count=candidate_archetype_count,
        admissible_archetype_count=admissible_archetype_count,
        clearance_margin=float("-inf"),
        conflict_exposure=1.0,
        shared_volume_exposure=1.0,
        local_zone_exposure=1.0,
        reentry_cost=float("inf"),
        blocked_release_risk=1.0,
        packaging_violation_risk=1.0,
        objective_cost=float("inf"),
        control_effort_integral=float("inf"),
        collision_potential_integral=float("inf"),
        strain_penalty_integral=float("inf"),
        traction_margin_n=float("-inf"),
        tangential_force_n=float("inf"),
        traction_limit_force_n=0.0,
        warp_scale=1.0,
        dynamic_infeasible_reason=dynamic_reason,
    )


def _estimate_native_trajectory(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    reachability: Any | None,
) -> TrajectoryEstimate | None:
    """Aggregate explicit native plans over sampled tasks for genotype candidates."""

    if not isinstance(candidate.get("machine_genotype"), dict):
        return None
    try:
        runtime = instantiate_candidate_machine_runtime(candidate)
    except ValueError:
        return None

    tasks = sample_feasibility_tasks(task_model, runtime.workspace)
    if not tasks:
        tasks = (representative_task_instance(task_model),)

    selected_plans = []
    candidate_counts: list[int] = []
    feasible_counts: list[int] = []
    planned_scene_ids: set[str] = set()
    fallback_reason = "native_planner_produced_no_candidates"
    planner_iteration_count = 0
    for task in tasks:
        bundle = plan_machine_task_trajectory(runtime, task, task_model, reachability=reachability)
        planner_iteration_count += len(bundle.candidates)
        candidate_counts.append(len(bundle.candidates))
        feasible = [plan for plan in bundle.candidates if plan.feasible]
        feasible_counts.append(len(feasible))
        if bundle.selected is not None and bundle.selected.feasible:
            selected_plans.append(bundle.selected)
            planned_scene_ids.add(str(getattr(task, "scene_id", "scene_base")))
        elif bundle.candidates:
            fallback_reason = bundle.candidates[0].dynamic_infeasible_reason or fallback_reason

    if not selected_plans:
        return TrajectoryEstimate(
            trajectory_time_s=float("inf"),
            energy_proxy=float("inf"),
            feasible_flag=False,
            path_length_m=float("inf"),
            calibration_factor=1.0,
            lateral_path_m=float("inf"),
            vertical_path_m=float("inf"),
            envelope_penalty_m=float("inf"),
            selected_archetype="none",
            planner_mode="task_native",
            planned_task_count=0,
            planned_scene_count=len({str(getattr(task, 'scene_id', 'scene_base')) for task in tasks}),
            scene_obstacle_task_count=0,
            scene_generalized_geometry_task_count=0,
            scene_detour_task_count=0,
            scene_obstacle_pressure_mean=0.0,
            scene_direct_path_blocked_fraction=0.0,
            refinement_task_count=0,
            refinement_iteration_mean=0.0,
            refinement_selected_tier="topology_only",
            trajectory_segment_count=0,
            planner_iteration_count=planner_iteration_count,
            candidate_archetype_count=max(candidate_counts) if candidate_counts else 0,
            admissible_archetype_count=max(feasible_counts) if feasible_counts else 0,
            clearance_margin=float("-inf"),
            conflict_exposure=1.0,
            shared_volume_exposure=1.0,
            local_zone_exposure=1.0,
            reentry_cost=float("inf"),
            blocked_release_risk=1.0,
            packaging_violation_risk=1.0,
            objective_cost=float("inf"),
            control_effort_integral=float("inf"),
            collision_potential_integral=float("inf"),
            strain_penalty_integral=float("inf"),
            traction_margin_n=float("-inf"),
            tangential_force_n=float("inf"),
            traction_limit_force_n=0.0,
            warp_scale=1.0,
            dynamic_infeasible_reason=fallback_reason,
        )

    return TrajectoryEstimate(
        trajectory_time_s=round(statistics.mean(plan.total_time_s for plan in selected_plans), 6),
        energy_proxy=round(statistics.mean(plan.energy_proxy for plan in selected_plans), 6),
        feasible_flag=True,
        path_length_m=round(statistics.mean(plan.path_length_m for plan in selected_plans), 6),
        calibration_factor=round(statistics.mean(plan.calibration_factor for plan in selected_plans), 6),
        lateral_path_m=round(statistics.mean(plan.lateral_path_m for plan in selected_plans), 6),
        vertical_path_m=round(statistics.mean(plan.vertical_path_m for plan in selected_plans), 6),
        envelope_penalty_m=round(statistics.mean(plan.envelope_penalty_m for plan in selected_plans), 6),
        selected_archetype=_dominant_native_archetype(selected_plans),
        planner_mode="task_native",
        planned_task_count=len(selected_plans),
        planned_scene_count=max(1, len(planned_scene_ids)),
        scene_obstacle_task_count=sum(1 for plan in selected_plans if int(getattr(plan, "scene_obstacle_count", 0)) > 0),
        scene_generalized_geometry_task_count=sum(
            1 for plan in selected_plans if int(getattr(plan, "scene_generalized_geometry_count", 0)) > 0
        ),
        scene_detour_task_count=sum(1 for plan in selected_plans if bool(getattr(plan, "scene_detour_required", False))),
        scene_obstacle_pressure_mean=round(
            statistics.mean(float(getattr(plan, "scene_obstacle_pressure", 0.0)) for plan in selected_plans),
            6,
        ),
        scene_direct_path_blocked_fraction=round(
            statistics.mean(1.0 if bool(getattr(plan, "scene_direct_path_blocked", False)) else 0.0 for plan in selected_plans),
            6,
        ),
        refinement_task_count=sum(1 for plan in selected_plans if int(getattr(plan, "refinement_iteration", 0)) > 0),
        refinement_iteration_mean=round(
            statistics.mean(float(getattr(plan, "refinement_iteration", 0)) for plan in selected_plans),
            6,
        ),
        refinement_selected_tier=_dominant_native_refinement_tier(selected_plans),
        trajectory_segment_count=int(round(statistics.mean(len(plan.segments) for plan in selected_plans))),
        planner_iteration_count=planner_iteration_count,
        candidate_archetype_count=max(candidate_counts) if candidate_counts else 0,
        admissible_archetype_count=max(1, int(round(statistics.mean(feasible_counts)))) if feasible_counts else 1,
        clearance_margin=round(statistics.mean(plan.clearance_margin for plan in selected_plans), 6),
        conflict_exposure=round(statistics.mean(plan.conflict_exposure for plan in selected_plans), 6),
        shared_volume_exposure=round(statistics.mean(plan.shared_volume_exposure for plan in selected_plans), 6),
        local_zone_exposure=round(statistics.mean(plan.local_zone_exposure for plan in selected_plans), 6),
        reentry_cost=round(statistics.mean(plan.reentry_cost for plan in selected_plans), 6),
        blocked_release_risk=round(statistics.mean(plan.blocked_release_risk for plan in selected_plans), 6),
        packaging_violation_risk=round(statistics.mean(plan.packaging_violation_risk for plan in selected_plans), 6),
        objective_cost=round(statistics.mean(plan.objective_cost for plan in selected_plans), 6),
        control_effort_integral=round(statistics.mean(plan.control_effort_integral for plan in selected_plans), 6),
        collision_potential_integral=round(statistics.mean(plan.collision_potential_integral for plan in selected_plans), 6),
        strain_penalty_integral=round(statistics.mean(plan.strain_penalty_integral for plan in selected_plans), 6),
        traction_margin_n=round(min(plan.traction_margin_n for plan in selected_plans), 6),
        tangential_force_n=round(max(plan.tangential_force_n for plan in selected_plans), 6),
        traction_limit_force_n=round(max(plan.traction_limit_force_n for plan in selected_plans), 6),
        warp_scale=round(statistics.mean(plan.speed_scale for plan in selected_plans), 6),
        dynamic_infeasible_reason="",
    )


def _dominant_native_archetype(selected_plans: list[Any]) -> str:
    counts: dict[str, int] = {}
    for plan in selected_plans:
        counts[str(plan.archetype)] = counts.get(str(plan.archetype), 0) + 1
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[0][0]


def _dominant_native_refinement_tier(selected_plans: list[Any]) -> str:
    counts: dict[str, int] = {}
    for plan in selected_plans:
        counts[str(getattr(plan, "refinement_tier", "topology_only"))] = (
            counts.get(str(getattr(plan, "refinement_tier", "topology_only")), 0) + 1
        )
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[0][0]


def _plan_from_motion_candidate(item: MotionArchetypeCandidate) -> _TrajectoryPlanCandidate:
    return _TrajectoryPlanCandidate(
        archetype=item.archetype,
        waypoints=item.waypoints,
        base_travel_time_s=item.travel_time_est,
        base_energy_proxy=item.energy_proxy,
        path_length_m=item.path_length_m,
        calibration_factor=item.calibration_factor,
        lateral_path_m=item.lateral_path_m,
        vertical_path_m=item.vertical_path_m,
        envelope_penalty_m=max(0.0, item.path_length_m - _distance3(item.waypoints[0], item.waypoints[-1])),
        clearance_margin=item.clearance_margin,
        conflict_exposure=item.conflict_exposure,
        shared_volume_exposure=item.shared_volume_exposure,
        local_zone_exposure=item.local_zone_exposure,
        reentry_cost=item.reentry_cost,
        blocked_release_risk=item.blocked_release_risk,
        packaging_violation_risk=item.packaging_violation_risk,
    )


def _direct_corridor_plan(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    reachability: Any | None,
) -> _TrajectoryPlanCandidate:
    task = representative_transfer_task(task_model)
    signature = _trajectory_signature(candidate, task_model, reachability)
    (
        time_s,
        energy,
        feasible,
        path_length_m,
        calibration_factor,
        lateral_path_m,
        vertical_path_m,
        envelope_penalty_m,
    ) = _estimate_from_signature(signature)
    pick = (
        float(task["pick"][0]),
        float(task["pick"][1]),
        float(task.get("pick_height_m", 0.0)),
    )
    place = (
        float(task["place"][0]),
        float(task["place"][1]),
        float(task.get("place_height_m", 0.0)),
    )
    base_time = time_s if math.isfinite(time_s) and time_s > 0.0 else max(0.1, path_length_m)
    return _TrajectoryPlanCandidate(
        archetype="direct_corridor",
        waypoints=(pick, place),
        base_travel_time_s=base_time,
        base_energy_proxy=energy if math.isfinite(energy) else float(path_length_m),
        path_length_m=path_length_m if feasible else float("inf"),
        calibration_factor=calibration_factor,
        lateral_path_m=lateral_path_m,
        vertical_path_m=vertical_path_m,
        envelope_penalty_m=envelope_penalty_m,
        clearance_margin=0.0,
        conflict_exposure=0.0,
        shared_volume_exposure=1.0,
        local_zone_exposure=0.0,
        reentry_cost=0.0,
        blocked_release_risk=0.0,
        packaging_violation_risk=0.0,
    )


def _optimize_kinodynamic_plan(
    candidate: dict[str, Any],
    plan: _TrajectoryPlanCandidate,
    task_model: dict[str, Any],
    reachability: Any | None,
) -> _KinodynamicEvaluation:
    settings = _kinodynamic_settings(task_model, candidate)
    if len(plan.waypoints) < 2 or not math.isfinite(plan.path_length_m) or plan.path_length_m <= 0.0:
        return _failed_evaluation(plan.archetype, "invalid_plan_geometry", 1.0)
    best: _KinodynamicEvaluation | None = None
    for warp_scale in settings["warp_scales"]:
        evaluation = _simulate_warped_plan(
            candidate=candidate,
            plan=plan,
            task_model=task_model,
            reachability=reachability,
            settings=settings,
            warp_scale=warp_scale,
        )
        if evaluation.feasible:
            if best is None or _evaluation_selection_cost(evaluation) < _evaluation_selection_cost(best):
                best = evaluation
        elif best is None:
            best = evaluation
    assert best is not None
    return best


def _simulate_warped_plan(
    *,
    candidate: dict[str, Any],
    plan: _TrajectoryPlanCandidate,
    task_model: dict[str, Any],
    reachability: Any | None,
    settings: dict[str, Any],
    warp_scale: float,
) -> _KinodynamicEvaluation:
    base_time = max(1e-6, float(plan.base_travel_time_s))
    warped_time = base_time / max(1e-6, float(warp_scale))
    motion_geometry = build_motion_actuator_geometry(
        candidate,
        normal_force=(0.0, 0.0, -float(settings["normal_force_n"])),
        traction_mu=float(settings["traction_mu"]),
    )
    base_volume = motion_geometry.swept_volume()
    total_mass_kg = float(motion_geometry.morphology.mass_kg) + settings["payload_mass_kg"]
    segments = _segment_lengths(plan.waypoints)
    total_distance = sum(segments)
    speed_cap = float(settings["speed_cap_scale"]) * float(task_model["max_effector_velocity_m_per_s"])
    accel_cap = float(settings["accel_cap_scale"]) * float(task_model["max_effector_acceleration_m_per_s2"])
    if total_distance <= 1e-9:
        return _failed_evaluation(plan.archetype, "degenerate_path_length", warp_scale)
    control_effort = 0.0
    collision_potential = 0.0
    strain_penalty = 0.0
    traction_margin = float("inf")
    max_tangential_force = 0.0
    traction_limit_force = 0.0
    manip = _plan_manipulability(candidate, plan, motion_geometry, reachability)
    try:
        for idx, segment_length in enumerate(segments):
            if segment_length <= 1e-9:
                continue
            segment_time = warped_time * (segment_length / total_distance)
            direction = _segment_direction(plan.waypoints[idx], plan.waypoints[idx + 1])
            speed = segment_length / max(1e-6, segment_time)
            if speed > speed_cap + 1e-9:
                raise DynamicallyInfeasible(
                    f"speed_cap_exceeded: required {speed:.3f} m/s exceeds cap {speed_cap:.3f} m/s"
                )
            tangential_accel = min(accel_cap, 4.0 * segment_length / max(1e-6, segment_time * segment_time))
            applied_force = _scale(direction, total_mass_kg * tangential_accel)
            traction_check = enforce_traction_limit(
                anchor=motion_geometry.state.anchor,
                applied_force=applied_force,
                reason="tangential_acceleration_limit",
                dynamic_limits=settings["dynamic_limits"],
            )
            traction_limit_force = max(traction_limit_force, traction_check.limit_force_n)
            max_tangential_force = max(max_tangential_force, traction_check.tangential_force_n)
            traction_margin = min(
                traction_margin,
                traction_check.limit_force_n - traction_check.tangential_force_n,
            )
            curvature = _segment_curvature(plan.waypoints, idx)
            if curvature > 0.0:
                curvature_check = enforce_centripetal_limit(
                    anchor=motion_geometry.state.anchor,
                    mass_kg=total_mass_kg,
                    speed_m_per_s=speed,
                    curvature_m_inv=curvature,
                    direction=direction,
                    dynamic_limits=settings["dynamic_limits"],
                )
                traction_limit_force = max(traction_limit_force, curvature_check.limit_force_n)
                max_tangential_force = max(max_tangential_force, curvature_check.tangential_force_n)
                traction_margin = min(
                    traction_margin,
                    curvature_check.limit_force_n - curvature_check.tangential_force_n,
                )
            internal_accel = _internal_shape_acceleration(
                motion_geometry.morphology.family,
                warp_scale,
                tangential_accel,
                plan,
            )
            if _norm(internal_accel) > 0.0:
                internal_check = enforce_internal_reaction_limit(
                    anchor=motion_geometry.state.anchor,
                    mass_kg=max(0.2, 0.2 * total_mass_kg),
                    internal_acceleration=internal_accel,
                    dynamic_limits=settings["dynamic_limits"],
                )
                traction_limit_force = max(traction_limit_force, internal_check.limit_force_n)
                max_tangential_force = max(max_tangential_force, internal_check.tangential_force_n)
                traction_margin = min(
                    traction_margin,
                    internal_check.limit_force_n - internal_check.tangential_force_n,
                )
            buffer = generate_spatiotemporal_buffer(
                base_volume,
                velocity=_scale(direction, speed),
                max_deceleration_m_per_s2=max(1e-6, min(accel_cap, motion_geometry.state.anchor.max_deceleration_m_per_s2)),
                control_latency_s=float(settings["buffer_latency_s"]),
            )
            exposure_density = _collision_density(plan, buffer)
            control_effort += (speed * speed + 0.15 * tangential_accel * tangential_accel) * segment_time
            collision_potential += exposure_density * segment_time
            strain_penalty += inverse_manipulability_penalty(manip) * (1.0 + 0.15 * warp_scale * warp_scale) * segment_time
        objective_cost = (
            settings["weights"]["control_effort"] * control_effort
            + settings["weights"]["collision_potential"] * collision_potential
            + settings["weights"]["strain_penalty"] * strain_penalty
        )
        energy_proxy = plan.base_energy_proxy * (0.95 + 0.14 * warp_scale * warp_scale) + 0.05 * control_effort
        return _KinodynamicEvaluation(
            feasible=True,
            archetype=plan.archetype,
            warped_time_s=warped_time,
            energy_proxy=energy_proxy,
            objective_cost=objective_cost,
            control_effort_integral=control_effort,
            collision_potential_integral=collision_potential,
            strain_penalty_integral=strain_penalty,
            traction_margin_n=traction_margin if math.isfinite(traction_margin) else traction_limit_force,
            tangential_force_n=max_tangential_force,
            traction_limit_force_n=traction_limit_force,
            warp_scale=warp_scale,
            dynamic_infeasible_reason="",
        )
    except DynamicallyInfeasible as exc:
        return _KinodynamicEvaluation(
            feasible=False,
            archetype=plan.archetype,
            warped_time_s=float("inf"),
            energy_proxy=float("inf"),
            objective_cost=float("inf"),
            control_effort_integral=float("inf"),
            collision_potential_integral=float("inf"),
            strain_penalty_integral=float("inf"),
            traction_margin_n=traction_margin if math.isfinite(traction_margin) else float("-inf"),
            tangential_force_n=max_tangential_force,
            traction_limit_force_n=traction_limit_force,
            warp_scale=warp_scale,
            dynamic_infeasible_reason=str(exc),
        )


def _failed_evaluation(archetype: str, reason: str, warp_scale: float) -> _KinodynamicEvaluation:
    return _KinodynamicEvaluation(
        feasible=False,
        archetype=archetype,
        warped_time_s=float("inf"),
        energy_proxy=float("inf"),
        objective_cost=float("inf"),
        control_effort_integral=float("inf"),
        collision_potential_integral=float("inf"),
        strain_penalty_integral=float("inf"),
        traction_margin_n=float("-inf"),
        tangential_force_n=float("inf"),
        traction_limit_force_n=0.0,
        warp_scale=warp_scale,
        dynamic_infeasible_reason=reason,
    )


def _evaluation_selection_cost(item: _KinodynamicEvaluation) -> tuple[float, float, float]:
    return (float(item.objective_cost), float(item.warped_time_s), -float(item.traction_margin_n))


def _evaluation_fallback_cost(item: _KinodynamicEvaluation) -> tuple[float, float, float]:
    margin = float(item.traction_margin_n)
    margin_rank = -margin if math.isfinite(margin) else float("inf")
    return (margin_rank, float(item.warp_scale), float(item.tangential_force_n))


def _kinodynamic_settings(task_model: dict[str, Any], candidate: dict[str, Any]) -> dict[str, Any]:
    cfg = task_model.get("kinodynamic_optimization", {})
    if not isinstance(cfg, dict):
        cfg = {}
    weights_cfg = cfg.get("weights", {})
    if not isinstance(weights_cfg, dict):
        weights_cfg = {}
    warp_scales = cfg.get("warp_scales", [0.85, 1.0, 1.15])
    if not isinstance(warp_scales, (list, tuple)) or not warp_scales:
        warp_scales = [1.0]
    avg_payload_mass_kg = 0.001 * _avg_range(task_model.get("mass_g", (0.0, 0.0)))
    geometry = build_motion_actuator_geometry(candidate)
    estimated_normal_force = max(90.0, 2.5 * (geometry.morphology.mass_kg + avg_payload_mass_kg) * 9.81)
    dynamic_limits = dict(geometry.morphology.dynamic_limits)
    if bool(cfg.get("allow_clamp_force_increase", False)):
        dynamic_limits["increase_clamping_force"] = True
        dynamic_limits["max_clamping_force_n"] = float(
            cfg.get("max_clamping_force_n", estimated_normal_force * 1.5)
        )
    return {
        "weights": {
            "control_effort": float(weights_cfg.get("control_effort", 1.0)),
            "collision_potential": float(weights_cfg.get("collision_potential", 8.0)),
            "strain_penalty": float(weights_cfg.get("strain_penalty", 0.12)),
        },
        "warp_scales": tuple(sorted(max(0.4, float(value)) for value in warp_scales)),
        "buffer_latency_s": float(cfg.get("buffer_latency_s", dynamic_limits.get("control_latency_s", 0.02))),
        "traction_mu": float(cfg.get("traction_mu", 0.55)),
        "normal_force_n": float(cfg.get("normal_force_n", estimated_normal_force)),
        "payload_mass_kg": avg_payload_mass_kg,
        "speed_cap_scale": float(cfg.get("speed_cap_scale", 1.1)),
        "accel_cap_scale": float(cfg.get("accel_cap_scale", 1.0)),
        "dynamic_limits": dynamic_limits,
    }


def _collision_density(plan: _TrajectoryPlanCandidate, buffer: Any) -> float:
    reference_radius = max(0.04, float(buffer.base_volume.reference_radius_m))
    buffer_gain = 1.0 + float(buffer.forward_extension_m) / reference_radius
    clearance_risk = max(0.0, -float(plan.clearance_margin))
    zone_density = (
        0.7 * float(plan.shared_volume_exposure)
        + 0.45 * float(plan.local_zone_exposure)
        + 0.35 * float(plan.conflict_exposure)
        + 0.25 * float(plan.packaging_violation_risk)
        + 0.2 * clearance_risk
        + 0.08 * float(plan.reentry_cost)
        + 0.05 * float(plan.blocked_release_risk)
    )
    return zone_density * buffer_gain


def _plan_manipulability(
    candidate: dict[str, Any],
    plan: _TrajectoryPlanCandidate,
    geometry: Any,
    reachability: Any | None,
) -> float:
    family = str(candidate.get("family", ""))
    morphology_family = str(geometry.morphology.family)
    if morphology_family == "rigid_serial" and geometry.morphology.link_lengths_m:
        value = manipulability_index(geometry.morphology.link_lengths_m, geometry.state.q)
        return max(0.05, value)
    if family == "rod_link_grabber_array":
        curvature = abs(float(geometry.state.q[1])) if len(geometry.state.q) > 1 else 0.0
        return max(0.08, 1.25 - 0.22 * curvature - 0.18 * float(plan.packaging_violation_risk))
    if family == "cartesian_multi_arm":
        extension = float(geometry.state.q[0]) if geometry.state.q else 1.0
        spacing = float(candidate.get("parameters", {}).get("arm_spacing_m", 0.25))
        return max(0.12, 1.55 - 0.55 * extension - 0.45 * max(0.0, 0.22 - spacing))
    reach_sig = _reachability_signature(reachability)
    envelope = reach_sig[5] if len(reach_sig) > 5 else None
    envelope_term = 0.0 if envelope is None else max(0.0, 1.1 - float(envelope))
    return max(0.1, 1.35 - 0.22 * float(plan.packaging_violation_risk) - 0.2 * envelope_term)


def _internal_shape_acceleration(
    morphology_family: str,
    warp_scale: float,
    tangential_accel: float,
    plan: _TrajectoryPlanCandidate,
) -> Vector3:
    warp_gain = max(0.0, float(warp_scale) - 1.0)
    if warp_gain <= 0.0:
        return (0.0, 0.0, 0.0)
    if morphology_family == "spine_sweep":
        return (0.0, 0.35 * tangential_accel * warp_gain * (1.0 + plan.packaging_violation_risk), 0.0)
    if morphology_family == "telescoping":
        return (0.18 * tangential_accel * warp_gain, 0.0, 0.0)
    return (0.0, 0.0, 0.0)


def _segment_lengths(waypoints: tuple[Vector3, ...]) -> list[float]:
    return [_distance3(waypoints[idx], waypoints[idx + 1]) for idx in range(len(waypoints) - 1)]


def _segment_direction(a: Vector3, b: Vector3) -> Vector3:
    return _unit((float(b[0]) - float(a[0]), float(b[1]) - float(a[1]), float(b[2]) - float(a[2])))


def _segment_curvature(waypoints: tuple[Vector3, ...], idx: int) -> float:
    if idx <= 0 or idx >= len(waypoints) - 2:
        return 0.0
    prev_dir = _segment_direction(waypoints[idx - 1], waypoints[idx])
    next_dir = _segment_direction(waypoints[idx], waypoints[idx + 1])
    dot = _clamp(_dot(prev_dir, next_dir), -1.0, 1.0)
    turn_angle = math.acos(dot)
    length_scale = max(
        1e-6,
        0.5 * (_distance3(waypoints[idx - 1], waypoints[idx]) + _distance3(waypoints[idx], waypoints[idx + 1])),
    )
    return turn_angle / length_scale


def _trajectory_signature(candidate: dict[str, Any], task_model: dict[str, Any], reachability: Any | None) -> tuple:
    params = tuple(sorted(candidate.get("parameters", {}).items()))
    handling = task_model.get("handling_variability", {})
    reachability_signature = _reachability_signature(reachability)
    return (
        candidate["family"],
        int(candidate["mover_count"]),
        tuple(candidate.get("chain_template", [])),
        params,
        tuple(task_model["pick_region_m"]),
        tuple(task_model["place_region_m"]),
        tuple(task_model.get("diameter_mm", [0.0, 0.0])),
        tuple(task_model.get("mass_g", [0.0, 0.0])),
        _freeze_value(handling) if isinstance(handling, dict) else tuple(),
        reachability_signature,
        float(task_model["max_effector_velocity_m_per_s"]),
        float(task_model["max_effector_acceleration_m_per_s2"]),
        bool(task_model.get("bruising_sensitive", False)),
    )


@lru_cache(maxsize=16384)
def _estimate_from_signature(signature: tuple) -> tuple[float, float, bool, float, float, float, float, float]:
    (
        family,
        mover_count,
        chain_template,
        params_tuple,
        pick_region,
        place_region,
        diameter_mm,
        mass_g,
        handling_tuple,
        reachability_signature,
        vmax,
        amax,
        bruising,
    ) = signature
    params = dict(params_tuple)
    chain = list(chain_template)
    handling = dict(handling_tuple)

    if vmax <= 0.0 or amax <= 0.0:
        return (float("inf"), float("inf"), False, float("inf"), 1.0, float("inf"), float("inf"), float("inf"))

    family_distance, accel_scale, settle_time, energy_scale, lateral_path_m, vertical_path_m = _family_motion_terms(
        family=family,
        mover_count=mover_count,
        chain_template=chain,
        params=params,
        pick_region=pick_region,
        place_region=place_region,
    )
    path_scale, accel_bias, settle_bias, energy_bias, calibration_factor = _envelope_calibration_terms(
        family=family,
        pick_region=pick_region,
        place_region=place_region,
        reachability_signature=reachability_signature,
    )
    raw_path = family_distance
    family_distance *= path_scale
    accel_scale *= accel_bias
    settle_time += settle_bias
    energy_scale *= energy_bias

    if bruising:
        accel_scale *= 1.04
        settle_time += 0.01
    avg_diameter = _avg_range(diameter_mm)
    avg_mass = _avg_range(mass_g)
    diameter_sensitivity = float(handling.get("diameter_velocity_sensitivity", 0.0))
    mass_sensitivity = float(handling.get("mass_acceleration_sensitivity", 0.0))
    bruising_speed_scale = float(handling.get("bruising_speed_scale", 1.0))
    settle_range = handling.get("settle_time_s", (0.0, 0.0))
    settle_time += _avg_range(settle_range)

    size_scale = 1.0 + diameter_sensitivity * max(0.0, (avg_diameter - 70.0) / 30.0)
    mass_scale = 1.0 + mass_sensitivity * max(0.0, (avg_mass - 150.0) / 150.0)
    if bruising:
        size_scale *= max(0.6, bruising_speed_scale)

    eff_vmax = max(0.1, (vmax / max(0.75, accel_scale)) / max(0.75, size_scale))
    eff_amax = max(0.1, (amax / max(0.75, accel_scale)) / max(0.75, mass_scale))
    move_time = _profile_time(path_length=family_distance, vmax=eff_vmax, amax=eff_amax)
    coordination_overhead = 0.012 * max(1, mover_count)
    trajectory_time = move_time + settle_time + coordination_overhead
    energy_proxy = (family_distance * energy_scale * (1.0 + 0.05 * mover_count)) / max(0.1, eff_vmax)
    feasible = trajectory_time < 0.95 * 30.0
    return (
        round(trajectory_time, 6),
        round(energy_proxy, 6),
        feasible,
        round(family_distance, 6),
        round(calibration_factor, 6),
        round(lateral_path_m * path_scale, 6),
        round(vertical_path_m * path_scale, 6),
        round(max(0.0, family_distance - raw_path), 6),
    )


def _family_motion_terms(
    family: str,
    mover_count: int,
    chain_template: list[str],
    params: dict[str, float | int],
    pick_region: tuple[float, float, float],
    place_region: tuple[float, float, float],
) -> tuple[float, float, float, float, float, float]:
    transfer_x = abs(float(pick_region[0]) - float(place_region[0])) + 0.35 * (
        float(pick_region[0]) + float(place_region[0])
    )
    transfer_y = 0.35 * (float(pick_region[1]) + float(place_region[1]))
    transfer_z = 0.55 * (float(pick_region[2]) + float(place_region[2]))
    required_x = max(float(pick_region[0]), float(place_region[0]))
    required_y = max(float(pick_region[1]), float(place_region[1]))
    required_z = max(float(pick_region[2]), float(place_region[2]))

    if family == "cartesian_multi_arm":
        travel_x = float(params.get("travel_x_m", required_x))
        travel_y = float(params.get("travel_y_m", required_y))
        travel_z = float(params.get("travel_z_m", required_z))
        grippers = int(params.get("grippers_per_arm", 1))
        arm_spacing = float(params.get("arm_spacing_m", 0.25))
        overhang = float(params.get("frame_overhang_m", 0.0))
        x_margin = _reach_margin(travel_x, required_x)
        y_margin = _reach_margin(travel_y, required_y)
        z_margin = _reach_margin(travel_z, required_z)
        path = (
            transfer_x * (1.0 + 0.12 / x_margin)
            + transfer_y * (1.0 + 0.1 / y_margin)
            + transfer_z * (1.0 + 0.08 / z_margin)
        )
        accel_scale = (
            1.0
            + 0.04 * max(0.0, 0.25 - arm_spacing)
            + 0.03 * max(0, mover_count - 1)
            + 0.05 * max(0, grippers - 1)
            + 0.04 * overhang
        )
        settle = 0.13 + 0.018 * max(0, grippers - 1)
        energy_scale = 1.0 + 0.04 * max(0, grippers - 1)
        lateral_path = transfer_x * (1.0 + 0.12 / x_margin) + transfer_y * (1.0 + 0.1 / y_margin)
        vertical_path = transfer_z * (1.0 + 0.08 / z_margin)
        return (max(0.1, path), accel_scale, settle, energy_scale, max(0.05, lateral_path), max(0.05, vertical_path))

    if family == "rod_link_grabber_array":
        carriage = float(params.get("carriage_travel_x_m", required_x))
        rod_length = float(params.get("rod_length_m", 0.55))
        pivot_spacing = float(params.get("pivot_spacing_m", 0.4))
        z_clearance = float(params.get("z_clearance_m", required_z))
        stroke_angle = float(params.get("stroke_angle_deg", 90.0))
        grippers = int(params.get("grippers_per_rod", 1))
        x_margin = _reach_margin(carriage + rod_length, required_x)
        y_margin = _reach_margin(2.0 * pivot_spacing, required_y)
        z_margin = _reach_margin(z_clearance, required_z)
        stroke_ratio = _clamp((stroke_angle - 45.0) / 135.0, 0.0, 1.0)
        carriage_bonus = 0.92 if "linear_x" in chain_template else 1.03
        path = carriage_bonus * (
            transfer_x * (1.0 + 0.15 / x_margin)
            + transfer_y * (1.08 + 0.22 * (1.0 - stroke_ratio) + 0.1 / y_margin)
            + transfer_z * (1.02 + 0.08 / z_margin)
            + 0.18 * rod_length
        )
        accel_scale = (
            1.08
            + 0.18 * (1.0 - stroke_ratio)
            + 0.06 * max(0.0, 0.45 - pivot_spacing)
            + 0.03 * max(0, mover_count - 1)
        )
        settle = 0.16 + 0.012 * max(0, grippers - 1) + 0.02 * (1.0 - stroke_ratio)
        energy_scale = 1.08 + 0.08 * (1.0 - stroke_ratio)
        lateral_path = carriage_bonus * (
            transfer_x * (1.0 + 0.15 / x_margin)
            + transfer_y * (1.08 + 0.22 * (1.0 - stroke_ratio) + 0.1 / y_margin)
            + 0.18 * rod_length
        )
        vertical_path = carriage_bonus * (transfer_z * (1.02 + 0.08 / z_margin))
        return (max(0.1, path), accel_scale, settle, energy_scale, max(0.05, lateral_path), max(0.05, vertical_path))

    span_x = float(params.get("gantry_span_x_m", required_x))
    span_y = float(params.get("gantry_span_y_m", required_y))
    z_lift = float(params.get("z_lift_m", required_z))
    head_count = int(params.get("head_count", 1))
    head_spacing = float(params.get("head_spacing_m", 0.12))
    overhang = float(params.get("beam_overhang_m", 0.0))
    x_margin = _reach_margin(span_x, required_x)
    y_margin = _reach_margin(span_y, required_y)
    z_margin = _reach_margin(z_lift, required_z)
    density_penalty = max(0.0, 0.18 - head_spacing)
    path = (
        transfer_x * (1.0 + 0.1 / x_margin)
        + transfer_y * (0.95 + 0.45 * density_penalty + 0.08 / y_margin)
        + transfer_z * (0.98 + 0.08 / z_margin)
        + 0.03 * max(0, head_count - 1)
    )
    accel_scale = (
        0.98
        + 0.06 * density_penalty
        + 0.02 * max(0, mover_count - 1)
        + 0.08 * overhang
    )
    settle = 0.11 + 0.006 * max(0, head_count - 1)
    energy_scale = 0.94 + 0.03 * max(0, head_count - 1)
    lateral_path = (
        transfer_x * (1.0 + 0.1 / x_margin)
        + transfer_y * (0.95 + 0.45 * density_penalty + 0.08 / y_margin)
        + 0.03 * max(0, head_count - 1)
    )
    vertical_path = transfer_z * (0.98 + 0.08 / z_margin)
    return (max(0.1, path), accel_scale, settle, energy_scale, max(0.05, lateral_path), max(0.05, vertical_path))


def _profile_time(path_length: float, vmax: float, amax: float) -> float:
    ramp_time = vmax / amax
    ramp_dist = 0.5 * amax * ramp_time * ramp_time
    if 2.0 * ramp_dist >= path_length:
        return 2.0 * math.sqrt(path_length / amax)
    cruise_dist = path_length - (2.0 * ramp_dist)
    return 2.0 * ramp_time + (cruise_dist / vmax)


def _distance3(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    dx = float(a[0]) - float(b[0])
    dy = float(a[1]) - float(b[1])
    dz = float(a[2]) - float(b[2])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def _reach_margin(available: float, required: float) -> float:
    return max(0.12, available - required + 0.12)


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _avg_range(value: tuple[float, float] | tuple[int, int] | list[float] | list[int] | Any) -> float:
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return 0.5 * (float(value[0]) + float(value[1]))
    if isinstance(value, (int, float)):
        return float(value)
    return 0.0


def _freeze_value(value: Any) -> Any:
    if isinstance(value, dict):
        return tuple(sorted((key, _freeze_value(inner)) for key, inner in value.items()))
    if isinstance(value, list):
        return tuple(_freeze_value(item) for item in value)
    return value


def _reachability_signature(reachability: Any | None) -> tuple[float | None, ...]:
    if reachability is None:
        return (None, None, None, None, None, None)
    if isinstance(reachability, dict):
        return (
            _as_float(reachability.get("reach_x_m")),
            _as_float(reachability.get("reach_y_m")),
            _as_float(reachability.get("reach_z_m")),
            _as_float(reachability.get("footprint_x_m")),
            _as_float(reachability.get("footprint_y_m")),
            _as_float(reachability.get("envelope_score")),
        )
    return (
        _as_float(getattr(reachability, "reach_x_m", None)),
        _as_float(getattr(reachability, "reach_y_m", None)),
        _as_float(getattr(reachability, "reach_z_m", None)),
        _as_float(getattr(reachability, "footprint_x_m", None)),
        _as_float(getattr(reachability, "footprint_y_m", None)),
        _as_float(getattr(reachability, "envelope_score", None)),
    )


def _envelope_calibration_terms(
    family: str,
    pick_region: tuple[float, float, float],
    place_region: tuple[float, float, float],
    reachability_signature: tuple[float | None, ...],
) -> tuple[float, float, float, float, float]:
    reach_x, reach_y, reach_z, footprint_x, footprint_y, envelope_score = reachability_signature
    required_x = max(float(pick_region[0]), float(place_region[0]))
    required_y = max(float(pick_region[1]), float(place_region[1]))
    required_z = max(float(pick_region[2]), float(place_region[2]))
    if reach_x is None or reach_y is None or reach_z is None or footprint_x is None or footprint_y is None:
        return (1.0, 1.0, 0.0, 1.0, 1.0)

    x_coverage = reach_x / max(0.1, required_x)
    y_coverage = reach_y / max(0.1, required_y)
    z_coverage = reach_z / max(0.1, required_z)
    footprint_efficiency = (required_x * required_y) / max(0.1, footprint_x * footprint_y)
    baseline = _REFERENCE_ENVELOPE_BASELINES.get(
        family,
        {"envelope_score": 1.05, "footprint_efficiency": 0.65},
    )
    score_term = 1.0
    if envelope_score is not None:
        score_term = max(0.92, min(1.08, baseline["envelope_score"] / max(0.85, envelope_score)))
    efficiency_term = max(
        0.94,
        min(1.08, baseline["footprint_efficiency"] / max(0.35, min(1.1, footprint_efficiency))),
    )
    coverage_term = max(
        0.94,
        min(1.1, 1.02 - 0.06 * (x_coverage - 1.0) - 0.04 * (y_coverage - 1.0) - 0.02 * (z_coverage - 1.0)),
    )
    calibration_factor = max(0.88, min(1.15, score_term * efficiency_term * coverage_term))
    accel_bias = max(0.92, min(1.08, 0.96 + 0.04 * calibration_factor))
    settle_bias = max(-0.02, min(0.04, 0.03 * (calibration_factor - 1.0)))
    energy_bias = max(0.94, min(1.08, 0.97 + 0.06 * calibration_factor))
    return (calibration_factor, accel_bias, settle_bias, energy_bias, calibration_factor)


def _as_float(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)


def _scale(vector: Vector3, scalar: float) -> Vector3:
    return (float(vector[0]) * scalar, float(vector[1]) * scalar, float(vector[2]) * scalar)


def _dot(a: Vector3, b: Vector3) -> float:
    return float(a[0]) * float(b[0]) + float(a[1]) * float(b[1]) + float(a[2]) * float(b[2])


def _norm(vector: Vector3) -> float:
    return math.sqrt(_dot(vector, vector))


def _unit(vector: Vector3) -> Vector3:
    magnitude = _norm(vector)
    if magnitude <= 1e-12:
        return (0.0, 0.0, 0.0)
    return (vector[0] / magnitude, vector[1] / magnitude, vector[2] / magnitude)


_REFERENCE_ENVELOPE_BASELINES = {
    "cartesian_multi_arm": {"envelope_score": 1.1, "footprint_efficiency": 0.72},
    "rod_link_grabber_array": {"envelope_score": 1.08, "footprint_efficiency": 0.62},
    "gantry_multi_head": {"envelope_score": 1.18, "footprint_efficiency": 0.58},
}
