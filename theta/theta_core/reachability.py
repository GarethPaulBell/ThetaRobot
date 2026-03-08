from dataclasses import dataclass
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


def precheck_reachability(candidate: dict[str, Any], task_model: dict[str, Any]) -> ReachabilityResult:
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
    )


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
