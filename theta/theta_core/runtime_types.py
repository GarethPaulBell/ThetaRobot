from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .geometry import (
    ActuatorMorphology as GeometryActuatorMorphology,
    ActuatorState as GeometryActuatorState,
    AnchorState as GeometryAnchorState,
    BufferedVolume,
    SweptVolume,
)


Vector3 = tuple[float, float, float]


@dataclass(frozen=True)
class GeometryDiscretization:
    time_step_s: float = 0.05
    spine_sample_count: int = 17
    occupancy_mode: str = "benchmark"


@dataclass(frozen=True)
class WorkspaceRegion:
    region_id: str
    center: Vector3
    radius_m: float = 0.0


@dataclass(frozen=True)
class WorkspaceState:
    workspace_id: str
    workspace_type: str
    bounds_min: Vector3
    bounds_max: Vector3
    sources: tuple[WorkspaceRegion, ...]
    destinations: tuple[WorkspaceRegion, ...]
    obstacles: tuple[dict[str, Any], ...] = tuple()
    discretization: GeometryDiscretization = field(default_factory=GeometryDiscretization)

    @property
    def span_m(self) -> Vector3:
        return tuple(
            round(self.bounds_max[idx] - self.bounds_min[idx], 6)
            for idx in range(3)
        )


@dataclass(frozen=True)
class TaskInstance:
    task_id: str
    pick_point: Vector3
    place_point: Vector3
    pick_region_id: str = "source"
    place_region_id: str = "destination"
    scene_id: str = "scene_base"
    scene_obstacles: tuple[dict[str, Any], ...] = tuple()
    object_mass_kg: float = 0.0
    object_diameter_m: float = 0.0
    settle_time_s: float = 0.0
    service_jitter_s: float = 0.0


@dataclass(frozen=True)
class ActuatorState:
    internal_state: tuple[float, ...] = tuple()
    anchor_position: Vector3 = (0.0, 0.0, 0.0)
    anchor_velocity: Vector3 = (0.0, 0.0, 0.0)
    normal_force: Vector3 = (0.0, 0.0, -100.0)
    traction_mu: float = 0.5
    max_deceleration_m_per_s2: float = 4.0
    control_latency_s: float = 0.0
    twist_rad: float = 0.0
    rib_scale: float = 1.0
    timestamp_s: float = 0.0

    def to_geometry_anchor_state(self) -> GeometryAnchorState:
        return GeometryAnchorState(
            position=self.anchor_position,
            velocity=self.anchor_velocity,
            normal_force=self.normal_force,
            traction_mu=self.traction_mu,
            max_deceleration_m_per_s2=self.max_deceleration_m_per_s2,
            control_latency_s=self.control_latency_s,
        )

    def to_geometry_state(self) -> GeometryActuatorState:
        return GeometryActuatorState(
            q=self.internal_state,
            anchor=self.to_geometry_anchor_state(),
            twist_rad=self.twist_rad,
            rib_scale=self.rib_scale,
            timestamp_s=self.timestamp_s,
        )


@dataclass(frozen=True)
class ActuatorGeometry:
    actuator_id: str
    family: str
    morphology_family: str
    anchor_type: str
    morphology: GeometryActuatorMorphology
    swept_volume: SweptVolume
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BufferedOccupancy:
    actuator_id: str
    base_volume: SweptVolume
    buffer: BufferedVolume
    timestamp_s: float = 0.0

    def bounding_box(self) -> tuple[Vector3, Vector3]:
        return self.buffer.bounding_box()


@dataclass(frozen=True)
class TrajectorySegment:
    segment_id: str
    archetype: str
    start_time_s: float
    end_time_s: float
    waypoints: tuple[Vector3, ...]
    buffered_occupancy: BufferedOccupancy | None = None


@dataclass(frozen=True)
class ReservationWindow:
    reservation_id: str
    actuator_id: str
    zone: str
    start_time_s: float
    end_time_s: float
    buffered_occupancy: BufferedOccupancy | None = None


@dataclass(frozen=True)
class ActuatorRuntime:
    actuator_id: str
    anchor_type: str
    end_effector_type: str
    payload_max_kg: float
    state: ActuatorState
    geometry: ActuatorGeometry
    buffered_occupancy: BufferedOccupancy
    dynamic_limits: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class MachineRuntime:
    machine_id: str
    family: str
    workspace: WorkspaceState
    actuators: tuple[ActuatorRuntime, ...]
    coordination_mode: str
    overlap_graph: tuple[tuple[str, str], ...]
    metadata: dict[str, Any] = field(default_factory=dict)

    def primary_actuator(self, index: int = 0) -> ActuatorRuntime:
        return self.actuators[index]


def task_instance_to_mapping(task: TaskInstance) -> dict[str, Any]:
    return {
        "pick": (float(task.pick_point[0]), float(task.pick_point[1])),
        "place": (float(task.place_point[0]), float(task.place_point[1])),
        "pick_height_m": float(task.pick_point[2]),
        "place_height_m": float(task.place_point[2]),
        "diameter_mm": round(1000.0 * float(task.object_diameter_m), 6),
        "mass_g": round(1000.0 * float(task.object_mass_kg), 6),
        "settle_time_s": float(task.settle_time_s),
        "service_jitter": float(task.service_jitter_s),
    }
