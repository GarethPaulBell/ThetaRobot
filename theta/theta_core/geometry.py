from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any


Vector3 = tuple[float, float, float]
Matrix2xN = tuple[tuple[float, ...], tuple[float, ...]]


class DynamicallyInfeasible(RuntimeError):
    """Raised when a geometry or traction request violates physical limits."""


@dataclass(frozen=True)
class AnchorState:
    position: Vector3 = (0.0, 0.0, 0.0)
    velocity: Vector3 = (0.0, 0.0, 0.0)
    normal_force: Vector3 = (0.0, 0.0, -100.0)
    traction_mu: float = 0.5
    max_deceleration_m_per_s2: float = 4.0
    control_latency_s: float = 0.0

















@dataclass(frozen=True)
class TractionCheck:
    feasible: bool
    tangential_force_n: float
    limit_force_n: float
    reason: str
    required_normal_force_n: float | None = None
    clamp_force_increase_required: bool = False


def spherical_volume(center: Vector3, radius_m: float, *, name: str = "sphere") -> SweptVolume:
    radius = max(0.0, float(radius_m))
    return SweptVolume(
        sections=(
            SweepSection(
                center=tuple(float(value) for value in center),
                tangent=(1.0, 0.0, 0.0),
                normal=(0.0, 1.0, 0.0),
                binormal=(0.0, 0.0, 1.0),
                half_width_m=radius,
                half_height_m=radius,
            ),
        ),
        reference_radius_m=radius,
        name=name,
    )








def enforce_traction_limit(
    *,
    anchor: AnchorState,
    applied_force: Vector3,
    reason: str,
    dynamic_limits: dict[str, Any] | None = None,
) -> TractionCheck:
    tangential_force = tangential_force_magnitude(applied_force, anchor.normal_force)
    limit = max_tangential_force(anchor.normal_force, anchor.traction_mu)
    if tangential_force <= limit + 1e-9:
        return TractionCheck(
            feasible=True,
            tangential_force_n=round(tangential_force, 6),
            limit_force_n=round(limit, 6),
            reason=reason,
        )
    limits = dynamic_limits or {}
    if bool(limits.get("increase_clamping_force")):
        required_normal = tangential_force / max(1e-9, anchor.traction_mu)
        max_clamp = float(limits.get("max_clamping_force_n", required_normal))
        if max_clamp + 1e-9 >= required_normal:
            return TractionCheck(
                feasible=True,
                tangential_force_n=round(tangential_force, 6),
                limit_force_n=round(limit, 6),
                reason=reason,
                required_normal_force_n=round(required_normal, 6),
                clamp_force_increase_required=True,
            )
    raise DynamicallyInfeasible(
        f"{reason}: tangential force {tangential_force:.3f} N exceeds limit {limit:.3f} N"
    )


def enforce_centripetal_limit(
    *,
    anchor: AnchorState,
    mass_kg: float,
    speed_m_per_s: float,
    curvature_m_inv: float,
    direction: Vector3 = (1.0, 0.0, 0.0),
    dynamic_limits: dict[str, Any] | None = None,
) -> TractionCheck:
    centripetal_force = float(mass_kg) * float(speed_m_per_s) ** 2 * abs(float(curvature_m_inv))
    force_direction = _unit(direction)
    if _norm(force_direction) == 0.0:
        force_direction = (1.0, 0.0, 0.0)
    applied_force = _scale(force_direction, centripetal_force)
    return enforce_traction_limit(
        anchor=anchor,
        applied_force=applied_force,
        reason="centripetal_slip_limit",
        dynamic_limits=dynamic_limits,
    )


def enforce_internal_reaction_limit(
    *,
    anchor: AnchorState,
    mass_kg: float,
    internal_acceleration: Vector3,
    dynamic_limits: dict[str, Any] | None = None,
) -> TractionCheck:
    reaction_force = internal_reaction_force(mass_kg, internal_acceleration)
    return enforce_traction_limit(
        anchor=anchor,
        applied_force=reaction_force,
        reason="internal_rib_warp_reaction",
        dynamic_limits=dynamic_limits,
    )


def internal_reaction_force(mass_kg: float, internal_acceleration: Vector3) -> Vector3:
    return tuple(-float(mass_kg) * float(value) for value in internal_acceleration)


def max_tangential_force(normal_force: Vector3, traction_mu: float) -> float:
    return abs(float(traction_mu)) * _norm(normal_force)


def tangential_force_magnitude(force: Vector3, normal_force: Vector3) -> float:
    normal_dir = _unit(normal_force)
    if _norm(normal_dir) == 0.0:
        return _norm(force)
    normal_component = _scale(normal_dir, _dot(force, normal_dir))
    tangential = _sub(force, normal_component)
    return _norm(tangential)


def planar_serial_jacobian(
    link_lengths_m: tuple[float, ...],
    joint_angles_rad: tuple[float, ...],
) -> Matrix2xN:
    if len(link_lengths_m) != len(joint_angles_rad):
        raise ValueError("link_lengths_m and joint_angles_rad must have the same length")
    cumulative_angles: list[float] = []
    angle_sum = 0.0
    for angle in joint_angles_rad:
        angle_sum += float(angle)
        cumulative_angles.append(angle_sum)
    row_x: list[float] = []
    row_y: list[float] = []
    for col_idx in range(len(link_lengths_m)):
        dx = 0.0
        dy = 0.0
        for link_idx in range(col_idx, len(link_lengths_m)):
            length = float(link_lengths_m[link_idx])
            theta = cumulative_angles[link_idx]
            dx -= length * math.sin(theta)
            dy += length * math.cos(theta)
        row_x.append(dx)
        row_y.append(dy)
    return (tuple(row_x), tuple(row_y))


def manipulability_index(
    link_lengths_m: tuple[float, ...],
    joint_angles_rad: tuple[float, ...],
) -> float:
    jacobian = planar_serial_jacobian(link_lengths_m, joint_angles_rad)
    j11 = sum(value * value for value in jacobian[0])
    j12 = sum(a * b for a, b in zip(jacobian[0], jacobian[1], strict=False))
    j22 = sum(value * value for value in jacobian[1])
    determinant = max(0.0, j11 * j22 - j12 * j12)
    return math.sqrt(determinant)


def inverse_manipulability_penalty(
    manipulability: float,
    *,
    epsilon: float = 1e-9,
    exponent: float = 2.0,
) -> float:
    safe = max(float(epsilon), float(manipulability))
    return 1.0 / (safe ** float(exponent))


def enforce_manipulability_threshold(
    *,
    link_lengths_m: tuple[float, ...],
    joint_angles_rad: tuple[float, ...],
    threshold: float,
) -> float:
    value = manipulability_index(link_lengths_m, joint_angles_rad)
    if value < float(threshold):
        raise DynamicallyInfeasible(
            f"manipulability {value:.6f} below threshold {float(threshold):.6f}"
        )
    return value




















def _add(a: Vector3, b: Vector3) -> Vector3:
    return (float(a[0]) + float(b[0]), float(a[1]) + float(b[1]), float(a[2]) + float(b[2]))


def _sub(a: Vector3, b: Vector3) -> Vector3:
    return (float(a[0]) - float(b[0]), float(a[1]) - float(b[1]), float(a[2]) - float(b[2]))


def _scale(vector: Vector3, scalar: float) -> Vector3:
    return (float(vector[0]) * scalar, float(vector[1]) * scalar, float(vector[2]) * scalar)


def _dot(a: Vector3, b: Vector3) -> float:
    return float(a[0]) * float(b[0]) + float(a[1]) * float(b[1]) + float(a[2]) * float(b[2])


def _cross(a: Vector3, b: Vector3) -> Vector3:
    return (
        float(a[1]) * float(b[2]) - float(a[2]) * float(b[1]),
        float(a[2]) * float(b[0]) - float(a[0]) * float(b[2]),
        float(a[0]) * float(b[1]) - float(a[1]) * float(b[0]),
    )


def _norm(vector: Vector3) -> float:
    return math.sqrt(_dot(vector, vector))


def _unit(vector: Vector3) -> Vector3:
    magnitude = _norm(vector)
    if magnitude <= 1e-12:
        return (0.0, 0.0, 0.0)
    return (vector[0] / magnitude, vector[1] / magnitude, vector[2] / magnitude)


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, float(value)))
