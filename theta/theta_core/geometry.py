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
class ActuatorMorphology:
    family: str
    spine_length_m: float
    base_radius_m: float
    tip_radius_m: float
    link_lengths_m: tuple[float, ...] = tuple()
    dynamic_limits: dict[str, Any] = field(default_factory=dict)
    mass_kg: float = 1.0


@dataclass(frozen=True)
class ActuatorState:
    q: tuple[float, ...] = tuple()
    anchor: AnchorState = field(default_factory=AnchorState)
    twist_rad: float = 0.0
    rib_scale: float = 1.0
    timestamp_s: float = 0.0


@dataclass(frozen=True)
class SweepSection:
    center: Vector3
    tangent: Vector3
    normal: Vector3
    binormal: Vector3
    half_width_m: float
    half_height_m: float


@dataclass(frozen=True)
class SweptVolume:
    sections: tuple[SweepSection, ...]
    reference_radius_m: float
    name: str = "swept_volume"

    @property
    def centroid(self) -> Vector3:
        if not self.sections:
            return (0.0, 0.0, 0.0)
        count = float(len(self.sections))
        return tuple(
            sum(section.center[idx] for section in self.sections) / count
            for idx in range(3)
        )

    def bounding_box(self) -> tuple[Vector3, Vector3]:
        if not self.sections:
            zero = (0.0, 0.0, 0.0)
            return (zero, zero)
        mins = [float("inf"), float("inf"), float("inf")]
        maxs = [float("-inf"), float("-inf"), float("-inf")]
        for section in self.sections:
            radius = max(section.half_width_m, section.half_height_m)
            for idx in range(3):
                mins[idx] = min(mins[idx], section.center[idx] - radius)
                maxs[idx] = max(maxs[idx], section.center[idx] + radius)
        return (
            tuple(round(value, 6) for value in mins),
            tuple(round(value, 6) for value in maxs),
        )

    def support_radius(self, direction: Vector3) -> float:
        unit = _unit(direction)
        if _norm(unit) == 0.0:
            return 0.0
        centroid = self.centroid
        support = 0.0
        for section in self.sections:
            local = _sub(section.center, centroid)
            radius = max(section.half_width_m, section.half_height_m)
            axis_term = max(0.0, _dot(unit, local))
            support = max(support, axis_term + radius)
        return round(support, 6)

    def translated(self, offset: Vector3) -> "SweptVolume":
        return SweptVolume(
            sections=tuple(
                SweepSection(
                    center=_add(section.center, offset),
                    tangent=section.tangent,
                    normal=section.normal,
                    binormal=section.binormal,
                    half_width_m=section.half_width_m,
                    half_height_m=section.half_height_m,
                )
                for section in self.sections
            ),
            reference_radius_m=self.reference_radius_m,
            name=self.name,
        )


@dataclass(frozen=True)
class BufferedVolume:
    base_volume: SweptVolume
    velocity: Vector3
    direction: Vector3
    braking_distance_m: float
    latency_distance_m: float
    forward_extension_m: float
    name: str = "buffered_volume"

    @property
    def centroid(self) -> Vector3:
        return self.base_volume.centroid

    def bounding_box(self) -> tuple[Vector3, Vector3]:
        base_min, base_max = self.base_volume.bounding_box()
        forward_offset = _scale(self.direction, self.forward_extension_m)
        return (
            tuple(
                round(min(base_min[idx], base_min[idx] + forward_offset[idx]), 6)
                for idx in range(3)
            ),
            tuple(
                round(max(base_max[idx], base_max[idx] + forward_offset[idx]), 6)
                for idx in range(3)
            ),
        )

    def support_radius(self, direction: Vector3) -> float:
        unit = _unit(direction)
        if _norm(unit) == 0.0:
            return 0.0
        axial_gain = max(0.0, _dot(unit, self.direction)) * self.forward_extension_m
        return round(self.base_volume.support_radius(unit) + axial_gain, 6)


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


def generate_swept_volume(
    morphology: ActuatorMorphology,
    state: ActuatorState,
    *,
    sample_count: int = 17,
) -> SweptVolume:
    family = str(morphology.family)
    if family == "rigid_serial":
        sections = _serial_sections(morphology, state)
    elif family == "spine_sweep":
        sections = _spine_sections(morphology, state, sample_count)
    elif family == "telescoping":
        sections = _telescoping_sections(morphology, state, sample_count)
    else:
        raise ValueError(f"Unsupported morphology family: {family}")
    radius = max(
        0.0,
        max(
            max(section.half_width_m, section.half_height_m)
            for section in sections
        ),
    )
    return SweptVolume(
        sections=tuple(sections),
        reference_radius_m=round(radius, 6),
        name=f"{family}_sweep",
    )


def generate_spatiotemporal_buffer(
    volume: SweptVolume,
    *,
    velocity: Vector3,
    max_deceleration_m_per_s2: float,
    control_latency_s: float,
) -> BufferedVolume:
    speed = _norm(velocity)
    if speed <= 1e-12 or max_deceleration_m_per_s2 <= 0.0:
        return BufferedVolume(
            base_volume=volume,
            velocity=velocity,
            direction=(0.0, 0.0, 0.0),
            braking_distance_m=0.0,
            latency_distance_m=0.0,
            forward_extension_m=0.0,
            name=f"{volume.name}_buffer",
        )
    direction = _unit(velocity)
    braking_distance = (speed * speed) / (2.0 * max_deceleration_m_per_s2)
    latency_distance = speed * max(0.0, float(control_latency_s))
    return BufferedVolume(
        base_volume=volume,
        velocity=velocity,
        direction=direction,
        braking_distance_m=round(braking_distance, 6),
        latency_distance_m=round(latency_distance, 6),
        forward_extension_m=round(braking_distance + latency_distance, 6),
        name=f"{volume.name}_buffer",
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


def _serial_sections(
    morphology: ActuatorMorphology,
    state: ActuatorState,
) -> list[SweepSection]:
    link_lengths = morphology.link_lengths_m or (morphology.spine_length_m,)
    joint_angles = state.q or tuple(0.0 for _ in link_lengths)
    if len(link_lengths) != len(joint_angles):
        raise ValueError("rigid_serial morphology requires one joint angle per link")
    joints: list[Vector3] = [tuple(float(value) for value in state.anchor.position)]
    angle_sum = 0.0
    position = tuple(float(value) for value in state.anchor.position)
    for length, angle in zip(link_lengths, joint_angles, strict=False):
        angle_sum += float(angle)
        offset = (float(length) * math.cos(angle_sum), float(length) * math.sin(angle_sum), 0.0)
        position = _add(position, offset)
        joints.append(position)
    sections: list[SweepSection] = []
    total_length = max(1e-9, sum(float(length) for length in link_lengths))
    traversed = 0.0
    for idx in range(1, len(joints)):
        start = joints[idx - 1]
        end = joints[idx]
        center = _scale(_add(start, end), 0.5)
        tangent = _unit(_sub(end, start))
        traversed += float(link_lengths[idx - 1])
        radius = _interpolate_radius(
            morphology.base_radius_m,
            morphology.tip_radius_m,
            traversed / total_length,
        ) * max(0.2, state.rib_scale)
        normal, binormal = _orthonormal_frame(tangent, state.twist_rad)
        sections.append(
            SweepSection(
                center=center,
                tangent=tangent,
                normal=normal,
                binormal=binormal,
                half_width_m=radius,
                half_height_m=radius,
            )
        )
    if sections:
        first = sections[0]
        last = sections[-1]
        sections.insert(
            0,
            SweepSection(
                center=joints[0],
                tangent=first.tangent,
                normal=first.normal,
                binormal=first.binormal,
                half_width_m=first.half_width_m,
                half_height_m=first.half_height_m,
            ),
        )
        sections.append(
            SweepSection(
                center=joints[-1],
                tangent=last.tangent,
                normal=last.normal,
                binormal=last.binormal,
                half_width_m=last.half_width_m,
                half_height_m=last.half_height_m,
            )
        )
    return sections


def _spine_sections(
    morphology: ActuatorMorphology,
    state: ActuatorState,
    sample_count: int,
) -> list[SweepSection]:
    extension = _clamp(state.q[0] if state.q else 1.0, 0.0, 1.0)
    curvature = float(state.q[1]) if len(state.q) > 1 else 0.0
    length = max(1e-9, morphology.spine_length_m * extension)
    points: list[Vector3] = []
    for idx in range(max(2, sample_count)):
        s = idx / max(1, sample_count - 1)
        if abs(curvature) <= 1e-9:
            local = (length * s, 0.0, 0.0)
        else:
            total_angle = curvature * length
            radius = 1.0 / curvature
            angle = total_angle * s
            local = (radius * math.sin(angle), radius * (1.0 - math.cos(angle)), 0.0)
        points.append(_add(state.anchor.position, local))
    return _sections_from_polyline(points, morphology, state)


def _telescoping_sections(
    morphology: ActuatorMorphology,
    state: ActuatorState,
    sample_count: int,
) -> list[SweepSection]:
    extension = _clamp(state.q[0] if state.q else 1.0, 0.0, 1.0)
    length = max(1e-9, morphology.spine_length_m * extension)
    points = [
        _add(state.anchor.position, (length * idx / max(1, sample_count - 1), 0.0, 0.0))
        for idx in range(max(2, sample_count))
    ]
    return _sections_from_polyline(points, morphology, state)


def _sections_from_polyline(
    points: list[Vector3],
    morphology: ActuatorMorphology,
    state: ActuatorState,
) -> list[SweepSection]:
    sections: list[SweepSection] = []
    path_length = 0.0
    for idx in range(1, len(points)):
        path_length += _norm(_sub(points[idx], points[idx - 1]))
    traversed = 0.0
    for idx in range(1, len(points)):
        start = points[idx - 1]
        end = points[idx]
        segment = _sub(end, start)
        segment_length = _norm(segment)
        if segment_length <= 1e-9:
            continue
        traversed += segment_length
        tangent = _unit(segment)
        center = _scale(_add(start, end), 0.5)
        radius = _interpolate_radius(
            morphology.base_radius_m,
            morphology.tip_radius_m,
            traversed / max(1e-9, path_length),
        ) * max(0.2, state.rib_scale)
        normal, binormal = _orthonormal_frame(tangent, state.twist_rad)
        sections.append(
            SweepSection(
                center=center,
                tangent=tangent,
                normal=normal,
                binormal=binormal,
                half_width_m=radius,
                half_height_m=radius,
            )
        )
    if sections:
        first = sections[0]
        last = sections[-1]
        sections.insert(
            0,
            SweepSection(
                center=points[0],
                tangent=first.tangent,
                normal=first.normal,
                binormal=first.binormal,
                half_width_m=first.half_width_m,
                half_height_m=first.half_height_m,
            ),
        )
        sections.append(
            SweepSection(
                center=points[-1],
                tangent=last.tangent,
                normal=last.normal,
                binormal=last.binormal,
                half_width_m=last.half_width_m,
                half_height_m=last.half_height_m,
            )
        )
    return sections


def _interpolate_radius(base_radius_m: float, tip_radius_m: float, fraction: float) -> float:
    t = _clamp(fraction, 0.0, 1.0)
    return (1.0 - t) * float(base_radius_m) + t * float(tip_radius_m)


def _orthonormal_frame(tangent: Vector3, twist_rad: float) -> tuple[Vector3, Vector3]:
    axis = _unit(tangent)
    reference = (0.0, 0.0, 1.0) if abs(axis[2]) < 0.95 else (0.0, 1.0, 0.0)
    normal = _unit(_cross(reference, axis))
    if _norm(normal) == 0.0:
        normal = (0.0, 1.0, 0.0)
    binormal = _unit(_cross(axis, normal))
    if abs(float(twist_rad)) <= 1e-12:
        return (normal, binormal)
    cos_t = math.cos(float(twist_rad))
    sin_t = math.sin(float(twist_rad))
    twisted_normal = _add(_scale(normal, cos_t), _scale(binormal, sin_t))
    twisted_binormal = _add(_scale(binormal, cos_t), _scale(normal, -sin_t))
    return (_unit(twisted_normal), _unit(twisted_binormal))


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
