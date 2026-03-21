from dataclasses import dataclass
import math
from typing import Any

from benchmark.architecture_types import instantiate_candidate_machine_runtime

from .candidate_geometry import (
    estimate_family_footprint,
    packaging_reason,
    workspace_envelope_assessment,
)
from .scene_graph import (
    build_simulation_constraints,
    machine_fits_workspace,
    point_clear_of_scene,
    polyline_scene_clearance_margin,
)
from .runtime_types import ActuatorRuntime, MachineRuntime, TaskInstance, WorkspaceState
from .task_sampler import native_feasibility_settings, sample_feasibility_tasks


@dataclass(frozen=True)
class ReachabilityResult:
    feasible: bool
    reason: str
    reach_x_m: float
    reach_y_m: float
    reach_z_m: float
    footprint_x_m: float
    footprint_y_m: float
    evaluation_stage: str
    envelope_score: float | None
    source_access_ratio: float | None
    destination_access_ratio: float | None
    corridor_overlap_ratio: float | None
    packaging_loss_ratio: float | None
    model_kind: str


def precheck_reachability(candidate: dict[str, Any], task_model: dict[str, Any]) -> ReachabilityResult:
    native_result = _native_task_precheck(candidate, task_model)
    if native_result is not None:
        return native_result

    geometry_result = _geometry_backed_precheck(candidate, task_model)
    if geometry_result is not None:
        return geometry_result

    params = candidate.get("parameters", {})
    reach_model = candidate.get("reach_model", {})
    pick_x, pick_y, pick_z = task_model["pick_region_m"]
    place_x, place_y, place_z = task_model["place_region_m"]
    need_x = max(float(pick_x), float(place_x))
    need_y = max(float(pick_y), float(place_y))
    need_z = max(float(pick_z), float(place_z))

    reach_x = _compute_axis_reach(reach_model.get("x"), params)
    reach_y = _compute_axis_reach(reach_model.get("y"), params)
    reach_z = _compute_axis_reach(reach_model.get("z"), params)
    footprint_x, footprint_y = estimate_family_footprint(candidate)

    if reach_x < need_x:
        return ReachabilityResult(
            False,
            "insufficient_x_reach",
            reach_x,
            reach_y,
            reach_z,
            footprint_x,
            footprint_y,
            "fast_reject",
            None,
            None,
            None,
            None,
            None,
            "proxy_backed",
        )
    if reach_y < need_y:
        return ReachabilityResult(
            False,
            "insufficient_y_reach",
            reach_x,
            reach_y,
            reach_z,
            footprint_x,
            footprint_y,
            "fast_reject",
            None,
            None,
            None,
            None,
            None,
            "proxy_backed",
        )
    if reach_z < need_z:
        return ReachabilityResult(
            False,
            "insufficient_z_reach",
            reach_x,
            reach_y,
            reach_z,
            footprint_x,
            footprint_y,
            "fast_reject",
            None,
            None,
            None,
            None,
            None,
            "proxy_backed",
        )

    footprint_limit_x, footprint_limit_y = task_model["footprint_limit_m"]
    if footprint_x > float(footprint_limit_x) * 1.18 or footprint_y > float(footprint_limit_y) * 1.18:
        return ReachabilityResult(
            False,
            "footprint_exceeds_limit",
            reach_x,
            reach_y,
            reach_z,
            footprint_x,
            footprint_y,
            "fast_reject",
            None,
            None,
            None,
            None,
            None,
            "proxy_backed",
        )

    packaging_issue = packaging_reason(
        candidate=candidate,
        task_model=task_model,
        reach_x=reach_x,
        reach_y=reach_y,
        reach_z=reach_z,
        footprint_x=footprint_x,
        footprint_y=footprint_y,
    )
    if packaging_issue:
        return ReachabilityResult(
            False,
            packaging_issue,
            reach_x,
            reach_y,
            reach_z,
            footprint_x,
            footprint_y,
            "fast_reject",
            None,
            None,
            None,
            None,
            None,
            "proxy_backed",
        )

    second_stage_needed = _needs_second_stage(
        task_model=task_model,
        reach_x=reach_x,
        reach_y=reach_y,
        reach_z=reach_z,
        footprint_x=footprint_x,
        footprint_y=footprint_y,
    )
    if second_stage_needed:
        assessment = workspace_envelope_assessment(
            candidate=candidate,
            task_model=task_model,
            reach_x=reach_x,
            reach_y=reach_y,
            reach_z=reach_z,
            footprint_x=footprint_x,
            footprint_y=footprint_y,
        )
        reject_reason = str(assessment.get("reject_reason", "") or "")
        envelope_score = float(assessment.get("envelope_score", 0.0))
        source_access_ratio = _optional_float(assessment.get("source_access_ratio"))
        destination_access_ratio = _optional_float(assessment.get("destination_access_ratio"))
        corridor_overlap_ratio = _optional_float(assessment.get("corridor_overlap_ratio"))
        packaging_loss_ratio = _optional_float(assessment.get("packaging_loss_ratio"))
        if reject_reason:
            return ReachabilityResult(
                False,
                reject_reason,
                reach_x,
                reach_y,
                reach_z,
                footprint_x,
                footprint_y,
                "second_stage_reject",
                envelope_score,
                source_access_ratio,
                destination_access_ratio,
                corridor_overlap_ratio,
                packaging_loss_ratio,
                "proxy_backed",
            )
        return ReachabilityResult(
            True,
            "ok",
            reach_x,
            reach_y,
            reach_z,
            footprint_x,
            footprint_y,
            "second_stage_pass",
            envelope_score,
            source_access_ratio,
            destination_access_ratio,
            corridor_overlap_ratio,
            packaging_loss_ratio,
            "proxy_backed",
        )

    return ReachabilityResult(
        True,
        "ok",
        reach_x,
        reach_y,
        reach_z,
        footprint_x,
        footprint_y,
        "fast_pass",
        None,
        None,
        None,
        None,
        None,
        "proxy_backed",
    )


@dataclass(frozen=True)
class NativeTaskAggregate:
    source_access_ratio: float
    destination_access_ratio: float
    corridor_overlap_ratio: float
    task_feasible_fraction: float
    envelope_score: float


def _native_task_precheck(candidate: dict[str, Any], task_model: dict[str, Any]) -> ReachabilityResult | None:
    """Run the Stage 6 native task-conditioned reachability pass.

    This path is intentionally lightweight. It samples a small deterministic
    grid of literal pick/place points, evaluates access against runtime-backed
    actuator bounds, and preserves the existing ReachabilityResult contract so
    the rest of the benchmark stack does not need to change shape.
    """

    if not isinstance(candidate.get("machine_genotype"), dict):
        return None

    try:
        runtime = instantiate_candidate_machine_runtime(candidate)
    except ValueError:
        # If a genotype-backed candidate cannot be instantiated into the Phase 5
        # runtime contract, fall back to the older geometry screen rather than
        # crashing the benchmark precheck.
        return None

    settings = native_feasibility_settings(task_model)
    tasks = sample_feasibility_tasks(task_model, runtime.workspace)
    if not tasks:
        return None

    reach_x, reach_y, reach_z = _runtime_reach_spans(runtime)
    footprint_x, footprint_y = _runtime_machine_footprint(runtime, candidate)
    aggregate = _evaluate_native_task_feasibility(
        machine=runtime,
        tasks=tasks,
        settings=settings,
        task_model=task_model,
    )
    return _native_task_result(
        aggregate=aggregate,
        candidate=candidate,
        task_model=task_model,
        reach_x=reach_x,
        reach_y=reach_y,
        reach_z=reach_z,
        footprint_x=footprint_x,
        footprint_y=footprint_y,
        settings=settings,
    )


def _evaluate_native_task_feasibility(
    *,
    machine: MachineRuntime,
    tasks: tuple[TaskInstance, ...],
    settings: dict[str, float | int],
    task_model: dict[str, Any],
) -> NativeTaskAggregate:
    """Aggregate cheap task-conditioned feasibility over a deterministic task set.

    The evaluator is deliberately conservative about hand-off feasibility:
    a task only counts as feasible if the pick set and place set share an
    actuator or are connected by the declared machine overlap graph.
    """

    source_hits = 0
    destination_hits = 0
    corridor_hits = 0
    task_hits = 0

    for task in tasks:
        constraints = build_simulation_constraints(machine, task, task_model)
        pick_actuators = {
            actuator.actuator_id
            for actuator in machine.actuators
            if _runtime_actuator_can_access_point(actuator, task.pick_point, settings)
            and point_clear_of_scene(
                task.pick_point,
                constraints,
                extra_radius_m=0.5 * float(actuator.geometry.morphology.base_radius_m),
            )
        }
        place_actuators = {
            actuator.actuator_id
            for actuator in machine.actuators
            if _runtime_actuator_can_access_point(actuator, task.place_point, settings)
            and point_clear_of_scene(
                task.place_point,
                constraints,
                extra_radius_m=0.5 * float(actuator.geometry.morphology.base_radius_m),
            )
        }

        if pick_actuators:
            source_hits += 1
        if place_actuators:
            destination_hits += 1

        corridor_ok = _runtime_machine_can_support_transfer(machine, task, settings)
        corridor_ok = corridor_ok and _runtime_scene_can_support_transfer(
            machine=machine,
            task=task,
            constraints=constraints,
        )
        if corridor_ok:
            corridor_hits += 1

        if pick_actuators and place_actuators and corridor_ok and _runtime_transfer_path_exists(
            machine,
            pick_actuators,
            place_actuators,
        ):
            task_hits += 1

    task_count = max(1, len(tasks))
    source_ratio = source_hits / task_count
    destination_ratio = destination_hits / task_count
    corridor_ratio = corridor_hits / task_count
    task_ratio = task_hits / task_count
    envelope_score = (
        0.3 * source_ratio
        + 0.3 * destination_ratio
        + 0.2 * corridor_ratio
        + 0.2 * task_ratio
    )
    return NativeTaskAggregate(
        source_access_ratio=round(source_ratio, 6),
        destination_access_ratio=round(destination_ratio, 6),
        corridor_overlap_ratio=round(corridor_ratio, 6),
        task_feasible_fraction=round(task_ratio, 6),
        envelope_score=round(envelope_score, 6),
    )


def _native_task_result(
    *,
    aggregate: NativeTaskAggregate,
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    reach_x: float,
    reach_y: float,
    reach_z: float,
    footprint_x: float,
    footprint_y: float,
    settings: dict[str, float | int],
) -> ReachabilityResult:
    """Translate Stage 6 native diagnostics into the stable benchmark result."""

    pick_x, pick_y, pick_z = task_model["pick_region_m"]
    place_x, place_y, place_z = task_model["place_region_m"]
    need_x = max(float(pick_x), float(place_x))
    need_y = max(float(pick_y), float(place_y))
    need_z = max(float(pick_z), float(place_z))

    packaging_loss_ratio = max(
        0.0,
        1.0 - min(1.0, (need_x * need_y) / max(0.1, footprint_x * footprint_y)),
    )
    if reach_x < need_x:
        return _native_reject(
            reason="insufficient_x_reach",
            aggregate=aggregate,
            reach_x=reach_x,
            reach_y=reach_y,
            reach_z=reach_z,
            footprint_x=footprint_x,
            footprint_y=footprint_y,
            packaging_loss_ratio=packaging_loss_ratio,
        )
    if reach_y < need_y:
        return _native_reject(
            reason="insufficient_y_reach",
            aggregate=aggregate,
            reach_x=reach_x,
            reach_y=reach_y,
            reach_z=reach_z,
            footprint_x=footprint_x,
            footprint_y=footprint_y,
            packaging_loss_ratio=packaging_loss_ratio,
        )
    if reach_z < need_z:
        return _native_reject(
            reason="insufficient_z_reach",
            aggregate=aggregate,
            reach_x=reach_x,
            reach_y=reach_y,
            reach_z=reach_z,
            footprint_x=footprint_x,
            footprint_y=footprint_y,
            packaging_loss_ratio=packaging_loss_ratio,
        )

    runtime = instantiate_candidate_machine_runtime(candidate)
    if not machine_fits_workspace(runtime, margin_m=float(settings["clearance_margin_m"])):
        return _native_reject(
            reason="workspace_bounds_shortfall",
            aggregate=aggregate,
            reach_x=reach_x,
            reach_y=reach_y,
            reach_z=reach_z,
            footprint_x=footprint_x,
            footprint_y=footprint_y,
            packaging_loss_ratio=packaging_loss_ratio,
        )
    if aggregate.source_access_ratio < float(settings["min_source_access_fraction"]):
        return _native_reject(
            reason="insufficient_source_access",
            aggregate=aggregate,
            reach_x=reach_x,
            reach_y=reach_y,
            reach_z=reach_z,
            footprint_x=footprint_x,
            footprint_y=footprint_y,
            packaging_loss_ratio=packaging_loss_ratio,
        )
    if aggregate.destination_access_ratio < float(settings["min_destination_access_fraction"]):
        return _native_reject(
            reason="insufficient_destination_access",
            aggregate=aggregate,
            reach_x=reach_x,
            reach_y=reach_y,
            reach_z=reach_z,
            footprint_x=footprint_x,
            footprint_y=footprint_y,
            packaging_loss_ratio=packaging_loss_ratio,
        )
    if aggregate.task_feasible_fraction < float(settings["min_task_feasible_fraction"]):
        return _native_reject(
            reason="insufficient_task_feasibility",
            aggregate=aggregate,
            reach_x=reach_x,
            reach_y=reach_y,
            reach_z=reach_z,
            footprint_x=footprint_x,
            footprint_y=footprint_y,
            packaging_loss_ratio=packaging_loss_ratio,
        )

    return ReachabilityResult(
        True,
        "ok",
        round(reach_x, 6),
        round(reach_y, 6),
        round(reach_z, 6),
        round(footprint_x, 6),
        round(footprint_y, 6),
        "task_native_pass",
        aggregate.envelope_score,
        aggregate.source_access_ratio,
        aggregate.destination_access_ratio,
        aggregate.corridor_overlap_ratio,
        round(packaging_loss_ratio, 6),
        "task_native",
    )


def _native_reject(
    *,
    reason: str,
    aggregate: NativeTaskAggregate,
    reach_x: float,
    reach_y: float,
    reach_z: float,
    footprint_x: float,
    footprint_y: float,
    packaging_loss_ratio: float,
) -> ReachabilityResult:
    return ReachabilityResult(
        False,
        reason,
        round(reach_x, 6),
        round(reach_y, 6),
        round(reach_z, 6),
        round(footprint_x, 6),
        round(footprint_y, 6),
        "task_native_reject",
        aggregate.envelope_score,
        aggregate.source_access_ratio,
        aggregate.destination_access_ratio,
        aggregate.corridor_overlap_ratio,
        round(packaging_loss_ratio, 6),
        "task_native",
    )


def _geometry_backed_precheck(candidate: dict[str, Any], task_model: dict[str, Any]) -> ReachabilityResult | None:
    geometry = candidate.get("machine_geometry")
    if not isinstance(geometry, dict):
        return None

    workspace_bounds = geometry.get("workspace_bounds", {})
    literal_footprint = geometry.get("literal_footprint", {})
    actuator_bounds = _geometry_actuator_bounds(geometry)
    if not actuator_bounds:
        return None

    pick_x, pick_y, pick_z = task_model["pick_region_m"]
    place_x, place_y, place_z = task_model["place_region_m"]
    need_x = max(float(pick_x), float(place_x))
    need_y = max(float(pick_y), float(place_y))
    need_z = max(float(pick_z), float(place_z))

    x_min = min(bound["x_min"] for bound in actuator_bounds)
    x_max = max(bound["x_max"] for bound in actuator_bounds)
    y_min = min(bound["y_min"] for bound in actuator_bounds)
    y_max = max(bound["y_max"] for bound in actuator_bounds)
    z_min = min(bound["z_min"] for bound in actuator_bounds)
    z_max = max(bound["z_max"] for bound in actuator_bounds)

    reach_x = min(float(literal_footprint.get("x_m", x_max - x_min)), x_max - x_min)
    reach_y = min(float(literal_footprint.get("y_m", y_max - y_min)), y_max - y_min)
    reach_z = min(float(literal_footprint.get("z_m", z_max - z_min)), z_max - z_min)
    footprint_x, footprint_y = _geometry_machine_footprint(candidate, geometry)

    source_regions = geometry.get("source_regions", [])
    destination_regions = geometry.get("destination_regions", [])
    source_access_ratio = _region_access_ratio(source_regions, actuator_bounds)
    destination_access_ratio = _region_access_ratio(destination_regions, actuator_bounds)
    corridor_overlap_ratio = _corridor_overlap_ratio(
        source_regions=source_regions,
        destination_regions=destination_regions,
        reach_x=reach_x,
        reach_y=reach_y,
    )
    packaging_loss_ratio = max(
        0.0,
        1.0 - min(1.0, (need_x * need_y) / max(0.1, footprint_x * footprint_y)),
    )

    if source_access_ratio < 1.0:
        return ReachabilityResult(
            False,
            "insufficient_source_access",
            reach_x,
            reach_y,
            reach_z,
            footprint_x,
            footprint_y,
            "fast_reject",
            None,
            source_access_ratio,
            destination_access_ratio,
            corridor_overlap_ratio,
            packaging_loss_ratio,
            "geometry_backed",
        )
    if destination_access_ratio < 1.0:
        return ReachabilityResult(
            False,
            "insufficient_destination_access",
            reach_x,
            reach_y,
            reach_z,
            footprint_x,
            footprint_y,
            "fast_reject",
            None,
            source_access_ratio,
            destination_access_ratio,
            corridor_overlap_ratio,
            packaging_loss_ratio,
            "geometry_backed",
        )
    if reach_x < need_x:
        return ReachabilityResult(
            False,
            "insufficient_x_reach",
            reach_x,
            reach_y,
            reach_z,
            footprint_x,
            footprint_y,
            "fast_reject",
            None,
            source_access_ratio,
            destination_access_ratio,
            corridor_overlap_ratio,
            packaging_loss_ratio,
            "geometry_backed",
        )
    if reach_y < need_y:
        return ReachabilityResult(
            False,
            "insufficient_y_reach",
            reach_x,
            reach_y,
            reach_z,
            footprint_x,
            footprint_y,
            "fast_reject",
            None,
            source_access_ratio,
            destination_access_ratio,
            corridor_overlap_ratio,
            packaging_loss_ratio,
            "geometry_backed",
        )
    if reach_z < need_z:
        return ReachabilityResult(
            False,
            "insufficient_z_reach",
            reach_x,
            reach_y,
            reach_z,
            footprint_x,
            footprint_y,
            "fast_reject",
            None,
            source_access_ratio,
            destination_access_ratio,
            corridor_overlap_ratio,
            packaging_loss_ratio,
            "geometry_backed",
        )

    footprint_limit_x, footprint_limit_y = task_model["footprint_limit_m"]
    if footprint_x > float(footprint_limit_x) * 1.18 or footprint_y > float(footprint_limit_y) * 1.18:
        return ReachabilityResult(
            False,
            "footprint_exceeds_limit",
            reach_x,
            reach_y,
            reach_z,
            footprint_x,
            footprint_y,
            "fast_reject",
            None,
            source_access_ratio,
            destination_access_ratio,
            corridor_overlap_ratio,
            packaging_loss_ratio,
            "geometry_backed",
        )

    second_stage_needed = _needs_second_stage(
        task_model=task_model,
        reach_x=reach_x,
        reach_y=reach_y,
        reach_z=reach_z,
        footprint_x=footprint_x,
        footprint_y=footprint_y,
    )
    if second_stage_needed:
        envelope_score = round(
            0.3 * source_access_ratio
            + 0.3 * destination_access_ratio
            + 0.2 * corridor_overlap_ratio
            + 0.1 * min(1.2, reach_x / max(0.1, need_x))
            + 0.1 * min(1.2, reach_y / max(0.1, need_y)),
            6,
        )
        reject_reason = ""
        if envelope_score < 0.94:
            reject_reason = "geometry_workspace_shortfall"
        if reject_reason:
            return ReachabilityResult(
                False,
                reject_reason,
                reach_x,
                reach_y,
                reach_z,
                footprint_x,
                footprint_y,
                "second_stage_reject",
                envelope_score,
                source_access_ratio,
                destination_access_ratio,
                corridor_overlap_ratio,
                packaging_loss_ratio,
                "geometry_backed",
            )
        return ReachabilityResult(
            True,
            "ok",
            reach_x,
            reach_y,
            reach_z,
            footprint_x,
            footprint_y,
            "second_stage_pass",
            envelope_score,
            source_access_ratio,
            destination_access_ratio,
            corridor_overlap_ratio,
            packaging_loss_ratio,
            "geometry_backed",
        )

    return ReachabilityResult(
        True,
        "ok",
        reach_x,
        reach_y,
        reach_z,
        footprint_x,
        footprint_y,
        "fast_pass",
        None,
        source_access_ratio,
        destination_access_ratio,
        corridor_overlap_ratio,
        packaging_loss_ratio,
        "geometry_backed",
    )


def _optional_float(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)


def _runtime_reach_spans(machine: MachineRuntime) -> tuple[float, float, float]:
    bounds = [_runtime_actuator_bounds(actuator, machine.workspace) for actuator in machine.actuators]
    if not bounds:
        return (0.0, 0.0, 0.0)
    return (
        max(bound["x_max"] for bound in bounds) - min(bound["x_min"] for bound in bounds),
        max(bound["y_max"] for bound in bounds) - min(bound["y_min"] for bound in bounds),
        max(bound["z_max"] for bound in bounds) - min(bound["z_min"] for bound in bounds),
    )


def _runtime_machine_footprint(machine: MachineRuntime, candidate: dict[str, Any]) -> tuple[float, float]:
    # Workspace span describes the operational lane envelope, not necessarily
    # the installed machine footprint. For Stage 6 we preserve literal geometry
    # for access checks but clamp footprint to the smaller of geometry-derived
    # and legacy support-structure estimates so long-lane gantries are not
    # rejected solely because their reachable envelope spans the aisle.
    geometry = candidate.get("machine_geometry")
    proxy_footprint = estimate_family_footprint(candidate)
    if isinstance(geometry, dict):
        literal_footprint = _geometry_machine_footprint(candidate, geometry)
        return (
            round(min(literal_footprint[0], proxy_footprint[0]), 6),
            round(min(literal_footprint[1], proxy_footprint[1]), 6),
        )

    span = machine.workspace.span_m
    rail_spans = [_runtime_rail_span_x(actuator) for actuator in machine.actuators]
    literal = (round(max(rail_spans) + 0.08, 6), round(span[1], 6)) if any(span_x > 0.0 for span_x in rail_spans) else (round(span[0], 6), round(span[1], 6))
    return (
        round(min(literal[0], proxy_footprint[0]), 6),
        round(min(literal[1], proxy_footprint[1]), 6),
    )


def _runtime_actuator_can_access_point(
    actuator: ActuatorRuntime,
    point: tuple[float, float, float],
    settings: dict[str, float | int],
) -> bool:
    bounds = _runtime_actuator_bounds(actuator, None)
    pickup = actuator.metadata.get("end_effector", {}).get("pickup_envelope", {})
    pickup_radius = float(pickup.get("radius", pickup.get("radius_m", pickup.get("z_depth", 0.0)) or 0.0))
    margin = float(settings["clearance_margin_m"]) + pickup_radius
    return _point_within_bounds(list(point), margin, bounds)


def _runtime_machine_can_support_transfer(
    machine: MachineRuntime,
    task: TaskInstance,
    settings: dict[str, float | int],
) -> bool:
    reach_x, reach_y, reach_z = _runtime_reach_spans(machine)
    corridor_margin = float(settings["corridor_margin_m"])
    transfer_x = abs(float(task.place_point[0]) - float(task.pick_point[0]))
    transfer_y = abs(float(task.place_point[1]) - float(task.pick_point[1]))
    transfer_z = abs(float(task.place_point[2]) - float(task.pick_point[2]))
    return (
        transfer_x <= reach_x + corridor_margin
        and transfer_y <= reach_y + corridor_margin
        and transfer_z <= reach_z + corridor_margin
    )


def _runtime_scene_can_support_transfer(
    *,
    machine: MachineRuntime,
    task: TaskInstance,
    constraints: Any,
) -> bool:
    primary = machine.primary_actuator()
    carrier_radius = 0.5 * float(primary.geometry.morphology.base_radius_m)
    top_z = float(machine.workspace.bounds_max[2])
    pick = task.pick_point
    place = task.place_point
    high_clearance_z = min(
        top_z - 0.02,
        max(float(pick[2]), float(place[2])) + max(0.12, float(task.object_diameter_m)),
    )
    shell_y = machine.workspace.bounds_max[1] - max(0.06, float(constraints.clearance_margin_m))
    arc_mid_y = 0.5 * (float(pick[1]) + float(place[1])) + 0.2 * (
        float(machine.workspace.bounds_max[1]) - float(machine.workspace.bounds_min[1])
    )
    candidate_paths = (
        (pick, place),
        (pick, (float(pick[0]), float(pick[1]), high_clearance_z), (float(place[0]), float(place[1]), high_clearance_z), place),
        (pick, (float(pick[0]), shell_y, high_clearance_z), (float(place[0]), shell_y, high_clearance_z), place),
        (pick, (0.5 * (float(pick[0]) + float(place[0])), arc_mid_y, high_clearance_z), place),
    )
    return any(
        polyline_scene_clearance_margin(path, constraints, extra_radius_m=carrier_radius) >= 0.0
        for path in candidate_paths
    )


def _runtime_transfer_path_exists(
    machine: MachineRuntime,
    pick_actuators: set[str],
    place_actuators: set[str],
) -> bool:
    if pick_actuators & place_actuators:
        return True
    if machine.coordination_mode != "shared_zone":
        return False
    overlap_edges = {
        (left, right)
        for left, right in machine.overlap_graph
    }
    for left in pick_actuators:
        for right in place_actuators:
            if (left, right) in overlap_edges or (right, left) in overlap_edges:
                return True
    return False


def _runtime_actuator_bounds(
    actuator: ActuatorRuntime,
    workspace: WorkspaceState | None,
) -> dict[str, float]:
    anchor_params = actuator.metadata.get("anchor_params", {})
    morphology_params = actuator.metadata.get("morphology_params", {})
    fallback = {
        "x_min": float(workspace.bounds_min[0]) if workspace else 0.0,
        "x_max": float(workspace.bounds_max[0]) if workspace else max(0.1, actuator.geometry.morphology.spine_length_m),
        "y_min": float(workspace.bounds_min[1]) if workspace else -actuator.geometry.morphology.spine_length_m,
        "y_max": float(workspace.bounds_max[1]) if workspace else actuator.geometry.morphology.spine_length_m,
        "z_min": float(workspace.bounds_min[2]) if workspace else 0.0,
        "z_max": float(workspace.bounds_max[2]) if workspace else actuator.geometry.morphology.spine_length_m,
    }
    lightweight = {
        "anchor_type": actuator.anchor_type,
        "morphology_family": actuator.geometry.morphology_family,
        "reach_length_m": float(actuator.geometry.morphology.spine_length_m),
        "travel_x_m": _optional_float(morphology_params.get("travel_x_m")),
        "travel_y_m": _optional_float(morphology_params.get("travel_y_m")),
        "travel_z_m": _optional_float(
            morphology_params.get("travel_z_m", morphology_params.get("z_lift_m"))
        ),
        "stroke_angle_deg": _optional_float(morphology_params.get("stroke_angle_deg")),
        "mount_pt": _metadata_vector3(anchor_params.get("mount_pt")),
        "start_pt": _metadata_vector3(anchor_params.get("start_pt")),
        "end_pt": _metadata_vector3(anchor_params.get("end_pt")),
        "anchor_x_m": _optional_float(anchor_params.get("anchor_x_m")),
        "anchor_y_m": _optional_float(anchor_params.get("anchor_y_m")),
        "rail_travel_x_m": _optional_float(anchor_params.get("rail_travel_x_m")),
    }
    return _single_actuator_bounds(lightweight, fallback)


def _runtime_rail_span_x(actuator: ActuatorRuntime) -> float:
    anchor_params = actuator.metadata.get("anchor_params", {})
    return _rail_span_x(
        {
            "start_pt": _metadata_vector3(anchor_params.get("start_pt")),
            "end_pt": _metadata_vector3(anchor_params.get("end_pt")),
            "rail_travel_x_m": _optional_float(anchor_params.get("rail_travel_x_m")),
        }
    )


def _metadata_vector3(value: Any) -> list[float] | None:
    if isinstance(value, list) and len(value) == 3:
        return [float(value[0]), float(value[1]), float(value[2])]
    return None


def _compute_axis_reach(axis_cfg: dict[str, Any] | None, params: dict[str, Any]) -> float:
    if not axis_cfg:
        return 0.0
    mode = axis_cfg.get("mode")
    if mode == "direct_parameter":
        return float(params.get(axis_cfg["parameter"], 0.0))
    if mode == "scaled_parameter":
        base = float(params.get(axis_cfg["parameter"], 0.0))
        return base * float(axis_cfg.get("scale", 1.0))
    if mode == "parameter_sum":
        return float(sum(float(params.get(name, 0.0)) for name in axis_cfg.get("parameters", [])))
    return 0.0


def _needs_second_stage(
    task_model: dict[str, Any],
    reach_x: float,
    reach_y: float,
    reach_z: float,
    footprint_x: float,
    footprint_y: float,
) -> bool:
    need_x = max(float(task_model["pick_region_m"][0]), float(task_model["place_region_m"][0]))
    need_y = max(float(task_model["pick_region_m"][1]), float(task_model["place_region_m"][1]))
    need_z = max(float(task_model["pick_region_m"][2]), float(task_model["place_region_m"][2]))
    limit_x = float(task_model["footprint_limit_m"][0])
    limit_y = float(task_model["footprint_limit_m"][1])
    min_margin = min(reach_x - need_x, reach_y - need_y, reach_z - need_z)
    footprint_ratio = max(footprint_x / max(0.1, limit_x), footprint_y / max(0.1, limit_y))
    return min_margin < 0.18 or footprint_ratio > 0.98


def _geometry_actuator_bounds(geometry: dict[str, Any]) -> list[dict[str, float]]:
    workspace = geometry.get("workspace_bounds", {})
    fallback = {
        "x_min": float(workspace.get("x_min", 0.0)),
        "x_max": float(workspace.get("x_max", 0.0)),
        "y_min": float(workspace.get("y_min", 0.0)),
        "y_max": float(workspace.get("y_max", 0.0)),
        "z_min": float(workspace.get("z_min", 0.0)),
        "z_max": float(workspace.get("z_max", 0.0)),
    }
    bounds: list[dict[str, float]] = []
    for actuator in geometry.get("actuators", []):
        bounds.append(_single_actuator_bounds(actuator, fallback))
    return bounds


def _single_actuator_bounds(actuator: dict[str, Any], fallback: dict[str, float]) -> dict[str, float]:
    anchor_type = str(actuator.get("anchor_type", ""))
    morphology_family = str(actuator.get("morphology_family", ""))
    reach_length = max(0.0, float(actuator.get("reach_length_m") or 0.0))
    travel_x = max(0.0, float(actuator.get("travel_x_m") or 0.0))
    travel_y = max(0.0, float(actuator.get("travel_y_m") or 0.0))
    travel_z = max(0.0, float(actuator.get("travel_z_m") or 0.0))
    stroke_angle = float(actuator.get("stroke_angle_deg") or 180.0)
    lateral_reach = max(travel_y, reach_length * math.sin(math.radians(max(30.0, stroke_angle) / 2.0)))
    vertical_reach = max(travel_z, reach_length * 0.35, 0.2)

    if anchor_type == "fixed_point":
        mount = actuator.get("mount_pt") or [0.0, 0.0, 0.0]
        center_x, center_y, center_z = float(mount[0]), float(mount[1]), float(mount[2])
        return {
            "x_min": center_x - reach_length,
            "x_max": center_x + reach_length,
            "y_min": center_y - lateral_reach,
            "y_max": center_y + lateral_reach,
            "z_min": max(0.0, center_z - vertical_reach),
            "z_max": center_z + vertical_reach,
        }

    start = actuator.get("start_pt")
    end = actuator.get("end_pt")
    if start and end:
        x_min = min(float(start[0]), float(end[0]))
        x_max = max(float(start[0]), float(end[0]))
        y_center = 0.5 * (float(start[1]) + float(end[1]))
        z_center = 0.5 * (float(start[2]) + float(end[2]))
        z_lower_reach = max(vertical_reach, reach_length) if morphology_family == "telescoping" else vertical_reach
        return {
            "x_min": x_min - reach_length,
            "x_max": x_max + max(reach_length, travel_x),
            "y_min": y_center - max(lateral_reach, 0.5 * abs(float(end[1]) - float(start[1]))),
            "y_max": y_center + max(lateral_reach, 0.5 * abs(float(end[1]) - float(start[1]))),
            "z_min": max(0.0, z_center - z_lower_reach),
            "z_max": z_center + vertical_reach,
        }

    anchor_x = float(actuator.get("anchor_x_m") or 0.0)
    anchor_y = float(actuator.get("anchor_y_m") or 0.0)
    rail_travel = max(travel_x, float(actuator.get("rail_travel_x_m") or 0.0))
    if rail_travel <= 0.0:
        rail_travel = max(0.1, fallback["x_max"] - fallback["x_min"])
    return {
        "x_min": min(fallback["x_min"], anchor_x) - reach_length * 0.15,
        "x_max": max(fallback["x_min"] + rail_travel, anchor_x + rail_travel) + reach_length * 0.15,
        "y_min": anchor_y - max(lateral_reach, fallback["y_max"] - fallback["y_min"]),
        "y_max": anchor_y + max(lateral_reach, fallback["y_max"] - fallback["y_min"]),
        "z_min": max(0.0, fallback["z_min"]),
        "z_max": max(fallback["z_max"], vertical_reach),
    }


def _geometry_machine_footprint(candidate: dict[str, Any], geometry: dict[str, Any]) -> tuple[float, float]:
    family = str(candidate.get("family", ""))
    actuators = geometry.get("actuators", [])
    literal = geometry.get("literal_footprint", {})
    if family == "rod_link_grabber_array":
        if actuators and all(str(actuator.get("anchor_type", "")) == "fixed_point" for actuator in actuators):
            mount_ys = [
                float(actuator["mount_pt"][1])
                for actuator in actuators
                if actuator.get("mount_pt") is not None
            ]
            lateral_spread = (max(mount_ys) - min(mount_ys)) if len(mount_ys) >= 2 else 0.0
            footprint_x = 0.18 + 0.12 * len(actuators)
            footprint_y = 0.2 + lateral_spread
            return (round(footprint_x, 6), round(footprint_y, 6))
        rail_spans = [
            _rail_span_x(actuator)
            for actuator in actuators
            if str(actuator.get("anchor_type", "")) == "linear_rail"
        ]
        if rail_spans:
            return (
                round(max(rail_spans) + 0.08, 6),
                round(min(float(literal.get("y_m", 0.4)), 1.1), 6),
            )
    rail_spans = [
        _rail_span_x(actuator)
        for actuator in actuators
        if str(actuator.get("anchor_type", "")) == "linear_rail"
    ]
    if rail_spans:
        return (
            round(max(rail_spans) + 0.08, 6),
            round(float(literal.get("y_m", 0.0)), 6),
        )
    return (
        round(float(literal.get("x_m", 0.0)), 6),
        round(float(literal.get("y_m", 0.0)), 6),
    )


def _region_access_ratio(regions: list[dict[str, Any]], actuator_bounds: list[dict[str, float]]) -> float:
    if not regions:
        return 1.0
    reachable = 0
    for region in regions:
        center = region.get("center", [0.0, 0.0, 0.0])
        radius = float(region.get("radius_m", 0.0))
        if any(_point_within_bounds(center, radius, bounds) for bounds in actuator_bounds):
            reachable += 1
    return round(reachable / max(1, len(regions)), 6)


def _point_within_bounds(center: list[float], radius: float, bounds: dict[str, float]) -> bool:
    x, y, z = float(center[0]), float(center[1]), float(center[2])
    return (
        x >= bounds["x_min"] - radius
        and x <= bounds["x_max"] + radius
        and y >= bounds["y_min"] - radius
        and y <= bounds["y_max"] + radius
        and z >= bounds["z_min"] - radius
        and z <= bounds["z_max"] + radius
    )


def _corridor_overlap_ratio(
    *,
    source_regions: list[dict[str, Any]],
    destination_regions: list[dict[str, Any]],
    reach_x: float,
    reach_y: float,
) -> float:
    if not source_regions or not destination_regions:
        return 1.0
    source = source_regions[0]["center"]
    destination = destination_regions[0]["center"]
    transfer_need = max(0.25, abs(float(source[0]) - float(destination[0])))
    return round(
        min(1.3, (reach_x + 0.5 * reach_y) / max(0.1, abs(float(source[0])) + abs(float(destination[0])) + transfer_need)),
        6,
    )


def _rail_span_x(actuator: dict[str, Any]) -> float:
    start = actuator.get("start_pt")
    end = actuator.get("end_pt")
    if start and end:
        return abs(float(end[0]) - float(start[0]))
    rail_travel = actuator.get("rail_travel_x_m")
    if rail_travel is not None:
        return float(rail_travel)
    return 0.0
