from dataclasses import dataclass
from functools import lru_cache
import math
from typing import Any


@dataclass(frozen=True)
class TrajectoryEstimate:
    trajectory_time_s: float
    energy_proxy: float
    feasible_flag: bool
    path_length_m: float
    calibration_factor: float


def estimate_trajectory(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    reachability: Any | None = None,
) -> TrajectoryEstimate:
    signature = _trajectory_signature(candidate, task_model, reachability)
    time_s, energy, feasible, path_length_m, calibration_factor = _estimate_from_signature(signature)
    return TrajectoryEstimate(
        trajectory_time_s=time_s,
        energy_proxy=energy,
        feasible_flag=feasible,
        path_length_m=path_length_m,
        calibration_factor=calibration_factor,
    )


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
def _estimate_from_signature(signature: tuple) -> tuple[float, float, bool, float, float]:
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
    ) = (
        signature
    )
    params = dict(params_tuple)
    chain = list(chain_template)
    handling = dict(handling_tuple)

    if vmax <= 0.0 or amax <= 0.0:
        return (float("inf"), float("inf"), False, float("inf"), 1.0)

    family_distance, accel_scale, settle_time, energy_scale = _family_motion_terms(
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
    )


def _family_motion_terms(
    family: str,
    mover_count: int,
    chain_template: list[str],
    params: dict[str, float | int],
    pick_region: tuple[float, float, float],
    place_region: tuple[float, float, float],
) -> tuple[float, float, float, float]:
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
        return (max(0.1, path), accel_scale, settle, energy_scale)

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
        return (max(0.1, path), accel_scale, settle, energy_scale)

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
    return (max(0.1, path), accel_scale, settle, energy_scale)


def _profile_time(path_length: float, vmax: float, amax: float) -> float:
    ramp_time = vmax / amax
    ramp_dist = 0.5 * amax * ramp_time * ramp_time
    if 2.0 * ramp_dist >= path_length:
        return 2.0 * math.sqrt(path_length / amax)
    cruise_dist = path_length - (2.0 * ramp_dist)
    return 2.0 * ramp_time + (cruise_dist / vmax)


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


_REFERENCE_ENVELOPE_BASELINES = {
    "cartesian_multi_arm": {"envelope_score": 1.1, "footprint_efficiency": 0.72},
    "rod_link_grabber_array": {"envelope_score": 1.08, "footprint_efficiency": 0.62},
    "gantry_multi_head": {"envelope_score": 1.18, "footprint_efficiency": 0.58},
}
