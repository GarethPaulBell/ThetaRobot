from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

from .runtime_types import MachineRuntime, TaskInstance, WorkspaceState


Vector3 = tuple[float, float, float]


@dataclass(frozen=True)
class SceneObstacle:
    obstacle_id: str
    obstacle_type: str
    center: Vector3
    radius_m: float
    half_extents_m: Vector3 = (0.0, 0.0, 0.0)

    @property
    def reference_radius_m(self) -> float:
        if self.obstacle_type in {"box", "aabb", "cuboid"}:
            hx, hy, hz = self.half_extents_m
            return 0.5 * math.sqrt((2.0 * hx) ** 2 + (2.0 * hy) ** 2 + (2.0 * hz) ** 2)
        return self.radius_m


@dataclass(frozen=True)
class SceneVariant:
    scene_id: str
    preset_name: str
    state_label: str
    obstacles: tuple[dict[str, Any], ...]
    source_offset_m: Vector3 = (0.0, 0.0, 0.0)
    destination_offset_m: Vector3 = (0.0, 0.0, 0.0)


@dataclass(frozen=True)
class SimulationConstraintSet:
    scene_id: str
    workspace_bounds_min: Vector3
    workspace_bounds_max: Vector3
    clearance_margin_m: float
    corridor_margin_m: float
    carried_object_radius_m: float
    obstacles: tuple[SceneObstacle, ...]


@dataclass(frozen=True)
class SceneClearanceResult:
    margin_m: float
    blocking_obstacle_id: str | None
    blocking_obstacle_type: str | None


def scene_realism_settings(task_model: dict[str, Any]) -> dict[str, float | int | bool]:
    cfg = task_model.get("scene_realism", {})
    if not isinstance(cfg, dict):
        cfg = {}
    return {
        "enabled": bool(cfg.get("enabled", False)),
        "scene_variant_count": max(1, int(cfg.get("scene_variant_count", 1))),
        "benchmark_scene_presets": tuple(str(item) for item in cfg.get("benchmark_scene_presets", ["scene_base"])),
        "max_tasks_per_scene": max(1, int(cfg.get("max_tasks_per_scene", 4))),
        "synthetic_obstacle_radius_scale": float(cfg.get("synthetic_obstacle_radius_scale", 0.08)),
        "synthetic_obstacle_lateral_offset_scale": float(cfg.get("synthetic_obstacle_lateral_offset_scale", 0.18)),
        "obstacle_clearance_margin_m": float(cfg.get("obstacle_clearance_margin_m", 0.03)),
        "obstacle_height_fraction": float(cfg.get("obstacle_height_fraction", 0.32)),
        "source_state_offsets_m": tuple(tuple(float(value) for value in item[:3]) for item in cfg.get("source_state_offsets_m", [[0.0, 0.0, 0.0]])),
        "destination_state_offsets_m": tuple(tuple(float(value) for value in item[:3]) for item in cfg.get("destination_state_offsets_m", [[0.0, 0.0, 0.0]])),
    }


def sample_scene_variants(
    task_model: dict[str, Any],
    workspace: WorkspaceState | None,
) -> tuple[SceneVariant, ...]:
    base_obstacles = tuple(
        _serialize_obstacle(_normalize_obstacle(item, idx))
        for idx, item in enumerate((workspace.obstacles if workspace else ()))
    )
    variants = [SceneVariant(scene_id="scene_base", preset_name="scene_base", state_label="steady", obstacles=base_obstacles)]
    settings = scene_realism_settings(task_model)
    if not bool(settings["enabled"]) or workspace is None:
        return tuple(variants)

    max_variant_count = int(settings["scene_variant_count"])
    presets = [
        str(preset_name)
        for preset_name in settings["benchmark_scene_presets"]
        if str(preset_name) != "scene_base"
    ]
    source_offsets = list(settings["source_state_offsets_m"])
    destination_offsets = list(settings["destination_state_offsets_m"])
    preset_variant_groups: list[tuple[SceneVariant, ...]] = []
    for preset_idx, preset_name in enumerate(presets):
        preset_variant_groups.append(
            _preset_scene_variants(
                workspace=workspace,
                preset_name=str(preset_name),
                preset_index=preset_idx,
                settings=settings,
                base_obstacles=base_obstacles,
                source_offsets=source_offsets,
                destination_offsets=destination_offsets,
            )
        )

    # Cover each named preset once before spending budget on extra occupancy
    # states. This keeps the benchmark scene ensemble broad even when the
    # configured variant count is small.
    for preset_idx, scene_variants in enumerate(preset_variant_groups):
        preferred_index = min(preset_idx, len(scene_variants) - 1)
        variants.append(scene_variants[preferred_index])
        if len(variants) >= max_variant_count:
            return tuple(variants[:max_variant_count])

    for scene_variants in preset_variant_groups:
        for variant in scene_variants:
            if any(existing.scene_id == variant.scene_id for existing in variants):
                continue
            variants.append(variant)
            if len(variants) >= max_variant_count:
                return tuple(variants[:max_variant_count])
    return tuple(variants[:max_variant_count])


def _preset_scene_variants(
    *,
    workspace: WorkspaceState,
    preset_name: str,
    preset_index: int,
    settings: dict[str, float | int | bool],
    base_obstacles: tuple[dict[str, Any], ...],
    source_offsets: list[Vector3],
    destination_offsets: list[Vector3],
) -> tuple[SceneVariant, ...]:
    variants: list[SceneVariant] = []
    occupancy_labels = ("steady", "source_loaded", "destination_loaded")
    for state_index, state_label in enumerate(occupancy_labels):
        source_offset = source_offsets[min(state_index, len(source_offsets) - 1)] if source_offsets else (0.0, 0.0, 0.0)
        destination_offset = destination_offsets[min(state_index, len(destination_offsets) - 1)] if destination_offsets else (0.0, 0.0, 0.0)
        obstacles = list(base_obstacles)
        for extra_idx, obstacle in enumerate(_preset_obstacles(workspace, preset_name, preset_index, settings)):
            shifted = _shift_obstacle_for_state(obstacle, state_label, extra_idx, settings)
            obstacles.append(_serialize_obstacle(shifted))
        scene_id = f"{preset_name}__{state_label}"
        variants.append(
            SceneVariant(
                scene_id=scene_id,
                preset_name=preset_name,
                state_label=state_label,
                obstacles=tuple(obstacles),
                source_offset_m=source_offset,
                destination_offset_m=destination_offset,
            )
        )
    return tuple(variants)


def _preset_obstacles(
    workspace: WorkspaceState,
    preset_name: str,
    preset_index: int,
    settings: dict[str, float | int | bool],
) -> tuple[SceneObstacle, ...]:
    if preset_name == "scene_base":
        return tuple()
    if preset_name == "cluttered_lane":
        return (
            _synthetic_scene_obstacle(workspace, max(1, preset_index + 1), settings),
            _secondary_scene_obstacle(workspace, preset_index, settings, y_bias=-1.0),
        )
    if preset_name == "asymmetric_lane":
        return (
            _secondary_scene_obstacle(workspace, preset_index, settings, y_bias=1.0),
        )
    if preset_name == "stress":
        return (
            _synthetic_scene_obstacle(workspace, max(1, preset_index + 1), settings),
            _secondary_scene_obstacle(workspace, preset_index, settings, y_bias=1.0),
            _secondary_scene_obstacle(workspace, preset_index + 1, settings, y_bias=-1.0),
        )
    return (
        _synthetic_scene_obstacle(workspace, max(1, preset_index + 1), settings),
    )


def _secondary_scene_obstacle(
    workspace: WorkspaceState,
    variant_index: int,
    settings: dict[str, float | int | bool],
    *,
    y_bias: float,
) -> SceneObstacle:
    span = workspace.span_m
    radius = max(0.04, 0.8 * float(settings["synthetic_obstacle_radius_scale"]) * max(0.1, min(span[0], span[1])))
    center = (
        float(workspace.bounds_min[0]) + 0.3 * span[0] + 0.1 * variant_index,
        max(
            float(workspace.bounds_min[1]) + radius,
            min(float(workspace.bounds_max[1]) - radius, float(workspace.bounds_min[1]) + 0.5 * span[1] + y_bias * 0.18 * span[1]),
        ),
        float(workspace.bounds_min[2]) + 0.45 * span[2],
    )
    return SceneObstacle(
        obstacle_id=f"secondary_scene_obstacle_{variant_index:02d}_{'p' if y_bias >= 0 else 'n'}",
        obstacle_type="sphere",
        center=center,
        radius_m=radius,
    )


def _shift_obstacle_for_state(
    obstacle: SceneObstacle | None,
    state_label: str,
    obstacle_index: int,
    settings: dict[str, float | int | bool],
) -> SceneObstacle:
    if obstacle is None:
        return SceneObstacle(
            obstacle_id=f"state_placeholder_{obstacle_index:02d}",
            obstacle_type="sphere",
            center=(0.0, 0.0, 0.0),
            radius_m=0.0,
        )
    if state_label == "steady":
        return obstacle
    lateral_shift = float(settings["synthetic_obstacle_lateral_offset_scale"]) * (0.1 + 0.03 * obstacle_index)
    if state_label == "source_loaded":
        center = (obstacle.center[0] - 0.05, obstacle.center[1] + lateral_shift, obstacle.center[2])
    else:
        center = (obstacle.center[0] + 0.05, obstacle.center[1] - lateral_shift, obstacle.center[2])
    return SceneObstacle(
        obstacle_id=f"{obstacle.obstacle_id}__{state_label}",
        obstacle_type=obstacle.obstacle_type,
        center=center,
        radius_m=obstacle.radius_m,
    )


def build_simulation_constraints(
    machine: MachineRuntime,
    task: TaskInstance,
    task_model: dict[str, Any],
) -> SimulationConstraintSet:
    settings = scene_realism_settings(task_model)
    raw_obstacles = task.scene_obstacles or tuple(dict(item) for item in machine.workspace.obstacles)
    obstacles = tuple(
        _normalize_obstacle(item, idx)
        for idx, item in enumerate(raw_obstacles)
    )
    return SimulationConstraintSet(
        scene_id=str(task.scene_id),
        workspace_bounds_min=machine.workspace.bounds_min,
        workspace_bounds_max=machine.workspace.bounds_max,
        clearance_margin_m=float(settings["obstacle_clearance_margin_m"]),
        corridor_margin_m=float(task_model.get("native_feasibility", {}).get("corridor_margin_m", 0.02)),
        carried_object_radius_m=max(0.01, 0.5 * float(task.object_diameter_m)),
        obstacles=obstacles,
    )


def point_clear_of_scene(
    point: Vector3,
    constraints: SimulationConstraintSet,
    *,
    extra_radius_m: float = 0.0,
) -> bool:
    return point_scene_clearance_details(
        point,
        constraints,
        extra_radius_m=extra_radius_m,
    ).margin_m >= 0.0


def point_scene_clearance_details(
    point: Vector3,
    constraints: SimulationConstraintSet,
    *,
    extra_radius_m: float = 0.0,
) -> SceneClearanceResult:
    if not _point_inside_bounds(point, constraints.workspace_bounds_min, constraints.workspace_bounds_max):
        return SceneClearanceResult(
            margin_m=float("-inf"),
            blocking_obstacle_id="workspace_bounds",
            blocking_obstacle_type="workspace_bounds",
        )
    required_clearance = (
        float(constraints.carried_object_radius_m)
        + float(constraints.clearance_margin_m)
        + max(0.0, float(extra_radius_m))
    )
    min_margin = float("inf")
    blocking_id: str | None = None
    blocking_type: str | None = None
    for obstacle in constraints.obstacles:
        margin = _point_obstacle_clearance(point, obstacle) - required_clearance
        if margin < min_margin:
            min_margin = margin
            blocking_id = obstacle.obstacle_id
            blocking_type = obstacle.obstacle_type
    if min_margin == float("inf"):
        min_margin = float(constraints.clearance_margin_m)
    return SceneClearanceResult(
        margin_m=float(min_margin),
        blocking_obstacle_id=blocking_id,
        blocking_obstacle_type=blocking_type,
    )


def polyline_scene_clearance_margin(
    waypoints: tuple[Vector3, ...],
    constraints: SimulationConstraintSet,
    *,
    extra_radius_m: float = 0.0,
) -> float:
    return polyline_scene_clearance_details(
        waypoints,
        constraints,
        extra_radius_m=extra_radius_m,
    ).margin_m


def polyline_scene_clearance_details(
    waypoints: tuple[Vector3, ...],
    constraints: SimulationConstraintSet,
    *,
    extra_radius_m: float = 0.0,
) -> SceneClearanceResult:
    required_clearance = (
        float(constraints.carried_object_radius_m)
        + float(constraints.clearance_margin_m)
        + max(0.0, float(extra_radius_m))
    )
    min_margin = float("inf")
    for point in waypoints:
        if not _point_inside_bounds(point, constraints.workspace_bounds_min, constraints.workspace_bounds_max):
            return SceneClearanceResult(
                margin_m=float("-inf"),
                blocking_obstacle_id="workspace_bounds",
                blocking_obstacle_type="workspace_bounds",
            )
    blocking_id: str | None = None
    blocking_type: str | None = None
    for obstacle in constraints.obstacles:
        for start, end in zip(waypoints[:-1], waypoints[1:]):
            distance = _segment_obstacle_clearance(start, end, obstacle)
            margin = distance - required_clearance
            if margin < min_margin:
                min_margin = margin
                blocking_id = obstacle.obstacle_id
                blocking_type = obstacle.obstacle_type
    if min_margin == float("inf"):
        min_margin = float(constraints.clearance_margin_m)
    return SceneClearanceResult(
        margin_m=float(min_margin),
        blocking_obstacle_id=blocking_id,
        blocking_obstacle_type=blocking_type,
    )


def machine_fits_workspace(machine: MachineRuntime, *, margin_m: float = 0.0) -> bool:
    span = machine.workspace.span_m
    margin = max(0.0, float(margin_m))
    return span[0] > margin and span[1] > margin and span[2] > margin


def _synthetic_scene_obstacle(
    workspace: WorkspaceState,
    variant_index: int,
    settings: dict[str, float | int | bool],
) -> SceneObstacle | None:
    if not workspace.sources or not workspace.destinations:
        return None
    source = workspace.sources[0].center
    destination = workspace.destinations[0].center
    span = workspace.span_m
    midpoint = (
        0.5 * (float(source[0]) + float(destination[0])),
        0.5 * (float(source[1]) + float(destination[1])),
        0.5 * (float(source[2]) + float(destination[2])),
    )
    lateral_sign = -1.0 if variant_index % 2 else 1.0
    lateral_offset = lateral_sign * float(settings["synthetic_obstacle_lateral_offset_scale"]) * max(0.05, span[1])
    radius = max(0.05, float(settings["synthetic_obstacle_radius_scale"]) * max(0.1, min(span[0], span[1])))
    obstacle_z = min(
        float(workspace.bounds_max[2]) - radius,
        max(float(source[2]), float(destination[2])) + float(settings["obstacle_height_fraction"]) * max(0.08, span[2]),
    )
    center = (
        midpoint[0],
        max(float(workspace.bounds_min[1]) + radius, min(float(workspace.bounds_max[1]) - radius, midpoint[1] + lateral_offset)),
        max(float(workspace.bounds_min[2]) + radius, obstacle_z),
    )
    return SceneObstacle(
        obstacle_id=f"synthetic_scene_obstacle_{variant_index:02d}",
        obstacle_type="sphere",
        center=center,
        radius_m=radius,
    )


def _normalize_obstacle(raw: Any, index: int) -> SceneObstacle:
    if isinstance(raw, SceneObstacle):
        return raw
    if not isinstance(raw, dict):
        return SceneObstacle(
            obstacle_id=f"obstacle_{index:02d}",
            obstacle_type="sphere",
            center=(0.0, 0.0, 0.0),
            radius_m=0.0,
        )
    obstacle_type = str(raw.get("type", "sphere"))
    obstacle_id = str(raw.get("id", f"obstacle_{index:02d}"))
    if obstacle_type == "sphere":
        center = _raw_center(raw)
        radius = max(0.0, float(raw.get("radius_m", raw.get("radius", 0.0))))
        return SceneObstacle(obstacle_id=obstacle_id, obstacle_type="sphere", center=center, radius_m=radius)

    bounds = raw.get("bounds", {})
    if isinstance(bounds, dict):
        center = (
            float(bounds.get("x_center", raw.get("x_center", 0.0))),
            float(bounds.get("y_center", raw.get("y_center", 0.0))),
            float(bounds.get("z_center", raw.get("z_center", 0.0))),
        )
        x_size = float(bounds.get("x_size_m", bounds.get("x_size", 0.0)))
        y_size = float(bounds.get("y_size_m", bounds.get("y_size", 0.0)))
        z_size = float(bounds.get("z_size_m", bounds.get("z_size", 0.0)))
        half_extents = (0.5 * x_size, 0.5 * y_size, 0.5 * z_size)
        radius = 0.5 * math.sqrt(x_size * x_size + y_size * y_size + z_size * z_size)
        if obstacle_type in {"box", "aabb", "cuboid"}:
            return SceneObstacle(
                obstacle_id=obstacle_id,
                obstacle_type=obstacle_type,
                center=center,
                radius_m=radius,
                half_extents_m=half_extents,
            )
        return SceneObstacle(obstacle_id=obstacle_id, obstacle_type=obstacle_type, center=center, radius_m=radius)

    return SceneObstacle(
        obstacle_id=obstacle_id,
        obstacle_type=obstacle_type,
        center=_raw_center(raw),
        radius_m=max(0.0, float(raw.get("radius_m", raw.get("radius", 0.0)))),
    )


def _serialize_obstacle(obstacle: SceneObstacle) -> dict[str, Any]:
    payload = {
        "id": obstacle.obstacle_id,
        "type": obstacle.obstacle_type,
        "center": [round(float(value), 6) for value in obstacle.center],
        "radius_m": round(float(obstacle.radius_m), 6),
    }
    if obstacle.obstacle_type in {"box", "aabb", "cuboid"}:
        payload["half_extents_m"] = [round(float(value), 6) for value in obstacle.half_extents_m]
    return payload


def _raw_center(raw: dict[str, Any]) -> Vector3:
    center = raw.get("center")
    if isinstance(center, (list, tuple)) and len(center) == 3:
        return (float(center[0]), float(center[1]), float(center[2]))
    bounds = raw.get("bounds", {})
    if isinstance(bounds, dict):
        return (
            float(bounds.get("x_center", raw.get("x_center", 0.0))),
            float(bounds.get("y_center", raw.get("y_center", 0.0))),
            float(bounds.get("z_center", raw.get("z_center", 0.0))),
        )
    return (
        float(raw.get("x_center", 0.0)),
        float(raw.get("y_center", 0.0)),
        float(raw.get("z_center", 0.0)),
    )


def _point_inside_bounds(point: Vector3, bounds_min: Vector3, bounds_max: Vector3) -> bool:
    return all(
        float(bounds_min[idx]) - 1e-9 <= float(point[idx]) <= float(bounds_max[idx]) + 1e-9
        for idx in range(3)
    )


def _distance3(left: Vector3, right: Vector3) -> float:
    dx = float(left[0]) - float(right[0])
    dy = float(left[1]) - float(right[1])
    dz = float(left[2]) - float(right[2])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def _point_obstacle_clearance(point: Vector3, obstacle: SceneObstacle) -> float:
    if obstacle.obstacle_type in {"box", "aabb", "cuboid"}:
        return _point_to_aabb_clearance(point, obstacle.center, obstacle.half_extents_m)
    return _distance3(point, obstacle.center) - obstacle.radius_m


def _segment_obstacle_clearance(start: Vector3, end: Vector3, obstacle: SceneObstacle) -> float:
    if obstacle.obstacle_type in {"box", "aabb", "cuboid"}:
        return _segment_to_aabb_clearance(start, end, obstacle.center, obstacle.half_extents_m)
    return _point_to_segment_distance(obstacle.center, start, end) - obstacle.radius_m


def _point_to_aabb_clearance(point: Vector3, center: Vector3, half_extents: Vector3) -> float:
    dx = max(abs(float(point[0]) - float(center[0])) - float(half_extents[0]), 0.0)
    dy = max(abs(float(point[1]) - float(center[1])) - float(half_extents[1]), 0.0)
    dz = max(abs(float(point[2]) - float(center[2])) - float(half_extents[2]), 0.0)
    outside_distance = math.sqrt(dx * dx + dy * dy + dz * dz)
    if outside_distance > 0.0:
        return outside_distance
    inside_dx = float(half_extents[0]) - abs(float(point[0]) - float(center[0]))
    inside_dy = float(half_extents[1]) - abs(float(point[1]) - float(center[1]))
    inside_dz = float(half_extents[2]) - abs(float(point[2]) - float(center[2]))
    return -min(inside_dx, inside_dy, inside_dz)


def _segment_to_aabb_clearance(start: Vector3, end: Vector3, center: Vector3, half_extents: Vector3) -> float:
    min_clearance = float("inf")
    sample_count = 17
    for idx in range(sample_count):
        t = idx / max(1, sample_count - 1)
        point = (
            float(start[0]) + (float(end[0]) - float(start[0])) * t,
            float(start[1]) + (float(end[1]) - float(start[1])) * t,
            float(start[2]) + (float(end[2]) - float(start[2])) * t,
        )
        min_clearance = min(min_clearance, _point_to_aabb_clearance(point, center, half_extents))
    return min_clearance


def _point_to_segment_distance(point: Vector3, start: Vector3, end: Vector3) -> float:
    seg_x = float(end[0]) - float(start[0])
    seg_y = float(end[1]) - float(start[1])
    seg_z = float(end[2]) - float(start[2])
    seg_norm_sq = seg_x * seg_x + seg_y * seg_y + seg_z * seg_z
    if seg_norm_sq <= 1e-12:
        return _distance3(point, start)
    t = (
        (float(point[0]) - float(start[0])) * seg_x
        + (float(point[1]) - float(start[1])) * seg_y
        + (float(point[2]) - float(start[2])) * seg_z
    ) / seg_norm_sq
    t = max(0.0, min(1.0, t))
    closest = (
        float(start[0]) + t * seg_x,
        float(start[1]) + t * seg_y,
        float(start[2]) + t * seg_z,
    )
    return _distance3(point, closest)
