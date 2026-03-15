from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

from .geometry import (
    DynamicallyInfeasible,
    enforce_centripetal_limit,
    enforce_internal_reaction_limit,
    enforce_traction_limit,
    generate_spatiotemporal_buffer,
    inverse_manipulability_penalty,
    manipulability_index,
)
from .motion_archetypes import motion_archetype_settings
from .runtime_types import MachineRuntime, TaskInstance, TrajectorySegment


Vector3 = tuple[float, float, float]


@dataclass(frozen=True)
class NativeTrajectoryPlan:
    feasible: bool
    task_id: str
    archetype: str
    planner_mode: str
    total_time_s: float
    energy_proxy: float
    path_length_m: float
    lateral_path_m: float
    vertical_path_m: float
    envelope_penalty_m: float
    calibration_factor: float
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
    speed_scale: float
    topology_rank: int
    dynamic_infeasible_reason: str
    segments: tuple[TrajectorySegment, ...]


@dataclass(frozen=True)
class NativeTrajectoryPlanBundle:
    task_id: str
    planner_mode: str
    selected: NativeTrajectoryPlan | None
    candidates: tuple[NativeTrajectoryPlan, ...]
    enabled_archetypes: tuple[str, ...]


@dataclass(frozen=True)
class _PathTopology:
    archetype: str
    waypoints: tuple[Vector3, ...]
    clearance_margin: float
    conflict_exposure: float
    shared_volume_exposure: float
    local_zone_exposure: float
    reentry_cost: float
    blocked_release_risk: float
    packaging_violation_risk: float
    topology_rank: int


def plan_machine_task_trajectory(
    machine: MachineRuntime,
    task: TaskInstance,
    task_model: dict[str, Any],
    *,
    reachability: Any | None = None,
) -> NativeTrajectoryPlanBundle:
    """Plan deterministic candidate trajectories for one machine-task pair.

    This is the Stage 7 native inner loop. It is intentionally benchmark-grade:
    a small deterministic set of topology candidates is generated, each
    topology is time-parameterized, kinodynamic limits are enforced, and the
    lowest-cost feasible plan is selected.
    """

    settings = _planner_settings(machine, task_model)
    topologies = _generate_path_topologies(machine, task, settings)
    candidates: list[NativeTrajectoryPlan] = []
    for topology in topologies[: int(settings["iteration_cap"])]:
        for speed_scale in settings["speed_scales"]:
            candidates.append(
                _evaluate_topology(
                    machine=machine,
                    task=task,
                    topology=topology,
                    speed_scale=float(speed_scale),
                    settings=settings,
                    reachability=reachability,
                )
            )

    feasible = [plan for plan in candidates if plan.feasible]
    selected = min(
        feasible,
        key=lambda plan: (
            float(plan.objective_cost),
            float(plan.total_time_s),
            int(plan.topology_rank),
            -float(plan.speed_scale),
        ),
    ) if feasible else None
    return NativeTrajectoryPlanBundle(
        task_id=task.task_id,
        planner_mode="task_native",
        selected=selected,
        candidates=tuple(candidates),
        enabled_archetypes=tuple(str(name) for name in settings["enabled_archetypes"]),
    )


def _planner_settings(machine: MachineRuntime, task_model: dict[str, Any]) -> dict[str, Any]:
    motion_settings = motion_archetype_settings(task_model)
    planner_cfg = task_model.get("native_motion_planner", {})
    if not isinstance(planner_cfg, dict):
        planner_cfg = {}
    kinodynamic_cfg = task_model.get("kinodynamic_optimization", {})
    if not isinstance(kinodynamic_cfg, dict):
        kinodynamic_cfg = {}
    weight_cfg = kinodynamic_cfg.get("weights", {})
    if not isinstance(weight_cfg, dict):
        weight_cfg = {}

    primary = machine.primary_actuator()
    dynamic_limits = dict(primary.dynamic_limits)
    speed_scales = planner_cfg.get("speed_scales", [0.7, 0.85, 1.0])
    if not isinstance(speed_scales, (list, tuple)) or not speed_scales:
        speed_scales = [1.0]
    max_velocity = float(
        dynamic_limits.get(
            "max_velocity",
            dynamic_limits.get("max_velocity_m_per_s", task_model.get("max_effector_velocity_m_per_s", 1.0)),
        )
    )
    max_acceleration = float(
        dynamic_limits.get(
            "max_acceleration",
            dynamic_limits.get("max_acceleration_m_per_s2", task_model.get("max_effector_acceleration_m_per_s2", 1.0)),
        )
    )
    max_deceleration = float(
        dynamic_limits.get("max_deceleration_m_per_s2", max_acceleration)
    )
    estimated_normal_force = max(
        90.0,
        abs(float(primary.state.normal_force[2])),
        2.2 * float(primary.geometry.morphology.mass_kg) * 9.81,
    )
    return {
        "enabled_archetypes": tuple(motion_settings["enabled_archetypes"]),
        "weights": {
            "control_effort": float(weight_cfg.get("control_effort", 1.0)),
            "collision_potential": float(weight_cfg.get("collision_potential", 8.0)),
            "strain_penalty": float(weight_cfg.get("strain_penalty", 0.12)),
        },
        "speed_scales": tuple(sorted(max(0.35, float(item)) for item in speed_scales)),
        "time_step_s": float(machine.workspace.discretization.time_step_s),
        "horizon_s": float(planner_cfg.get("horizon_s", min(6.0, float(task_model.get("evaluation_horizon_s", 6.0))))),
        "iteration_cap": int(planner_cfg.get("iteration_cap", 16)),
        "brake_yield_pause_s": float(planner_cfg.get("brake_yield_pause_s", 0.18)),
        "max_velocity_m_per_s": max(0.1, max_velocity),
        "max_acceleration_m_per_s2": max(0.1, max_acceleration),
        "max_deceleration_m_per_s2": max(0.1, max_deceleration),
        "traction_mu": float(primary.state.traction_mu),
        "normal_force_n": max(estimated_normal_force, abs(float(primary.state.normal_force[2]))),
        "dynamic_limits": dynamic_limits,
    }


def _generate_path_topologies(
    machine: MachineRuntime,
    task: TaskInstance,
    settings: dict[str, Any],
) -> tuple[_PathTopology, ...]:
    """Generate family-independent path topologies from workspace geometry."""

    workspace = machine.workspace
    pick = task.pick_point
    place = task.place_point
    enabled = tuple(str(name) for name in settings["enabled_archetypes"])
    diameter_margin = max(0.04, 1.4 * float(task.object_diameter_m))
    top_z = float(workspace.bounds_max[2])
    high_clearance_z = min(top_z - 0.02, max(float(pick[2]), float(place[2])) + max(0.12, diameter_margin))
    shell_y = _select_shell_y(workspace, pick, place)
    arc_mid_y = _select_arc_mid_y(workspace, pick, place, diameter_margin)
    topologies: list[_PathTopology] = []

    for topology_rank, archetype in enumerate(enabled):
        if archetype == "direct_corridor":
            waypoints = (pick, place)
            clearance_margin = min(high_clearance_z - float(pick[2]), high_clearance_z - float(place[2])) - 0.08
            topologies.append(
                _PathTopology(
                    archetype=archetype,
                    waypoints=waypoints,
                    clearance_margin=round(clearance_margin, 6),
                    conflict_exposure=0.66,
                    shared_volume_exposure=1.0,
                    local_zone_exposure=0.56,
                    reentry_cost=0.02,
                    blocked_release_risk=0.48,
                    packaging_violation_risk=_boundary_risk(workspace, waypoints, 0.3 * diameter_margin),
                    topology_rank=topology_rank,
                )
            )
        elif archetype == "vertical_first":
            lift_z = max(float(pick[2]), float(place[2]), high_clearance_z)
            waypoints = (
                pick,
                (float(pick[0]), float(pick[1]), lift_z),
                (float(place[0]), float(place[1]), lift_z),
                place,
            )
            topologies.append(
                _PathTopology(
                    archetype=archetype,
                    waypoints=waypoints,
                    clearance_margin=round(top_z - lift_z - 0.02, 6),
                    conflict_exposure=0.34,
                    shared_volume_exposure=0.38,
                    local_zone_exposure=0.48,
                    reentry_cost=0.05,
                    blocked_release_risk=0.3,
                    packaging_violation_risk=_boundary_risk(workspace, waypoints, 0.2 * diameter_margin),
                    topology_rank=topology_rank,
                )
            )
        elif archetype == "safe_shell":
            shell_z = min(top_z - 0.02, max(float(pick[2]), float(place[2])) + 0.06)
            waypoints = (
                pick,
                (float(pick[0]), shell_y, shell_z),
                (float(place[0]), shell_y, shell_z),
                place,
            )
            topologies.append(
                _PathTopology(
                    archetype=archetype,
                    waypoints=waypoints,
                    clearance_margin=round(min(top_z - shell_z - 0.02, abs(shell_y - float(pick[1]))), 6),
                    conflict_exposure=0.24,
                    shared_volume_exposure=0.22,
                    local_zone_exposure=0.42,
                    reentry_cost=0.08,
                    blocked_release_risk=0.22,
                    packaging_violation_risk=_boundary_risk(workspace, waypoints, 0.12 * diameter_margin),
                    topology_rank=topology_rank,
                )
            )
        elif archetype == "arc_detour":
            mid_z = min(top_z - 0.02, max(float(pick[2]), float(place[2])) + 0.08)
            mid_x = 0.5 * (float(pick[0]) + float(place[0]))
            waypoints = (
                pick,
                (mid_x, arc_mid_y, mid_z),
                place,
            )
            topologies.append(
                _PathTopology(
                    archetype=archetype,
                    waypoints=waypoints,
                    clearance_margin=round(min(top_z - mid_z - 0.02, abs(arc_mid_y - 0.5 * (float(pick[1]) + float(place[1])))), 6),
                    conflict_exposure=0.29,
                    shared_volume_exposure=0.34,
                    local_zone_exposure=0.45,
                    reentry_cost=0.05,
                    blocked_release_risk=0.27,
                    packaging_violation_risk=_boundary_risk(workspace, waypoints, 0.16 * diameter_margin),
                    topology_rank=topology_rank,
                )
            )
        elif archetype == "brake_and_yield":
            hold_x = 0.5 * (float(pick[0]) + float(place[0]))
            hold_y = 0.5 * (float(pick[1]) + float(place[1]))
            hold_z = max(float(pick[2]), float(place[2]))
            waypoints = (
                pick,
                (hold_x, hold_y, hold_z),
                place,
            )
            topologies.append(
                _PathTopology(
                    archetype=archetype,
                    waypoints=waypoints,
                    clearance_margin=round(top_z - hold_z - 0.02, 6),
                    conflict_exposure=0.18,
                    shared_volume_exposure=0.18,
                    local_zone_exposure=0.36,
                    reentry_cost=0.12,
                    blocked_release_risk=0.14,
                    packaging_violation_risk=_boundary_risk(workspace, waypoints, 0.12 * diameter_margin),
                    topology_rank=topology_rank,
                )
            )

    return tuple(topologies)


def _evaluate_topology(
    *,
    machine: MachineRuntime,
    task: TaskInstance,
    topology: _PathTopology,
    speed_scale: float,
    settings: dict[str, Any],
    reachability: Any | None,
) -> NativeTrajectoryPlan:
    primary = machine.primary_actuator()
    morphology = primary.geometry.morphology
    total_mass_kg = float(morphology.mass_kg) + float(task.object_mass_kg)
    size_scale = 1.0 + 0.8 * float(task.object_diameter_m)
    mass_scale = 1.0 + 0.4 * float(task.object_mass_kg)
    speed_cap = max(0.08, float(settings["max_velocity_m_per_s"]) * float(speed_scale) / max(0.75, size_scale))
    accel_cap = max(0.08, float(settings["max_acceleration_m_per_s2"]) * float(speed_scale) / max(0.75, mass_scale))

    if topology.archetype == "brake_and_yield":
        speed_cap *= 0.7
        accel_cap *= 0.75

    segment_lengths = _segment_lengths(topology.waypoints)
    path_length_m = sum(segment_lengths)
    if path_length_m <= 1e-9:
        return _failed_plan(topology, task.task_id, speed_scale, "degenerate_path_length")

    total_time_s = _profile_time(path_length_m, speed_cap, accel_cap)
    if topology.archetype == "brake_and_yield":
        total_time_s += float(settings["brake_yield_pause_s"])
    if total_time_s > float(settings["horizon_s"]):
        return _failed_plan(topology, task.task_id, speed_scale, "planner_horizon_exceeded")

    control_effort = 0.0
    collision_potential = 0.0
    strain_penalty = 0.0
    traction_margin = float("inf")
    max_tangential_force = 0.0
    traction_limit_force = 0.0
    segments: list[TrajectorySegment] = []
    elapsed_s = 0.0
    manip = _runtime_manipulability(machine, topology, reachability)

    try:
        for idx, segment_length in enumerate(segment_lengths):
            start = topology.waypoints[idx]
            end = topology.waypoints[idx + 1]
            if segment_length <= 1e-9:
                continue
            segment_time = total_time_s * (segment_length / path_length_m)
            direction = _segment_direction(start, end)
            speed = segment_length / max(1e-6, segment_time)
            tangential_accel = min(accel_cap, 4.0 * segment_length / max(1e-6, segment_time * segment_time))
            applied_force = _scale(direction, total_mass_kg * tangential_accel)

            traction_check = enforce_traction_limit(
                anchor=primary.state.to_geometry_anchor_state(),
                applied_force=applied_force,
                reason="native_segment_acceleration",
                dynamic_limits=settings["dynamic_limits"],
            )
            traction_limit_force = max(traction_limit_force, traction_check.limit_force_n)
            max_tangential_force = max(max_tangential_force, traction_check.tangential_force_n)
            traction_margin = min(traction_margin, traction_check.limit_force_n - traction_check.tangential_force_n)

            curvature = _segment_curvature(topology.waypoints, idx)
            if curvature > 0.0:
                curve_check = enforce_centripetal_limit(
                    anchor=primary.state.to_geometry_anchor_state(),
                    mass_kg=total_mass_kg,
                    speed_m_per_s=speed,
                    curvature_m_inv=curvature,
                    direction=direction,
                    dynamic_limits=settings["dynamic_limits"],
                )
                traction_limit_force = max(traction_limit_force, curve_check.limit_force_n)
                max_tangential_force = max(max_tangential_force, curve_check.tangential_force_n)
                traction_margin = min(traction_margin, curve_check.limit_force_n - curve_check.tangential_force_n)

            internal_accel = _internal_shape_acceleration(morphology.family, topology.archetype, tangential_accel)
            if _norm(internal_accel) > 0.0:
                internal_check = enforce_internal_reaction_limit(
                    anchor=primary.state.to_geometry_anchor_state(),
                    mass_kg=max(0.2, 0.2 * total_mass_kg),
                    internal_acceleration=internal_accel,
                    dynamic_limits=settings["dynamic_limits"],
                )
                traction_limit_force = max(traction_limit_force, internal_check.limit_force_n)
                max_tangential_force = max(max_tangential_force, internal_check.tangential_force_n)
                traction_margin = min(traction_margin, internal_check.limit_force_n - internal_check.tangential_force_n)

            buffer = generate_spatiotemporal_buffer(
                primary.geometry.swept_volume,
                velocity=_scale(direction, speed),
                max_deceleration_m_per_s2=float(settings["max_deceleration_m_per_s2"]),
                control_latency_s=primary.state.control_latency_s,
            )
            exposure_density = _collision_density(topology, buffer)
            control_effort += (speed * speed + 0.15 * tangential_accel * tangential_accel) * segment_time
            collision_potential += exposure_density * segment_time
            strain_penalty += inverse_manipulability_penalty(manip) * segment_time

            segment = TrajectorySegment(
                segment_id=f"{task.task_id}:{topology.archetype}:{idx}",
                archetype=topology.archetype,
                start_time_s=round(elapsed_s, 6),
                end_time_s=round(elapsed_s + segment_time, 6),
                waypoints=(start, end),
                buffered_occupancy=primary.buffered_occupancy,
            )
            segments.append(segment)
            elapsed_s += segment_time

        objective_cost = (
            float(settings["weights"]["control_effort"]) * control_effort
            + float(settings["weights"]["collision_potential"]) * collision_potential
            + float(settings["weights"]["strain_penalty"]) * strain_penalty
        )
        energy_proxy = (
            path_length_m * (0.92 + 0.08 * float(speed_scale))
            + 0.05 * control_effort
            + (float(settings["brake_yield_pause_s"]) if topology.archetype == "brake_and_yield" else 0.0)
        )
        return NativeTrajectoryPlan(
            feasible=True,
            task_id=task.task_id,
            archetype=topology.archetype,
            planner_mode="task_native",
            total_time_s=round(total_time_s, 6),
            energy_proxy=round(energy_proxy, 6),
            path_length_m=round(path_length_m, 6),
            lateral_path_m=round(_polyline_lateral_length(topology.waypoints), 6),
            vertical_path_m=round(_polyline_vertical_length(topology.waypoints), 6),
            envelope_penalty_m=round(max(0.0, path_length_m - _distance3(topology.waypoints[0], topology.waypoints[-1])), 6),
            calibration_factor=1.0,
            clearance_margin=topology.clearance_margin,
            conflict_exposure=topology.conflict_exposure,
            shared_volume_exposure=topology.shared_volume_exposure,
            local_zone_exposure=topology.local_zone_exposure,
            reentry_cost=topology.reentry_cost,
            blocked_release_risk=topology.blocked_release_risk,
            packaging_violation_risk=topology.packaging_violation_risk,
            objective_cost=round(objective_cost, 6),
            control_effort_integral=round(control_effort, 6),
            collision_potential_integral=round(collision_potential, 6),
            strain_penalty_integral=round(strain_penalty, 6),
            traction_margin_n=round(traction_margin if math.isfinite(traction_margin) else traction_limit_force, 6),
            tangential_force_n=round(max_tangential_force, 6),
            traction_limit_force_n=round(traction_limit_force, 6),
            speed_scale=round(float(speed_scale), 6),
            topology_rank=topology.topology_rank,
            dynamic_infeasible_reason="",
            segments=tuple(segments),
        )
    except DynamicallyInfeasible as exc:
        return _failed_plan(topology, task.task_id, speed_scale, str(exc))


def _failed_plan(topology: _PathTopology, task_id: str, speed_scale: float, reason: str) -> NativeTrajectoryPlan:
    return NativeTrajectoryPlan(
        feasible=False,
        task_id=task_id,
        archetype=topology.archetype,
        planner_mode="task_native",
        total_time_s=float("inf"),
        energy_proxy=float("inf"),
        path_length_m=float("inf"),
        lateral_path_m=float("inf"),
        vertical_path_m=float("inf"),
        envelope_penalty_m=float("inf"),
        calibration_factor=1.0,
        clearance_margin=topology.clearance_margin,
        conflict_exposure=topology.conflict_exposure,
        shared_volume_exposure=topology.shared_volume_exposure,
        local_zone_exposure=topology.local_zone_exposure,
        reentry_cost=topology.reentry_cost,
        blocked_release_risk=topology.blocked_release_risk,
        packaging_violation_risk=topology.packaging_violation_risk,
        objective_cost=float("inf"),
        control_effort_integral=float("inf"),
        collision_potential_integral=float("inf"),
        strain_penalty_integral=float("inf"),
        traction_margin_n=float("-inf"),
        tangential_force_n=float("inf"),
        traction_limit_force_n=0.0,
        speed_scale=round(float(speed_scale), 6),
        topology_rank=topology.topology_rank,
        dynamic_infeasible_reason=reason,
        segments=tuple(),
    )


def _runtime_manipulability(machine: MachineRuntime, topology: _PathTopology, reachability: Any | None) -> float:
    primary = machine.primary_actuator()
    morphology = primary.geometry.morphology
    if morphology.family == "rigid_serial" and morphology.link_lengths_m:
        value = manipulability_index(morphology.link_lengths_m, primary.state.internal_state)
        return max(0.05, value)
    if morphology.family == "spine_sweep":
        curvature = abs(float(primary.state.internal_state[1])) if len(primary.state.internal_state) > 1 else 0.0
        return max(0.08, 1.2 - 0.25 * curvature - 0.12 * topology.packaging_violation_risk)
    envelope_score = getattr(reachability, "envelope_score", None)
    envelope_term = 0.0 if envelope_score is None else max(0.0, 1.1 - float(envelope_score))
    return max(0.1, 1.35 - 0.22 * topology.packaging_violation_risk - 0.2 * envelope_term)


def _collision_density(topology: _PathTopology, buffer: Any) -> float:
    reference_radius = max(0.04, float(buffer.base_volume.reference_radius_m))
    buffer_gain = 1.0 + float(buffer.forward_extension_m) / reference_radius
    clearance_risk = max(0.0, -float(topology.clearance_margin))
    zone_density = (
        0.7 * float(topology.shared_volume_exposure)
        + 0.45 * float(topology.local_zone_exposure)
        + 0.35 * float(topology.conflict_exposure)
        + 0.25 * float(topology.packaging_violation_risk)
        + 0.2 * clearance_risk
        + 0.08 * float(topology.reentry_cost)
        + 0.05 * float(topology.blocked_release_risk)
    )
    return zone_density * buffer_gain


def _internal_shape_acceleration(morphology_family: str, archetype: str, tangential_accel: float) -> Vector3:
    if archetype == "brake_and_yield":
        return (0.0, 0.0, 0.0)
    if morphology_family == "spine_sweep":
        return (0.0, 0.22 * tangential_accel, 0.0)
    if morphology_family == "telescoping" and archetype in {"vertical_first", "safe_shell"}:
        return (0.12 * tangential_accel, 0.0, 0.0)
    return (0.0, 0.0, 0.0)


def _select_shell_y(workspace: Any, pick: Vector3, place: Vector3) -> float:
    upper = float(workspace.bounds_max[1]) - 0.04
    lower = float(workspace.bounds_min[1]) + 0.04
    mid_y = 0.5 * (float(pick[1]) + float(place[1]))
    return upper if abs(upper - mid_y) >= abs(lower - mid_y) else lower


def _select_arc_mid_y(workspace: Any, pick: Vector3, place: Vector3, margin: float) -> float:
    mid_y = 0.5 * (float(pick[1]) + float(place[1]))
    upper = float(workspace.bounds_max[1]) - max(0.04, margin)
    lower = float(workspace.bounds_min[1]) + max(0.04, margin)
    if abs(upper - mid_y) >= abs(lower - mid_y):
        return 0.5 * (mid_y + upper)
    return 0.5 * (mid_y + lower)


def _boundary_risk(workspace: Any, waypoints: tuple[Vector3, ...], margin: float) -> float:
    min_dist = min(
        min(
            float(point[0]) - float(workspace.bounds_min[0]),
            float(workspace.bounds_max[0]) - float(point[0]),
            float(point[1]) - float(workspace.bounds_min[1]),
            float(workspace.bounds_max[1]) - float(point[1]),
            float(point[2]) - float(workspace.bounds_min[2]),
            float(workspace.bounds_max[2]) - float(point[2]),
        )
        for point in waypoints
    )
    return round(_clamp((margin - min_dist) / max(0.02, margin), 0.0, 1.0), 6)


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


def _profile_time(path_length: float, vmax: float, amax: float) -> float:
    ramp_time = vmax / amax
    ramp_dist = 0.5 * amax * ramp_time * ramp_time
    if 2.0 * ramp_dist >= path_length:
        return 2.0 * math.sqrt(path_length / amax)
    cruise_dist = path_length - (2.0 * ramp_dist)
    return 2.0 * ramp_time + (cruise_dist / vmax)


def _polyline_lateral_length(points: tuple[Vector3, ...]) -> float:
    if len(points) < 2:
        return 0.0
    return sum(
        math.sqrt((float(points[idx][0]) - float(points[idx - 1][0])) ** 2 + (float(points[idx][1]) - float(points[idx - 1][1])) ** 2)
        for idx in range(1, len(points))
    )


def _polyline_vertical_length(points: tuple[Vector3, ...]) -> float:
    if len(points) < 2:
        return 0.0
    return sum(abs(float(points[idx][2]) - float(points[idx - 1][2])) for idx in range(1, len(points)))


def _distance3(a: Vector3, b: Vector3) -> float:
    dx = float(a[0]) - float(b[0])
    dy = float(a[1]) - float(b[1])
    dz = float(a[2]) - float(b[2])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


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


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))
