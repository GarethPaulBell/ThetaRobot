from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
from typing import Any

from .geometry import (
    AnchorState as GeometryAnchorState,
    ActuatorMorphology as GeometryActuatorMorphology,
    ActuatorState as GeometryActuatorState,
    generate_swept_volume,
)
from .runtime_types import ActuatorRuntime, TaskInstance, task_instance_to_mapping


MOTION_ARCHETYPES = (
    "direct_corridor",
    "vertical_first",
    "safe_shell",
    "arc_detour",
    "brake_and_yield",
)
WORKSPACE_ZONES = (
    "source_local",
    "destination_local",
    "shared_corridor",
    "high_clearance",
    "safe_shell",
    "congested_release_band",
)


@dataclass(frozen=True)
class MotionArchetypeCandidate:
    archetype: str
    travel_time_est: float
    clearance_margin: float
    conflict_exposure: float
    shared_volume_exposure: float
    local_zone_exposure: float
    reentry_cost: float
    blocked_release_risk: float
    packaging_violation_risk: float
    admissible: bool
    path_length_m: float
    energy_proxy: float
    lateral_path_m: float
    vertical_path_m: float
    calibration_factor: float
    phase_profile: tuple[float, float, float]
    waypoints: tuple[tuple[float, float, float], ...]
    zone_exposure_map: dict[str, float]
    workspace_zones: dict[str, float]


@dataclass(frozen=True)
class MotionPlanBundle:
    selected: MotionArchetypeCandidate | None
    candidates: tuple[MotionArchetypeCandidate, ...]
    enabled_archetypes: tuple[str, ...]
    workspace_zones: dict[str, float]


@dataclass(frozen=True)
class MotionActuatorGeometry:
    morphology: GeometryActuatorMorphology
    state: GeometryActuatorState

    def swept_volume(self):
        return generate_swept_volume(self.morphology, self.state)


def build_motion_actuator_geometry(
    candidate: dict[str, Any] | ActuatorRuntime,
    *,
    anchor_position: tuple[float, float, float] = (0.0, 0.0, 0.0),
    anchor_velocity: tuple[float, float, float] = (0.0, 0.0, 0.0),
    normal_force: tuple[float, float, float] = (0.0, 0.0, -100.0),
    traction_mu: float = 0.5,
    timestamp_s: float = 0.0,
) -> MotionActuatorGeometry:
    if isinstance(candidate, ActuatorRuntime):
        return MotionActuatorGeometry(
            morphology=candidate.geometry.morphology,
            state=candidate.state.to_geometry_state(),
        )
    params = candidate.get("parameters", {})
    family = str(candidate.get("family", ""))
    mover_count = max(1, int(candidate.get("mover_count", 1)))
    morphology_family, spine_length_m, base_radius_m, tip_radius_m, link_lengths_m, dynamic_limits = _candidate_morphology_terms(
        family,
        params,
        mover_count,
    )
    morphology = GeometryActuatorMorphology(
        family=morphology_family,
        spine_length_m=spine_length_m,
        base_radius_m=base_radius_m,
        tip_radius_m=tip_radius_m,
        link_lengths_m=link_lengths_m,
        dynamic_limits=dynamic_limits,
        mass_kg=float(dynamic_limits.get("mass_kg", 1.0)),
    )
    anchor = GeometryAnchorState(
        position=tuple(float(value) for value in anchor_position),
        velocity=tuple(float(value) for value in anchor_velocity),
        normal_force=tuple(float(value) for value in normal_force),
        traction_mu=float(traction_mu),
        max_deceleration_m_per_s2=float(dynamic_limits.get("max_deceleration_m_per_s2", 4.0)),
        control_latency_s=float(dynamic_limits.get("control_latency_s", 0.0)),
    )
    state = GeometryActuatorState(
        q=_candidate_internal_state(candidate),
        anchor=anchor,
        twist_rad=float(dynamic_limits.get("twist_rad", 0.0)),
        rib_scale=float(dynamic_limits.get("rib_scale", 1.0)),
        timestamp_s=float(timestamp_s),
    )
    return MotionActuatorGeometry(morphology=morphology, state=state)


def motion_archetype_settings(task_model: dict[str, Any]) -> dict[str, Any]:
    cfg = task_model.get("reachable_volume_motion", {})
    if not isinstance(cfg, dict):
        cfg = {}
    raw_enabled = cfg.get("enabled_archetypes", ["direct_corridor"])
    enabled: list[str] = []
    if isinstance(raw_enabled, (list, tuple)):
        for item in raw_enabled:
            name = str(item)
            if name in MOTION_ARCHETYPES and name not in enabled:
                enabled.append(name)
    if not enabled:
        enabled = ["direct_corridor"]
    zonal_cfg = cfg.get("zonal_workspace", {})
    if not isinstance(zonal_cfg, dict):
        zonal_cfg = {}
    return {
        "enabled_archetypes": tuple(enabled),
        "zonal_workspace": {
            zone: zonal_cfg.get(zone, {})
            if isinstance(zonal_cfg.get(zone, {}), dict)
            else {}
            for zone in WORKSPACE_ZONES
        },
    }


def _candidate_morphology_terms(
    family: str,
    params: dict[str, Any],
    mover_count: int,
) -> tuple[str, float, float, float, tuple[float, ...], dict[str, float | bool]]:
    if family == "cartesian_multi_arm":
        travel_x = float(params.get("travel_x_m", 1.0))
        travel_y = float(params.get("travel_y_m", 0.6))
        travel_z = float(params.get("travel_z_m", 0.3))
        grippers = max(1, int(params.get("grippers_per_arm", 1)))
        spacing = float(params.get("arm_spacing_m", 0.25))
        mass_kg = 6.0 + 0.8 * mover_count + 0.25 * grippers
        radius = 0.04 + 0.008 * max(0, grippers - 1)
        return (
            "telescoping",
            max(travel_x, travel_y, travel_z),
            radius,
            max(0.02, 0.8 * radius),
            tuple(),
            {
                "mass_kg": mass_kg,
                "max_deceleration_m_per_s2": max(2.0, 8.0 - 2.0 * max(0.0, 0.2 - spacing)),
                "control_latency_s": 0.02,
                "rib_scale": 1.0,
            },
        )
    if family == "rod_link_grabber_array":
        carriage = float(params.get("carriage_travel_x_m", 1.0))
        rod_length = float(params.get("rod_length_m", 0.5))
        pivot_spacing = float(params.get("pivot_spacing_m", 0.4))
        stroke_angle = float(params.get("stroke_angle_deg", 90.0))
        grippers = max(1, int(params.get("grippers_per_rod", 1)))
        radius = 0.035 + 0.005 * max(0, grippers - 1)
        curvature = math.radians(stroke_angle) / max(0.25, rod_length + carriage)
        return (
            "spine_sweep",
            carriage + rod_length,
            radius,
            max(0.02, 0.75 * radius),
            tuple(),
            {
                "mass_kg": 4.5 + 0.7 * mover_count + 0.4 * rod_length,
                "max_deceleration_m_per_s2": max(1.5, 6.5 - 1.5 * max(0.0, 0.4 - pivot_spacing)),
                "control_latency_s": 0.03,
                "rib_scale": 1.0,
                "twist_rad": 0.0,
                "nominal_curvature_m_inv": curvature,
            },
        )
    span_x = float(params.get("gantry_span_x_m", 1.0))
    span_y = float(params.get("gantry_span_y_m", 0.8))
    z_lift = float(params.get("z_lift_m", 0.3))
    head_count = max(1, int(params.get("head_count", 1)))
    head_spacing = float(params.get("head_spacing_m", 0.18))
    link_lengths = (span_x, 0.5 * span_y, z_lift)
    radius = 0.05 + 0.004 * max(0, head_count - 1)
    return (
        "rigid_serial",
        sum(link_lengths),
        radius,
        max(0.025, 0.7 * radius),
        link_lengths,
        {
            "mass_kg": 8.0 + 0.6 * mover_count + 0.2 * head_count,
            "max_deceleration_m_per_s2": max(1.8, 7.2 - 1.5 * max(0.0, 0.12 - head_spacing)),
            "control_latency_s": 0.025,
            "rib_scale": 1.0,
        },
    )


def _candidate_internal_state(candidate: dict[str, Any]) -> tuple[float, ...]:
    family = str(candidate.get("family", ""))
    params = candidate.get("parameters", {})
    if family == "cartesian_multi_arm":
        return (1.0,)
    if family == "rod_link_grabber_array":
        stroke_angle = float(params.get("stroke_angle_deg", 90.0))
        rod_length = float(params.get("rod_length_m", 0.5))
        carriage = float(params.get("carriage_travel_x_m", 1.0))
        curvature = math.radians(stroke_angle) / max(0.25, rod_length + carriage)
        return (1.0, curvature)
    return (0.0, 0.0, 0.0)


def direct_corridor_only(task_model: dict[str, Any]) -> bool:
    settings = motion_archetype_settings(task_model)
    return settings["enabled_archetypes"] == ("direct_corridor",)


def representative_transfer_task(task_model: dict[str, Any]) -> dict[str, Any]:
    return task_instance_to_mapping(representative_task_instance(task_model))


def representative_task_instance(task_model: dict[str, Any]) -> TaskInstance:
    pick_region = task_model.get("pick_region_m", [0.0, 0.0, 0.0])
    place_region = task_model.get("place_region_m", [0.0, 0.0, 0.0])
    handling = task_model.get("handling_variability", {})
    if not isinstance(handling, dict):
        handling = {}
    return TaskInstance(
        task_id="representative_transfer",
        pick_point=(
            0.5 * float(pick_region[0]),
            0.5 * float(pick_region[1]),
            0.5 * float(pick_region[2]),
        ),
        place_point=(
            0.5 * float(place_region[0]),
            0.5 * float(place_region[1]),
            0.5 * float(place_region[2]),
        ),
        object_mass_kg=0.001 * _range_mean(task_model.get("mass_g", (0.0, 0.0))),
        object_diameter_m=0.001 * _range_mean(task_model.get("diameter_mm", (0.0, 0.0))),
        settle_time_s=_range_mean(handling.get("settle_time_s", (0.0, 0.0))),
        service_jitter_s=0.0,
    )


def evaluate_transfer_motion(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    task: dict[str, Any] | TaskInstance | None = None,
    worker: dict[str, Any] | None = None,
    reachability: Any | None = None,
) -> MotionPlanBundle:
    if isinstance(task, TaskInstance):
        transfer_task = task_instance_to_mapping(task)
    else:
        transfer_task = task or representative_transfer_task(task_model)
    signature = _motion_signature(candidate, task_model, transfer_task, worker, reachability)
    return _evaluate_transfer_motion_from_signature(signature)


@lru_cache(maxsize=65536)
def _evaluate_transfer_motion_from_signature(signature: tuple) -> MotionPlanBundle:
    (
        family,
        mover_count,
        chain_template,
        params_tuple,
        pick_point,
        place_point,
        anchor_point,
        pick_region,
        place_region,
        diameter_mm,
        mass_g,
        settle_time_s,
        service_jitter,
        handling_tuple,
        vmax,
        amax,
        bruising,
        enabled_archetypes,
        zonal_workspace_tuple,
        reachability_signature,
    ) = signature
    params = dict(params_tuple)
    chain = list(chain_template)
    handling = dict(handling_tuple)
    zonal_workspace_cfg = {name: dict(values) for name, values in zonal_workspace_tuple}
    workspace = _build_workspace(
        pick_point=pick_point,
        place_point=place_point,
        anchor_point=anchor_point,
        pick_region=pick_region,
        place_region=place_region,
        diameter_mm=diameter_mm,
        zonal_workspace_cfg=zonal_workspace_cfg,
    )
    if vmax <= 0.0 or amax <= 0.0:
        return MotionPlanBundle(
            selected=None,
            candidates=tuple(),
            enabled_archetypes=enabled_archetypes,
            workspace_zones=workspace,
        )

    family_profile = _family_motion_profile(
        family=family,
        mover_count=mover_count,
        chain_template=chain,
        params=params,
        pick_point=pick_point,
        place_point=place_point,
        anchor_point=anchor_point,
        pick_region=pick_region,
        place_region=place_region,
        workspace=workspace,
        reachability_signature=reachability_signature,
    )
    handling_profile = _handling_profile(
        handling=handling,
        diameter_mm=diameter_mm,
        mass_g=mass_g,
        settle_time_s=settle_time_s,
        bruising=bruising,
        pick_point=pick_point,
        place_point=place_point,
    )
    candidates = tuple(
        _archetype_candidate(
            archetype=archetype,
            family_profile=family_profile,
            workspace=workspace,
            vmax=vmax,
            amax=amax,
            handling_profile=handling_profile,
            service_jitter=float(service_jitter),
        )
        for archetype in enabled_archetypes
    )
    admissible = [item for item in candidates if item.admissible]
    selected = min(admissible, key=_selection_cost) if admissible else None
    return MotionPlanBundle(
        selected=selected,
        candidates=candidates,
        enabled_archetypes=enabled_archetypes,
        workspace_zones=workspace,
    )


def _motion_signature(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    task: dict[str, Any],
    worker: dict[str, Any] | None,
    reachability: Any | None,
) -> tuple:
    settings = motion_archetype_settings(task_model)
    pick_region = task_model.get("pick_region_m", [0.0, 0.0, 0.0])
    worker_anchor = (
        float(worker.get("anchor_x", 0.0)) if worker else 0.5 * float(pick_region[0]),
        float(worker.get("anchor_y", 0.0)) if worker else 0.5 * float(pick_region[1]),
    )
    handling = task_model.get("handling_variability", {})
    if not isinstance(handling, dict):
        handling = {}
    return (
        str(candidate["family"]),
        int(candidate.get("mover_count", 1)),
        tuple(candidate.get("chain_template", [])),
        tuple(sorted(candidate.get("parameters", {}).items())),
        (
            round(float(task["pick"][0]), 6),
            round(float(task["pick"][1]), 6),
            round(float(task.get("pick_height_m", 0.0)), 6),
        ),
        (
            round(float(task["place"][0]), 6),
            round(float(task["place"][1]), 6),
            round(float(task.get("place_height_m", 0.0)), 6),
        ),
        (round(worker_anchor[0], 6), round(worker_anchor[1], 6)),
        tuple(float(value) for value in pick_region),
        tuple(float(value) for value in task_model.get("place_region_m", [0.0, 0.0, 0.0])),
        float(task.get("diameter_mm", _range_mean(task_model.get("diameter_mm", (0.0, 0.0))))),
        float(task.get("mass_g", _range_mean(task_model.get("mass_g", (0.0, 0.0))))),
        float(task.get("settle_time_s", _range_mean(handling.get("settle_time_s", (0.0, 0.0))))),
        float(task.get("service_jitter", 0.0)),
        _freeze_value(handling),
        float(task_model.get("max_effector_velocity_m_per_s", 0.0)),
        float(task_model.get("max_effector_acceleration_m_per_s2", 0.0)),
        bool(task_model.get("bruising_sensitive", False)),
        tuple(settings["enabled_archetypes"]),
        tuple(
            (zone, _freeze_value(settings["zonal_workspace"].get(zone, {})))
            for zone in WORKSPACE_ZONES
        ),
        _reachability_signature(reachability),
    )


def _build_workspace(
    *,
    pick_point: tuple[float, float, float],
    place_point: tuple[float, float, float],
    anchor_point: tuple[float, float],
    pick_region: tuple[float, float, float],
    place_region: tuple[float, float, float],
    diameter_mm: float,
    zonal_workspace_cfg: dict[str, dict[str, Any]],
) -> dict[str, float]:
    object_radius = 0.0005 * max(0.0, float(diameter_mm))
    source_cfg = zonal_workspace_cfg.get("source_local", {})
    dest_cfg = zonal_workspace_cfg.get("destination_local", {})
    corridor_cfg = zonal_workspace_cfg.get("shared_corridor", {})
    clearance_cfg = zonal_workspace_cfg.get("high_clearance", {})
    shell_cfg = zonal_workspace_cfg.get("safe_shell", {})
    release_cfg = zonal_workspace_cfg.get("congested_release_band", {})
    source_local = max(
        0.08,
        float(source_cfg.get("radius_scale", 0.18)) * max(0.1, min(float(pick_region[0]), float(pick_region[1])))
        + object_radius,
    )
    destination_local = max(
        0.08,
        float(dest_cfg.get("radius_scale", 0.16)) * max(0.1, min(float(place_region[0]), float(place_region[1])))
        + object_radius,
    )
    shared_corridor = max(0.1, float(corridor_cfg.get("radius_m", 0.2)) + object_radius)
    base_high_clearance = max(float(pick_point[2]), float(place_point[2])) + 0.14 + object_radius
    high_clearance = max(base_high_clearance, base_high_clearance + float(clearance_cfg.get("clearance_bias_m", 0.0)))
    safe_shell = max(0.08, float(shell_cfg.get("margin_m", 0.12)) + object_radius)
    congested_release_band = max(
        0.08,
        float(release_cfg.get("radius_scale", 0.18)) * max(0.1, min(float(place_region[0]), float(place_region[1])))
        + 0.5 * object_radius,
    )
    outer_y_limit = max(float(pick_region[1]), float(place_region[1])) + safe_shell
    outer_x_limit = max(float(pick_region[0]), float(place_region[0])) + safe_shell
    corridor_mid_y = 0.5 * (float(pick_point[1]) + float(place_point[1]))
    shell_y = outer_y_limit if corridor_mid_y <= 0.5 * max(float(pick_region[1]), float(place_region[1])) else 0.0
    shell_x = outer_x_limit if float(anchor_point[0]) <= 0.5 * max(float(pick_region[0]), float(place_region[0])) else 0.0
    return {
        "source_local": round(source_local, 6),
        "destination_local": round(destination_local, 6),
        "shared_corridor": round(shared_corridor, 6),
        "high_clearance": round(high_clearance, 6),
        "safe_shell": round(safe_shell, 6),
        "congested_release_band": round(congested_release_band, 6),
        "outer_y_limit": round(outer_y_limit, 6),
        "outer_x_limit": round(outer_x_limit, 6),
        "shell_y": round(shell_y, 6),
        "shell_x": round(shell_x, 6),
    }


def _family_motion_profile(
    *,
    family: str,
    mover_count: int,
    chain_template: list[str],
    params: dict[str, float | int],
    pick_point: tuple[float, float, float],
    place_point: tuple[float, float, float],
    anchor_point: tuple[float, float],
    pick_region: tuple[float, float, float],
    place_region: tuple[float, float, float],
    workspace: dict[str, float],
    reachability_signature: tuple[float | None, ...],
) -> dict[str, float]:
    transfer_x = abs(float(pick_point[0]) - float(place_point[0])) + 0.22 * (
        abs(float(pick_point[0]) - float(anchor_point[0])) + abs(float(place_point[0]) - float(anchor_point[0]))
    )
    transfer_y = abs(float(pick_point[1]) - float(place_point[1])) + 0.28 * (
        abs(float(pick_point[1]) - float(anchor_point[1])) + abs(float(place_point[1]) - float(anchor_point[1]))
    )
    transfer_z = abs(float(pick_point[2]) - float(place_point[2])) + 0.42 * (
        float(pick_point[2]) + float(place_point[2])
    )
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
        packaging_pressure = max(0.0, 0.26 - arm_spacing) / 0.18 + 0.08 * max(0, grippers - 1)
        lateral_room = min(travel_x - required_x, travel_y - required_y) + workspace["safe_shell"]
        vertical_authority = travel_z
    elif family == "rod_link_grabber_array":
        carriage = float(params.get("carriage_travel_x_m", required_x))
        rod_length = float(params.get("rod_length_m", 0.55))
        pivot_spacing = float(params.get("pivot_spacing_m", 0.4))
        z_clearance = float(params.get("z_clearance_m", required_z))
        stroke_angle = float(params.get("stroke_angle_deg", 90.0))
        grippers = int(params.get("grippers_per_rod", 1))
        stroke_ratio = _clamp((stroke_angle - 45.0) / 135.0, 0.0, 1.0)
        x_margin = _reach_margin(carriage + rod_length, required_x)
        y_margin = _reach_margin(2.0 * pivot_spacing, required_y)
        z_margin = _reach_margin(z_clearance, required_z)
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
        packaging_pressure = (
            max(0.0, 0.58 - pivot_spacing) / 0.22
            + 0.45 * (1.0 - stroke_ratio)
            + 0.08 * max(0, grippers - 1)
        )
        lateral_room = min(carriage + rod_length - required_x, 2.0 * pivot_spacing - required_y) + workspace["safe_shell"]
        vertical_authority = z_clearance
    else:
        span_x = float(params.get("gantry_span_x_m", required_x))
        span_y = float(params.get("gantry_span_y_m", required_y))
        z_lift = float(params.get("z_lift_m", required_z))
        head_count = int(params.get("head_count", 1))
        head_spacing = float(params.get("head_spacing_m", 0.18))
        overhang = float(params.get("beam_overhang_m", 0.0))
        density_penalty = max(0.0, 0.18 - head_spacing)
        x_margin = _reach_margin(span_x, required_x)
        y_margin = _reach_margin(span_y, required_y)
        z_margin = _reach_margin(z_lift, required_z)
        path = (
            transfer_x * (1.0 + 0.1 / x_margin)
            + transfer_y * (0.95 + 0.45 * density_penalty + 0.08 / y_margin)
            + transfer_z * (0.98 + 0.08 / z_margin)
            + 0.03 * max(0, head_count - 1)
        )
        accel_scale = 0.98 + 0.06 * density_penalty + 0.02 * max(0, mover_count - 1) + 0.08 * overhang
        settle = 0.11 + 0.006 * max(0, head_count - 1)
        energy_scale = 0.94 + 0.03 * max(0, head_count - 1)
        packaging_pressure = max(0.0, 0.18 - head_spacing) / 0.12 + 0.04 * max(0, head_count - 2)
        lateral_room = min(span_x - required_x, span_y - required_y) + workspace["safe_shell"]
        vertical_authority = z_lift

    lateral_path = max(0.05, transfer_x + transfer_y)
    vertical_path = max(0.05, transfer_z)
    reach_x, reach_y, reach_z, footprint_x, footprint_y, envelope_score = reachability_signature
    calibration_factor = _calibration_factor(
        family=family,
        required_x=required_x,
        required_y=required_y,
        required_z=required_z,
        reach_x=reach_x,
        reach_y=reach_y,
        reach_z=reach_z,
        footprint_x=footprint_x,
        footprint_y=footprint_y,
        envelope_score=envelope_score,
    )
    detour_support = _clamp(
        0.45
        + 0.28 * min(1.5, max(0.0, lateral_room) / max(0.12, workspace["safe_shell"] + 0.1))
        + 0.24 * min(1.5, vertical_authority / max(0.16, workspace["high_clearance"]))
        - 0.12 * min(1.0, max(0.0, packaging_pressure) / 1.2),
        0.0,
        1.5,
    )
    return {
        "path_length_m": max(0.1, path * calibration_factor),
        "accel_scale": max(0.78, accel_scale * max(0.92, min(1.08, calibration_factor))),
        "settle_time_s": settle + max(-0.02, min(0.04, 0.03 * (calibration_factor - 1.0))),
        "energy_scale": energy_scale * max(0.94, min(1.08, 0.97 + 0.06 * calibration_factor)),
        "lateral_path_m": lateral_path * calibration_factor,
        "vertical_path_m": vertical_path * calibration_factor,
        "vertical_authority_m": vertical_authority,
        "lateral_room_m": lateral_room,
        "packaging_pressure": max(0.0, packaging_pressure),
        "detour_support": detour_support,
        "calibration_factor": calibration_factor,
    }


def _archetype_candidate(
    *,
    archetype: str,
    family_profile: dict[str, float],
    workspace: dict[str, float],
    vmax: float,
    amax: float,
    handling_profile: dict[str, float | tuple[float, float, float]],
    service_jitter: float,
) -> MotionArchetypeCandidate:
    pick = handling_profile["pick_point"]
    place = handling_profile["place_point"]
    assert isinstance(pick, tuple)
    assert isinstance(place, tuple)
    base_path = float(family_profile["path_length_m"])
    base_lateral = float(family_profile["lateral_path_m"])
    base_vertical = float(family_profile["vertical_path_m"])
    vertical_authority = float(family_profile["vertical_authority_m"])
    lateral_room = float(family_profile["lateral_room_m"])
    packaging_pressure = float(family_profile["packaging_pressure"])
    detour_support = float(family_profile["detour_support"])
    high_clearance = float(workspace["high_clearance"])

    if archetype == "direct_corridor":
        waypoints = (pick, place)
        shared_volume_exposure = 1.0
        local_zone_exposure = 0.58
        reentry_cost = 0.01 + 0.015 * packaging_pressure
        blocked_release_risk = 0.5 + 0.12 * min(1.0, packaging_pressure)
        required_clearance = 0.04 + 0.4 * workspace["congested_release_band"]
        clearance_margin = vertical_authority - max(float(pick[2]), float(place[2])) - required_clearance
        packaging_violation_risk = _clamp(0.22 + 0.45 * packaging_pressure - 0.18 * clearance_margin, 0.0, 1.0)
        conflict_exposure = _clamp(0.66 + 0.16 * packaging_pressure - 0.08 * clearance_margin, 0.0, 1.0)
        phase_profile = (0.25, 0.46, 0.29)
    elif archetype == "vertical_first":
        lift_z = max(high_clearance, float(pick[2]), float(place[2]))
        waypoints = (
            pick,
            (float(pick[0]), float(pick[1]), lift_z),
            (float(place[0]), float(place[1]), lift_z),
            place,
        )
        shared_volume_exposure = 0.42
        local_zone_exposure = 0.52
        reentry_cost = 0.035 + 0.12 * max(0.0, lift_z - max(float(pick[2]), float(place[2])))
        blocked_release_risk = 0.31 + 0.08 * min(1.0, packaging_pressure)
        required_clearance = lift_z - max(float(pick[2]), float(place[2]))
        clearance_margin = vertical_authority - required_clearance
        packaging_violation_risk = _clamp(0.14 + 0.32 * packaging_pressure - 0.32 * clearance_margin, 0.0, 1.0)
        conflict_exposure = _clamp(0.4 + 0.18 * packaging_pressure - 0.12 * clearance_margin, 0.0, 1.0)
        phase_profile = (0.22, 0.5, 0.28)
    elif archetype == "safe_shell":
        shell_y = float(workspace["shell_y"])
        shell_x = float(workspace["shell_x"])
        waypoints = (
            pick,
            (float(pick[0]) if shell_y else shell_x, shell_y if shell_y else float(pick[1]), min(high_clearance, float(pick[2]) + 0.06)),
            (float(place[0]) if shell_y else shell_x, shell_y if shell_y else float(place[1]), min(high_clearance, float(place[2]) + 0.06)),
            place,
        )
        shared_volume_exposure = 0.24
        local_zone_exposure = 0.44
        reentry_cost = 0.08 + 0.02 * max(0.0, workspace["safe_shell"])
        blocked_release_risk = 0.22 + 0.06 * min(1.0, packaging_pressure)
        required_clearance = 0.35 * max(0.0, high_clearance - max(float(pick[2]), float(place[2])))
        clearance_margin = min(vertical_authority - required_clearance, lateral_room - workspace["safe_shell"])
        packaging_violation_risk = _clamp(0.1 + 0.24 * packaging_pressure - 0.28 * clearance_margin, 0.0, 1.0)
        conflict_exposure = _clamp(0.22 + 0.12 * packaging_pressure - 0.08 * clearance_margin, 0.0, 1.0)
        phase_profile = (0.21, 0.53, 0.26)
    elif archetype == "arc_detour":
        midpoint = (
            0.5 * (float(pick[0]) + float(place[0])),
            0.5 * (float(pick[1]) + float(place[1])),
            max(float(pick[2]), float(place[2])) + 0.72 * max(0.0, high_clearance - max(float(pick[2]), float(place[2]))),
        )
        side_offset = min(max(0.05, workspace["safe_shell"]), max(0.0, lateral_room))
        direction = -1.0 if midpoint[1] > 0.5 * workspace["outer_y_limit"] else 1.0
        arc_point = (midpoint[0], _clamp(midpoint[1] + direction * side_offset, 0.0, workspace["outer_y_limit"]), midpoint[2])
        waypoints = (pick, arc_point, place)
        shared_volume_exposure = 0.36
        local_zone_exposure = 0.48
        reentry_cost = 0.05 + 0.04 * side_offset
        blocked_release_risk = 0.28 + 0.07 * min(1.0, packaging_pressure)
        required_clearance = max(0.0, arc_point[2] - max(float(pick[2]), float(place[2])))
        clearance_margin = min(vertical_authority - required_clearance, lateral_room - 0.6 * side_offset)
        packaging_violation_risk = _clamp(0.14 + 0.28 * packaging_pressure - 0.25 * clearance_margin, 0.0, 1.0)
        conflict_exposure = _clamp(0.3 + 0.14 * packaging_pressure - 0.1 * clearance_margin, 0.0, 1.0)
        phase_profile = (0.23, 0.49, 0.28)
    else:
        midpoint = (
            0.5 * (float(pick[0]) + float(place[0])),
            0.5 * (float(pick[1]) + float(place[1])),
            max(float(pick[2]), float(place[2])),
        )
        waypoints = (pick, midpoint, place)
        shared_volume_exposure = 0.18
        local_zone_exposure = 0.36
        reentry_cost = 0.12
        blocked_release_risk = 0.14
        clearance_margin = vertical_authority - max(float(pick[2]), float(place[2])) - 0.04
        packaging_violation_risk = _clamp(0.08 + 0.2 * packaging_pressure - 0.2 * clearance_margin, 0.0, 1.0)
        conflict_exposure = _clamp(0.16 + 0.1 * packaging_pressure - 0.05 * clearance_margin, 0.0, 1.0)
        phase_profile = (0.33, 0.18, 0.49)

    path_length = _polyline_length(waypoints)
    extra_path = max(0.0, path_length - _distance3(pick, place))
    path_length = max(base_path, base_path + 0.55 * extra_path)
    lateral_path = max(base_lateral, _polyline_lateral_length(waypoints))
    vertical_path = max(base_vertical, _polyline_vertical_length(waypoints))

    effective_path = path_length * (1.0 + 0.06 * conflict_exposure + 0.04 * packaging_violation_risk)
    eff_vmax = max(0.1, (vmax / max(0.75, family_profile["accel_scale"])) / max(0.75, float(handling_profile["size_scale"])))
    eff_amax = max(0.1, (amax / max(0.75, family_profile["accel_scale"])) / max(0.75, float(handling_profile["mass_scale"])))
    move_time = _profile_time(effective_path, eff_vmax, eff_amax)
    travel_time_est = (
        move_time
        + float(family_profile["settle_time_s"])
        + float(handling_profile["settle_time_s"])
        + 0.04 * reentry_cost
        + 0.01 * max(0.0, service_jitter)
    )
    energy_proxy = (effective_path * float(family_profile["energy_scale"]) * (1.0 + 0.05 * max(0.0, conflict_exposure))) / max(0.1, eff_vmax)
    admissible = (
        clearance_margin > (-0.02 if archetype == "arc_detour" else 0.0 if archetype == "direct_corridor" else 0.01)
        and packaging_violation_risk < 0.92
        and detour_support >= (0.0 if archetype == "direct_corridor" else 0.35 if archetype == "arc_detour" else 0.45)
    )
    if archetype == "safe_shell":
        admissible = admissible and lateral_room > workspace["safe_shell"]
    if archetype == "vertical_first":
        admissible = admissible and vertical_authority > high_clearance
    if archetype == "brake_and_yield":
        admissible = admissible and clearance_margin > -0.02
    zone_exposure_map = {
        "source_local": round(phase_profile[0], 6),
        "destination_local": round(phase_profile[2], 6),
        "shared_corridor": round(shared_volume_exposure * phase_profile[1], 6),
        "high_clearance": round((1.0 - shared_volume_exposure) * phase_profile[1] * (0.85 if archetype != "safe_shell" else 0.35), 6),
        "safe_shell": round((0.7 if archetype == "safe_shell" else 0.3 if archetype == "arc_detour" else 0.0) * phase_profile[1], 6),
        "congested_release_band": round(local_zone_exposure * phase_profile[2], 6),
    }
    return MotionArchetypeCandidate(
        archetype=archetype,
        travel_time_est=round(travel_time_est, 6),
        clearance_margin=round(clearance_margin, 6),
        conflict_exposure=round(conflict_exposure, 6),
        shared_volume_exposure=round(shared_volume_exposure, 6),
        local_zone_exposure=round(local_zone_exposure, 6),
        reentry_cost=round(reentry_cost, 6),
        blocked_release_risk=round(blocked_release_risk, 6),
        packaging_violation_risk=round(packaging_violation_risk, 6),
        admissible=bool(admissible),
        path_length_m=round(path_length, 6),
        energy_proxy=round(energy_proxy, 6),
        lateral_path_m=round(lateral_path, 6),
        vertical_path_m=round(vertical_path, 6),
        calibration_factor=round(float(family_profile["calibration_factor"]), 6),
        phase_profile=phase_profile,
        waypoints=tuple((round(x, 6), round(y, 6), round(z, 6)) for x, y, z in waypoints),
        zone_exposure_map=zone_exposure_map,
        workspace_zones={name: round(float(workspace.get(name, 0.0)), 6) for name in WORKSPACE_ZONES},
    )


def _selection_cost(candidate: MotionArchetypeCandidate) -> float:
    return (
        float(candidate.travel_time_est) * (1.0 + 0.18 * float(candidate.conflict_exposure))
        + 0.4 * float(candidate.reentry_cost)
        + 0.12 * float(candidate.blocked_release_risk)
        + 0.08 * float(candidate.packaging_violation_risk)
        - 0.05 * max(0.0, float(candidate.clearance_margin))
    )


def _handling_profile(
    *,
    handling: dict[str, Any],
    diameter_mm: float,
    mass_g: float,
    settle_time_s: float,
    bruising: bool,
    pick_point: tuple[float, float, float],
    place_point: tuple[float, float, float],
) -> dict[str, float | tuple[float, float, float]]:
    diameter_sensitivity = float(handling.get("diameter_velocity_sensitivity", 0.0))
    mass_sensitivity = float(handling.get("mass_acceleration_sensitivity", 0.0))
    bruising_speed_scale = float(handling.get("bruising_speed_scale", 1.0))
    size_scale = 1.0 + diameter_sensitivity * max(0.0, (float(diameter_mm) - 70.0) / 30.0)
    mass_scale = 1.0 + mass_sensitivity * max(0.0, (float(mass_g) - 150.0) / 150.0)
    if bruising:
        size_scale *= max(0.6, bruising_speed_scale)
    return {
        "size_scale": size_scale,
        "mass_scale": mass_scale,
        "settle_time_s": float(settle_time_s),
        "pick_point": pick_point,
        "place_point": place_point,
    }


def _calibration_factor(
    *,
    family: str,
    required_x: float,
    required_y: float,
    required_z: float,
    reach_x: float | None,
    reach_y: float | None,
    reach_z: float | None,
    footprint_x: float | None,
    footprint_y: float | None,
    envelope_score: float | None,
) -> float:
    if reach_x is None or reach_y is None or reach_z is None or footprint_x is None or footprint_y is None:
        return 1.0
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
    return max(0.88, min(1.15, score_term * efficiency_term * coverage_term))


def _profile_time(path_length: float, vmax: float, amax: float) -> float:
    ramp_time = vmax / amax
    ramp_dist = 0.5 * amax * ramp_time * ramp_time
    if 2.0 * ramp_dist >= path_length:
        return 2.0 * math.sqrt(path_length / amax)
    cruise_dist = path_length - (2.0 * ramp_dist)
    return 2.0 * ramp_time + (cruise_dist / vmax)


def _polyline_length(points: tuple[tuple[float, float, float], ...]) -> float:
    if len(points) < 2:
        return 0.0
    return sum(_distance3(points[idx - 1], points[idx]) for idx in range(1, len(points)))


def _polyline_lateral_length(points: tuple[tuple[float, float, float], ...]) -> float:
    if len(points) < 2:
        return 0.0
    total = 0.0
    for idx in range(1, len(points)):
        prev = points[idx - 1]
        curr = points[idx]
        total += math.sqrt((curr[0] - prev[0]) ** 2 + (curr[1] - prev[1]) ** 2)
    return total


def _polyline_vertical_length(points: tuple[tuple[float, float, float], ...]) -> float:
    if len(points) < 2:
        return 0.0
    return sum(abs(points[idx][2] - points[idx - 1][2]) for idx in range(1, len(points)))


def _distance3(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    dx = float(a[0]) - float(b[0])
    dy = float(a[1]) - float(b[1])
    dz = float(a[2]) - float(b[2])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def _reach_margin(available: float, required: float) -> float:
    return max(0.12, available - required + 0.12)


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _range_mean(value: tuple[float, float] | tuple[int, int] | list[float] | list[int] | Any) -> float:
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


def _as_float(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)


_REFERENCE_ENVELOPE_BASELINES = {
    "cartesian_multi_arm": {"envelope_score": 1.1, "footprint_efficiency": 0.72},
    "rod_link_grabber_array": {"envelope_score": 1.08, "footprint_efficiency": 0.62},
    "gantry_multi_head": {"envelope_score": 1.18, "footprint_efficiency": 0.58},
}
