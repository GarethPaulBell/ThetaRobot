from __future__ import annotations

import math
from typing import Any

from .architecture_language import evaluate_numeric_model


def per_mover_end_effectors(candidate: dict[str, Any]) -> int:
    params = candidate.get("parameters", {})
    return int(
        params.get(
            "grippers_per_arm",
            params.get("grippers_per_rod", params.get("head_count", 1)),
        )
    )


def total_end_effectors(candidate: dict[str, Any]) -> int:
    return max(1, int(candidate.get("mover_count", 1))) * max(1, per_mover_end_effectors(candidate))


def estimate_family_footprint(candidate: dict[str, Any]) -> tuple[float, float]:
    base_x, base_y = _base_footprint(candidate)
    family = str(candidate.get("family", ""))
    params = candidate.get("parameters", {})
    movers = max(1, int(candidate.get("mover_count", 1)))

    if family == "cartesian_multi_arm":
        travel_x = float(params.get("travel_x_m", base_x))
        travel_y = float(params.get("travel_y_m", base_y))
        overhang = float(params.get("frame_overhang_m", 0.0))
        spacing = float(params.get("arm_spacing_m", 0.0))
        grippers = max(1, int(params.get("grippers_per_arm", 1)))
        lane_clearance = 0.12 + 0.03 * max(0, grippers - 1)
        shared_rail_width = lane_clearance + spacing * max(0, movers - 1)
        footprint_x = max(base_x, travel_x + 2.0 * overhang + 0.03 + 0.015 * max(0, movers - 1))
        footprint_y = max(base_y, max(travel_y, shared_rail_width) + 0.08)
        return (round(footprint_x, 6), round(footprint_y, 6))

    if family == "rod_link_grabber_array":
        carriage = float(params.get("carriage_travel_x_m", base_x))
        rod_length = float(params.get("rod_length_m", 0.5))
        spacing = float(params.get("pivot_spacing_m", 0.0))
        footprint_x = max(base_x, carriage + rod_length + 0.04 * movers)
        footprint_y = max(base_y, 2.0 * spacing + 0.08 * max(0, movers - 1))
        return (round(footprint_x, 6), round(footprint_y, 6))

    span_x = float(params.get("gantry_span_x_m", base_x))
    span_y = float(params.get("gantry_span_y_m", base_y))
    overhang = float(params.get("beam_overhang_m", 0.0))
    head_spacing = float(params.get("head_spacing_m", 0.0))
    head_count = max(1, int(params.get("head_count", 1)))
    footprint_x = max(base_x, span_x + overhang + 0.35 * head_spacing * max(0, head_count - 1))
    footprint_y = max(base_y, span_y + 0.12 * max(0, movers - 1))
    return (round(footprint_x, 6), round(footprint_y, 6))


def packaging_reason(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    reach_x: float,
    reach_y: float,
    reach_z: float,
    footprint_x: float,
    footprint_y: float,
) -> str | None:
    family = str(candidate.get("family", ""))
    params = candidate.get("parameters", {})
    movers = max(1, int(candidate.get("mover_count", 1)))
    need_x = max(float(task_model["pick_region_m"][0]), float(task_model["place_region_m"][0]))
    need_y = max(float(task_model["pick_region_m"][1]), float(task_model["place_region_m"][1]))
    height_limit = float(task_model["height_limit_m"])

    if reach_z > height_limit:
        return "height_limit_exceeded"

    if family == "cartesian_multi_arm":
        spacing = float(params.get("arm_spacing_m", 0.0))
        grippers = max(1, int(params.get("grippers_per_arm", 1)))
        min_spacing = 0.12 + 0.03 * max(0, grippers - 1)
        if movers >= 3 and spacing < min_spacing:
            return "cartesian_lane_interference"
        if footprint_y > float(task_model["footprint_limit_m"][1]) * 1.05:
            return "cartesian_frame_exceeds_limit"
        return None

    if family == "rod_link_grabber_array":
        rod_length = float(params.get("rod_length_m", 0.5))
        pivot_spacing = float(params.get("pivot_spacing_m", 0.4))
        stroke_angle = float(params.get("stroke_angle_deg", 90.0))
        grippers = max(1, int(params.get("grippers_per_rod", 1)))
        lateral_sweep = rod_length * math.sin(math.radians(stroke_angle / 2.0)) + pivot_spacing
        if lateral_sweep < 0.5 * need_y:
            return "rod_source_destination_coverage_insufficient"
        if pivot_spacing < 0.14 * grippers:
            return "rod_packaging_interference_risk"
        if reach_x < need_x * 1.02 and footprint_x > float(task_model["footprint_limit_m"][0]):
            return "rod_packaging_workspace_conflict"
        return None

    head_count = max(1, int(params.get("head_count", 1)))
    head_spacing = float(params.get("head_spacing_m", 0.1))
    span_x = float(params.get("gantry_span_x_m", need_x))
    overhang = float(params.get("beam_overhang_m", 0.0))
    head_pack_width = head_spacing * max(0, head_count - 1) + 0.12
    if head_pack_width > span_x + overhang + 0.15:
        return "gantry_head_packing_conflict"
    if head_count > 4 and head_spacing < 0.07:
        return "gantry_head_spacing_conflict"
    if footprint_x > float(task_model["footprint_limit_m"][0]) * 1.08:
        return "gantry_beam_exceeds_limit"
    return None


def workspace_envelope_assessment(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    reach_x: float,
    reach_y: float,
    reach_z: float,
    footprint_x: float,
    footprint_y: float,
) -> dict[str, float | str | bool]:
    family = str(candidate.get("family", ""))
    params = candidate.get("parameters", {})
    movers = max(1, int(candidate.get("mover_count", 1)))
    need_x = max(float(task_model["pick_region_m"][0]), float(task_model["place_region_m"][0]))
    need_y = max(float(task_model["pick_region_m"][1]), float(task_model["place_region_m"][1]))
    need_z = max(float(task_model["pick_region_m"][2]), float(task_model["place_region_m"][2]))
    limit_x = float(task_model["footprint_limit_m"][0])
    limit_y = float(task_model["footprint_limit_m"][1])
    transfer_need = max(0.25, abs(float(task_model["pick_region_m"][0]) - float(task_model["place_region_m"][0])))
    pick_x = float(task_model["pick_region_m"][0])
    pick_y = float(task_model["pick_region_m"][1])
    place_x = float(task_model["place_region_m"][0])
    place_y = float(task_model["place_region_m"][1])

    x_coverage = reach_x / max(0.1, need_x)
    y_coverage = reach_y / max(0.1, need_y)
    z_coverage = reach_z / max(0.1, need_z)
    footprint_efficiency = (need_x * need_y) / max(0.1, footprint_x * footprint_y)
    source_access_ratio = min(1.3, min(reach_x / max(0.1, pick_x), reach_y / max(0.1, pick_y)))
    destination_access_ratio = min(1.3, min(reach_x / max(0.1, place_x), reach_y / max(0.1, place_y)))
    corridor_overlap_ratio = min(1.3, (reach_x + 0.5 * reach_y) / max(0.1, pick_x + place_x + transfer_need))
    packaging_loss_ratio = max(
        0.0,
        1.0 - min(1.0, (need_x * need_y) / max(0.1, footprint_x * footprint_y)),
    )

    if family == "cartesian_multi_arm":
        travel_x = float(params.get("travel_x_m", reach_x))
        travel_y = float(params.get("travel_y_m", reach_y))
        spacing = float(params.get("arm_spacing_m", 0.0))
        overhang = float(params.get("frame_overhang_m", 0.0))
        corridor_y = travel_y + 0.55 * spacing * max(0, movers - 1)
        transfer_corridor = (travel_x + 0.35 * travel_y + overhang) / max(0.1, need_x + transfer_need)
        lane_balance = min(1.2, corridor_y / max(0.1, need_y))
        envelope_score = (
            0.32 * x_coverage
            + 0.24 * y_coverage
            + 0.16 * z_coverage
            + 0.18 * transfer_corridor
            + 0.1 * lane_balance
        )
        reject_reason = None
        if corridor_y < need_y * 0.98:
            reject_reason = "cartesian_borderline_workspace_shortfall"
        elif footprint_y > limit_y and envelope_score < 1.04:
            reject_reason = "cartesian_borderline_packaging_shortfall"
        return {
            "required": True,
            "family": family,
            "envelope_score": round(envelope_score, 6),
            "x_coverage": round(x_coverage, 6),
            "y_coverage": round(y_coverage, 6),
            "z_coverage": round(z_coverage, 6),
            "footprint_efficiency": round(footprint_efficiency, 6),
            "source_access_ratio": round(source_access_ratio, 6),
            "destination_access_ratio": round(destination_access_ratio, 6),
            "corridor_overlap_ratio": round(corridor_overlap_ratio, 6),
            "packaging_loss_ratio": round(packaging_loss_ratio, 6),
            "reject_reason": reject_reason or "",
        }

    if family == "rod_link_grabber_array":
        carriage = float(params.get("carriage_travel_x_m", reach_x))
        rod_length = float(params.get("rod_length_m", 0.5))
        pivot_spacing = float(params.get("pivot_spacing_m", 0.4))
        stroke_angle = float(params.get("stroke_angle_deg", 90.0))
        stroke_ratio = max(0.0, min(1.0, (stroke_angle - 45.0) / 135.0))
        lateral_sweep = rod_length * math.sin(math.radians(stroke_angle / 2.0)) + pivot_spacing
        corridor_y = lateral_sweep + 0.18 * pivot_spacing * max(0, movers - 1)
        transfer_corridor = (carriage + 0.7 * rod_length + 0.15 * stroke_ratio * rod_length) / max(
            0.1, need_x + transfer_need
        )
        lateral_balance = min(1.2, corridor_y / max(0.1, need_y))
        envelope_score = (
            0.3 * x_coverage
            + 0.24 * y_coverage
            + 0.16 * z_coverage
            + 0.2 * transfer_corridor
            + 0.1 * lateral_balance
        )
        reject_reason = None
        if lateral_sweep < need_y * 0.5:
            reject_reason = "rod_borderline_source_destination_coverage_shortfall"
        elif footprint_x > limit_x and envelope_score < 1.03:
            reject_reason = "rod_borderline_packaging_shortfall"
        return {
            "required": True,
            "family": family,
            "envelope_score": round(envelope_score, 6),
            "x_coverage": round(x_coverage, 6),
            "y_coverage": round(y_coverage, 6),
            "z_coverage": round(z_coverage, 6),
            "footprint_efficiency": round(footprint_efficiency, 6),
            "source_access_ratio": round(source_access_ratio, 6),
            "destination_access_ratio": round(destination_access_ratio, 6),
            "corridor_overlap_ratio": round(corridor_overlap_ratio, 6),
            "packaging_loss_ratio": round(packaging_loss_ratio, 6),
            "reject_reason": reject_reason or "",
        }

    head_count = max(1, int(params.get("head_count", 1)))
    head_spacing = float(params.get("head_spacing_m", 0.1))
    span_x = float(params.get("gantry_span_x_m", reach_x))
    span_y = float(params.get("gantry_span_y_m", reach_y))
    overhang = float(params.get("beam_overhang_m", 0.0))
    head_pack_width = head_spacing * max(0, head_count - 1) + 0.12
    packing_balance = (span_x + overhang + 0.15) / max(0.12, head_pack_width)
    transfer_corridor = (span_x + overhang + 0.25 * span_y) / max(0.1, need_x + transfer_need)
    y_corridor = span_y + 0.08 * max(0, movers - 1)
    envelope_score = (
        0.32 * x_coverage
        + 0.24 * y_coverage
        + 0.16 * z_coverage
        + 0.18 * transfer_corridor
        + 0.1 * min(1.2, packing_balance)
    )
    reject_reason = None
    if y_corridor < need_y * 0.98:
        reject_reason = "gantry_borderline_workspace_shortfall"
    elif max(footprint_x / max(0.1, limit_x), footprint_y / max(0.1, limit_y)) > 1.04 and envelope_score < 1.05:
        reject_reason = "gantry_borderline_packaging_shortfall"
    return {
        "required": True,
        "family": family,
        "envelope_score": round(envelope_score, 6),
        "x_coverage": round(x_coverage, 6),
        "y_coverage": round(y_coverage, 6),
        "z_coverage": round(z_coverage, 6),
        "footprint_efficiency": round(footprint_efficiency, 6),
        "source_access_ratio": round(source_access_ratio, 6),
        "destination_access_ratio": round(destination_access_ratio, 6),
        "corridor_overlap_ratio": round(corridor_overlap_ratio, 6),
        "packaging_loss_ratio": round(packaging_loss_ratio, 6),
        "reject_reason": reject_reason or "",
    }


def _base_footprint(candidate: dict[str, Any]) -> tuple[float, float]:
    params = candidate.get("parameters", {})
    movers = int(candidate.get("mover_count", 1))
    chain_template = list(candidate.get("chain_template", []))
    footprint_model = candidate.get("footprint_model", {})
    x = evaluate_numeric_model(
        footprint_model.get("x", {"mode": "constant", "value": 0.1}),
        params,
        movers,
        chain_template,
    )
    y = evaluate_numeric_model(
        footprint_model.get("y", {"mode": "constant", "value": 0.1}),
        params,
        movers,
        chain_template,
    )
    return (max(0.1, x), max(0.1, y))
