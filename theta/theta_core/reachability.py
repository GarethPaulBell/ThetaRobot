from dataclasses import dataclass
import math
from typing import Any

from .candidate_geometry import (
    estimate_family_footprint,
    packaging_reason,
    workspace_envelope_assessment,
)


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
