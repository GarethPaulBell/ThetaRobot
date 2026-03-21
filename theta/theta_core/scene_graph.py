from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

from .runtime_types import MachineRuntime, TaskInstance, WorkspaceState


Vector3 = tuple[float, float, float]
Vector2 = tuple[float, float]
_SIMPLE_GEOMETRY_TYPES = {"sphere", "box", "aabb", "cuboid"}


@dataclass(frozen=True)
class SceneObstacle:
    obstacle_id: str
    obstacle_type: str
    center: Vector3
    radius_m: float = 0.0
    half_extents_m: Vector3 = (0.0, 0.0, 0.0)
    start_point: Vector3 = (0.0, 0.0, 0.0)
    end_point: Vector3 = (0.0, 0.0, 0.0)
    polygon_vertices_xy: tuple[Vector2, ...] = tuple()
    z_min_m: float = 0.0
    z_max_m: float = 0.0
    children: tuple["SceneObstacle", ...] = tuple()

    @property
    def reference_radius_m(self) -> float:
        if self.obstacle_type in {"box", "aabb", "cuboid"}:
            hx, hy, hz = self.half_extents_m
            return 0.5 * math.sqrt((2.0 * hx) ** 2 + (2.0 * hy) ** 2 + (2.0 * hz) ** 2)
        if self.obstacle_type == "capsule":
            return 0.5 * _distance3(self.start_point, self.end_point) + self.radius_m
        if self.obstacle_type == "polygon_prism":
            radial = max(
                (
                    math.sqrt((float(vertex[0]) - float(self.center[0])) ** 2 + (float(vertex[1]) - float(self.center[1])) ** 2)
                    for vertex in self.polygon_vertices_xy
                ),
                default=0.0,
            )
            return math.sqrt(radial * radial + (0.5 * (self.z_max_m - self.z_min_m)) ** 2)
        if self.obstacle_type == "compound":
            return max(
                (
                    _distance3(self.center, child.center) + child.reference_radius_m
                    for child in self.children
                ),
                default=0.0,
            )
        return self.radius_m

    @property
    def uses_generalized_geometry(self) -> bool:
        return self.obstacle_type not in _SIMPLE_GEOMETRY_TYPES or any(
            child.uses_generalized_geometry for child in self.children
        )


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
    generalized_geometry_active: bool = False
    generalized_object_count: int = 0


@dataclass(frozen=True)
class SceneClearanceResult:
    margin_m: float
    blocking_obstacle_id: str | None
    blocking_obstacle_type: str | None


def scene_realism_settings(task_model: dict[str, Any]) -> dict[str, Any]:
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
        "source_state_offsets_m": tuple(
            tuple(float(value) for value in item[:3])
            for item in cfg.get("source_state_offsets_m", [[0.0, 0.0, 0.0]])
        ),
        "destination_state_offsets_m": tuple(
            tuple(float(value) for value in item[:3])
            for item in cfg.get("destination_state_offsets_m", [[0.0, 0.0, 0.0]])
        ),
        "generalized_geometry_active": bool(cfg.get("generalized_geometry_active", False)),
        "supported_geometry_types": tuple(
            str(item)
            for item in cfg.get(
                "supported_geometry_types",
                ["sphere", "box", "capsule", "polygon_prism", "compound"],
            )
        ),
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


def generalized_scene_geometry_active(task_model: dict[str, Any]) -> bool:
    settings = scene_realism_settings(task_model)
    return bool(settings["enabled"]) and bool(settings["generalized_geometry_active"])


def build_simulation_constraints(
    machine: MachineRuntime,
    task: TaskInstance,
    task_model: dict[str, Any],
) -> SimulationConstraintSet:
    settings = scene_realism_settings(task_model)
    raw_obstacles = task.scene_obstacles or tuple(dict(item) for item in machine.workspace.obstacles)
    obstacles = tuple(_normalize_obstacle(item, idx) for idx, item in enumerate(raw_obstacles))
    generalized_count = sum(1 for obstacle in obstacles if obstacle.uses_generalized_geometry)
    return SimulationConstraintSet(
        scene_id=str(task.scene_id),
        workspace_bounds_min=machine.workspace.bounds_min,
        workspace_bounds_max=machine.workspace.bounds_max,
        clearance_margin_m=float(settings["obstacle_clearance_margin_m"]),
        corridor_margin_m=float(task_model.get("native_feasibility", {}).get("corridor_margin_m", 0.02)),
        carried_object_radius_m=max(0.01, 0.5 * float(task.object_diameter_m)),
        obstacles=obstacles,
        generalized_geometry_active=bool(settings["generalized_geometry_active"]) and generalized_count > 0,
        generalized_object_count=int(generalized_count),
    )


def point_clear_of_scene(
    point: Vector3,
    constraints: SimulationConstraintSet,
    *,
    extra_radius_m: float = 0.0,
) -> bool:
    return point_scene_clearance_details(point, constraints, extra_radius_m=extra_radius_m).margin_m >= 0.0


def point_scene_clearance_details(
    point: Vector3,
    constraints: SimulationConstraintSet,
    *,
    extra_radius_m: float = 0.0,
) -> SceneClearanceResult:
    if not _point_inside_bounds(point, constraints.workspace_bounds_min, constraints.workspace_bounds_max):
        return SceneClearanceResult(float("-inf"), "workspace_bounds", "workspace_bounds")
    required_clearance = (
        float(constraints.carried_object_radius_m)
        + float(constraints.clearance_margin_m)
        + max(0.0, float(extra_radius_m))
    )
    min_margin = float("inf")
    blocking_id: str | None = None
    blocking_type: str | None = None
    for obstacle in constraints.obstacles:
        margin, obstacle_id, obstacle_type = _point_obstacle_clearance(point, obstacle)
        margin -= required_clearance
        if margin < min_margin:
            min_margin = margin
            blocking_id = obstacle_id
            blocking_type = obstacle_type
    if min_margin == float("inf"):
        min_margin = float(constraints.clearance_margin_m)
    return SceneClearanceResult(float(min_margin), blocking_id, blocking_type)


def polyline_scene_clearance_margin(
    waypoints: tuple[Vector3, ...],
    constraints: SimulationConstraintSet,
    *,
    extra_radius_m: float = 0.0,
) -> float:
    return polyline_scene_clearance_details(waypoints, constraints, extra_radius_m=extra_radius_m).margin_m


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
    for point in waypoints:
        if not _point_inside_bounds(point, constraints.workspace_bounds_min, constraints.workspace_bounds_max):
            return SceneClearanceResult(float("-inf"), "workspace_bounds", "workspace_bounds")
    min_margin = float("inf")
    blocking_id: str | None = None
    blocking_type: str | None = None
    for obstacle in constraints.obstacles:
        for start, end in zip(waypoints[:-1], waypoints[1:]):
            distance, obstacle_id, obstacle_type = _segment_obstacle_clearance(start, end, obstacle)
            margin = distance - required_clearance
            if margin < min_margin:
                min_margin = margin
                blocking_id = obstacle_id
                blocking_type = obstacle_type
    if min_margin == float("inf"):
        min_margin = float(constraints.clearance_margin_m)
    return SceneClearanceResult(float(min_margin), blocking_id, blocking_type)


def machine_fits_workspace(machine: MachineRuntime, *, margin_m: float = 0.0) -> bool:
    span = machine.workspace.span_m
    margin = max(0.0, float(margin_m))
    return span[0] > margin and span[1] > margin and span[2] > margin


def _preset_scene_variants(
    *,
    workspace: WorkspaceState,
    preset_name: str,
    preset_index: int,
    settings: dict[str, Any],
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
    settings: dict[str, Any],
) -> tuple[SceneObstacle, ...]:
    if preset_name == "scene_base":
        return tuple()
    if preset_name == "cluttered_lane":
        return (
            _capsule_lane_barrier(workspace, preset_index, settings),
            _secondary_scene_obstacle(workspace, preset_index, settings, y_bias=-1.0),
        )
    if preset_name == "asymmetric_lane":
        return (
            _polygon_prism_gate(workspace, preset_index, settings, y_bias=1.0),
        )
    if preset_name == "stress":
        return (
            _compound_lane_chicane(workspace, preset_index, settings),
            _secondary_scene_obstacle(workspace, preset_index + 1, settings, y_bias=-1.0),
        )
    return (_synthetic_scene_obstacle(workspace, max(1, preset_index + 1), settings),)


def _synthetic_scene_obstacle(
    workspace: WorkspaceState,
    variant_index: int,
    settings: dict[str, Any],
) -> SceneObstacle:
    if not workspace.sources or not workspace.destinations:
        return SceneObstacle(f"synthetic_scene_obstacle_{variant_index:02d}", "sphere", (0.0, 0.0, 0.0), 0.0)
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
    return SceneObstacle(f"synthetic_scene_obstacle_{variant_index:02d}", "sphere", center, radius)


def _secondary_scene_obstacle(
    workspace: WorkspaceState,
    variant_index: int,
    settings: dict[str, Any],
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


def _capsule_lane_barrier(workspace: WorkspaceState, preset_index: int, settings: dict[str, Any]) -> SceneObstacle:
    span = workspace.span_m
    mid_x = float(workspace.bounds_min[0]) + 0.52 * span[0]
    mid_y = float(workspace.bounds_min[1]) + 0.48 * span[1]
    z_level = float(workspace.bounds_min[2]) + 0.42 * span[2]
    dx = 0.12 * span[0]
    dy = 0.08 * span[1] + 0.01 * preset_index
    radius = max(0.035, 0.55 * float(settings["synthetic_obstacle_radius_scale"]) * min(span[0], span[1]))
    return SceneObstacle(
        obstacle_id=f"capsule_lane_barrier_{preset_index:02d}",
        obstacle_type="capsule",
        center=(mid_x, mid_y, z_level),
        radius_m=radius,
        start_point=(mid_x - dx, mid_y - dy, z_level),
        end_point=(mid_x + dx, mid_y + dy, z_level),
    )


def _polygon_prism_gate(
    workspace: WorkspaceState,
    preset_index: int,
    settings: dict[str, Any],
    *,
    y_bias: float,
) -> SceneObstacle:
    span = workspace.span_m
    cx = float(workspace.bounds_min[0]) + 0.42 * span[0] + 0.03 * preset_index
    cy = float(workspace.bounds_min[1]) + 0.5 * span[1] + y_bias * 0.16 * span[1]
    width_x = 0.12 * span[0]
    width_y = 0.09 * span[1]
    vertices = (
        (cx - width_x, cy - 0.45 * width_y),
        (cx + 0.2 * width_x, cy - 0.55 * width_y),
        (cx + width_x, cy),
        (cx + 0.15 * width_x, cy + 0.55 * width_y),
        (cx - 0.9 * width_x, cy + 0.35 * width_y),
    )
    z_min = float(workspace.bounds_min[2]) + 0.16 * span[2]
    z_max = z_min + max(0.12, 0.2 * span[2])
    center = (cx, cy, 0.5 * (z_min + z_max))
    radius = max(math.dist(vertices[0], (cx, cy)), *(math.dist(vertex, (cx, cy)) for vertex in vertices[1:]))
    return SceneObstacle(
        obstacle_id=f"polygon_prism_gate_{preset_index:02d}_{'p' if y_bias >= 0 else 'n'}",
        obstacle_type="polygon_prism",
        center=center,
        radius_m=radius,
        polygon_vertices_xy=tuple((float(x), float(y)) for x, y in vertices),
        z_min_m=z_min,
        z_max_m=z_max,
    )


def _compound_lane_chicane(workspace: WorkspaceState, preset_index: int, settings: dict[str, Any]) -> SceneObstacle:
    span = workspace.span_m
    box_center = (
        float(workspace.bounds_min[0]) + 0.56 * span[0],
        float(workspace.bounds_min[1]) + 0.42 * span[1],
        float(workspace.bounds_min[2]) + 0.38 * span[2],
    )
    box = SceneObstacle(
        obstacle_id=f"compound_box_{preset_index:02d}",
        obstacle_type="box",
        center=box_center,
        radius_m=0.0,
        half_extents_m=(0.08 * span[0], 0.07 * span[1], 0.08 * span[2]),
    )
    capsule = SceneObstacle(
        obstacle_id=f"compound_capsule_{preset_index:02d}",
        obstacle_type="capsule",
        center=(box_center[0] - 0.08 * span[0], box_center[1] + 0.12 * span[1], box_center[2]),
        radius_m=max(0.03, 0.45 * float(settings["synthetic_obstacle_radius_scale"]) * min(span[0], span[1])),
        start_point=(box_center[0] - 0.18 * span[0], box_center[1] + 0.04 * span[1], box_center[2]),
        end_point=(box_center[0] + 0.02 * span[0], box_center[1] + 0.16 * span[1], box_center[2]),
    )
    center = (
        0.5 * (box.center[0] + capsule.center[0]),
        0.5 * (box.center[1] + capsule.center[1]),
        0.5 * (box.center[2] + capsule.center[2]),
    )
    return SceneObstacle(
        obstacle_id=f"compound_lane_chicane_{preset_index:02d}",
        obstacle_type="compound",
        center=center,
        children=(box, capsule),
    )


def _shift_obstacle_for_state(
    obstacle: SceneObstacle,
    state_label: str,
    obstacle_index: int,
    settings: dict[str, Any],
) -> SceneObstacle:
    if state_label == "steady":
        return obstacle
    lateral_shift = float(settings["synthetic_obstacle_lateral_offset_scale"]) * (0.1 + 0.03 * obstacle_index)
    if state_label == "source_loaded":
        delta = (-0.05, lateral_shift, 0.0)
    else:
        delta = (0.05, -lateral_shift, 0.0)
    return _translate_obstacle(obstacle, delta, state_label)


def _translate_obstacle(obstacle: SceneObstacle, delta: Vector3, state_label: str) -> SceneObstacle:
    translated_id = obstacle.obstacle_id if "__" in obstacle.obstacle_id else f"{obstacle.obstacle_id}__{state_label}"
    if obstacle.obstacle_type == "compound":
        children = tuple(_translate_obstacle(child, delta, state_label) for child in obstacle.children)
        return SceneObstacle(
            obstacle_id=translated_id,
            obstacle_type=obstacle.obstacle_type,
            center=_add3(obstacle.center, delta),
            children=children,
        )
    polygon_vertices = tuple(
        (float(vertex[0]) + delta[0], float(vertex[1]) + delta[1])
        for vertex in obstacle.polygon_vertices_xy
    )
    return SceneObstacle(
        obstacle_id=translated_id,
        obstacle_type=obstacle.obstacle_type,
        center=_add3(obstacle.center, delta),
        radius_m=obstacle.radius_m,
        half_extents_m=obstacle.half_extents_m,
        start_point=_add3(obstacle.start_point, delta),
        end_point=_add3(obstacle.end_point, delta),
        polygon_vertices_xy=polygon_vertices,
        z_min_m=obstacle.z_min_m + delta[2],
        z_max_m=obstacle.z_max_m + delta[2],
        children=tuple(),
    )


def _normalize_obstacle(raw: Any, index: int) -> SceneObstacle:
    if isinstance(raw, SceneObstacle):
        return raw
    if not isinstance(raw, dict):
        return SceneObstacle(f"obstacle_{index:02d}", "sphere", (0.0, 0.0, 0.0), 0.0)

    obstacle_type = str(raw.get("type", "sphere")).lower()
    obstacle_id = str(raw.get("id", f"obstacle_{index:02d}"))
    if obstacle_type in {"capsule", "segment_capsule"}:
        start = _vector3_from(raw.get("start_pt", raw.get("start", (0.0, 0.0, 0.0))))
        end = _vector3_from(raw.get("end_pt", raw.get("end", start)))
        center = (
            0.5 * (start[0] + end[0]),
            0.5 * (start[1] + end[1]),
            0.5 * (start[2] + end[2]),
        )
        return SceneObstacle(
            obstacle_id=obstacle_id,
            obstacle_type="capsule",
            center=center,
            radius_m=max(0.0, float(raw.get("radius_m", raw.get("radius", 0.0)))),
            start_point=start,
            end_point=end,
        )
    if obstacle_type == "polygon_prism":
        vertices = tuple(
            _vector2_from(item)
            for item in raw.get("vertices_xy", raw.get("polygon_xy", raw.get("polygon", ())))
        )
        if not vertices:
            center = _raw_center(raw)
            vertices = (
                (center[0] - 0.01, center[1] - 0.01),
                (center[0] + 0.01, center[1] - 0.01),
                (center[0], center[1] + 0.01),
            )
        cx = sum(vertex[0] for vertex in vertices) / len(vertices)
        cy = sum(vertex[1] for vertex in vertices) / len(vertices)
        bounds = raw.get("bounds", {})
        if isinstance(bounds, dict):
            z_min = float(bounds.get("z_min", raw.get("z_min_m", raw.get("z_min", 0.0))))
            z_max = float(bounds.get("z_max", raw.get("z_max_m", raw.get("z_max", z_min))))
        else:
            z_min = float(raw.get("z_min_m", raw.get("z_min", 0.0)))
            z_max = float(raw.get("z_max_m", raw.get("z_max", z_min)))
        center = (cx, cy, 0.5 * (z_min + z_max))
        radius = max(math.dist(vertex, (cx, cy)) for vertex in vertices)
        return SceneObstacle(
            obstacle_id=obstacle_id,
            obstacle_type="polygon_prism",
            center=center,
            radius_m=radius,
            polygon_vertices_xy=vertices,
            z_min_m=z_min,
            z_max_m=max(z_min, z_max),
        )
    if obstacle_type == "compound":
        child_specs = raw.get("children", [])
        children = tuple(
            _normalize_obstacle(child, 100 * (index + 1) + child_idx)
            for child_idx, child in enumerate(child_specs if isinstance(child_specs, (list, tuple)) else ())
        )
        if children:
            cx = sum(child.center[0] for child in children) / len(children)
            cy = sum(child.center[1] for child in children) / len(children)
            cz = sum(child.center[2] for child in children) / len(children)
            center = (cx, cy, cz)
        else:
            center = _raw_center(raw)
        return SceneObstacle(
            obstacle_id=obstacle_id,
            obstacle_type="compound",
            center=center,
            children=children,
        )
    half_extents_raw = raw.get("half_extents_m", raw.get("half_extents"))
    if isinstance(half_extents_raw, (list, tuple)) and len(half_extents_raw) >= 3:
        center = _raw_center(raw)
        half_extents = (
            max(0.0, float(half_extents_raw[0])),
            max(0.0, float(half_extents_raw[1])),
            max(0.0, float(half_extents_raw[2])),
        )
        radius = math.sqrt(
            float(half_extents[0]) ** 2 + float(half_extents[1]) ** 2 + float(half_extents[2]) ** 2
        )
        if obstacle_type in {"box", "aabb", "cuboid"}:
            return SceneObstacle(obstacle_id, obstacle_type, center, radius, half_extents)
        return SceneObstacle(obstacle_id, obstacle_type, center, max(0.0, radius))

    bounds = raw.get("bounds")
    if isinstance(bounds, dict) and bounds:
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
            return SceneObstacle(obstacle_id, obstacle_type, center, radius, half_extents)
        return SceneObstacle(obstacle_id, obstacle_type, center, max(0.0, radius))
    return SceneObstacle(
        obstacle_id=obstacle_id,
        obstacle_type=obstacle_type,
        center=_raw_center(raw),
        radius_m=max(0.0, float(raw.get("radius_m", raw.get("radius", 0.0)))),
    )


def _serialize_obstacle(obstacle: SceneObstacle) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": obstacle.obstacle_id,
        "type": obstacle.obstacle_type,
        "center": [round(float(value), 6) for value in obstacle.center],
        "radius_m": round(float(obstacle.radius_m), 6),
    }
    if obstacle.obstacle_type in {"box", "aabb", "cuboid"}:
        payload["half_extents_m"] = [round(float(value), 6) for value in obstacle.half_extents_m]
    elif obstacle.obstacle_type == "capsule":
        payload["start_pt"] = [round(float(value), 6) for value in obstacle.start_point]
        payload["end_pt"] = [round(float(value), 6) for value in obstacle.end_point]
    elif obstacle.obstacle_type == "polygon_prism":
        payload["vertices_xy"] = [[round(float(x), 6), round(float(y), 6)] for x, y in obstacle.polygon_vertices_xy]
        payload["z_min_m"] = round(float(obstacle.z_min_m), 6)
        payload["z_max_m"] = round(float(obstacle.z_max_m), 6)
    elif obstacle.obstacle_type == "compound":
        payload["children"] = [_serialize_obstacle(child) for child in obstacle.children]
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


def _point_obstacle_clearance(point: Vector3, obstacle: SceneObstacle) -> tuple[float, str, str]:
    if obstacle.obstacle_type in {"box", "aabb", "cuboid"}:
        return (
            _point_to_aabb_clearance(point, obstacle.center, obstacle.half_extents_m),
            obstacle.obstacle_id,
            obstacle.obstacle_type,
        )
    if obstacle.obstacle_type == "capsule":
        return (
            _point_to_segment_distance(point, obstacle.start_point, obstacle.end_point) - obstacle.radius_m,
            obstacle.obstacle_id,
            obstacle.obstacle_type,
        )
    if obstacle.obstacle_type == "polygon_prism":
        return (
            _point_to_polygon_prism_clearance(point, obstacle.polygon_vertices_xy, obstacle.z_min_m, obstacle.z_max_m),
            obstacle.obstacle_id,
            obstacle.obstacle_type,
        )
    if obstacle.obstacle_type == "compound":
        return min(
            (_point_obstacle_clearance(point, child) for child in obstacle.children),
            default=(float("inf"), obstacle.obstacle_id, obstacle.obstacle_type),
            key=lambda item: item[0],
        )
    return (_distance3(point, obstacle.center) - obstacle.radius_m, obstacle.obstacle_id, obstacle.obstacle_type)


def _segment_obstacle_clearance(start: Vector3, end: Vector3, obstacle: SceneObstacle) -> tuple[float, str, str]:
    if obstacle.obstacle_type in {"box", "aabb", "cuboid"}:
        return (
            _segment_to_aabb_clearance(start, end, obstacle.center, obstacle.half_extents_m),
            obstacle.obstacle_id,
            obstacle.obstacle_type,
        )
    if obstacle.obstacle_type == "capsule":
        return (
            _segment_to_segment_distance(start, end, obstacle.start_point, obstacle.end_point) - obstacle.radius_m,
            obstacle.obstacle_id,
            obstacle.obstacle_type,
        )
    if obstacle.obstacle_type == "polygon_prism":
        return (
            _segment_to_polygon_prism_clearance(start, end, obstacle.polygon_vertices_xy, obstacle.z_min_m, obstacle.z_max_m),
            obstacle.obstacle_id,
            obstacle.obstacle_type,
        )
    if obstacle.obstacle_type == "compound":
        return min(
            (_segment_obstacle_clearance(start, end, child) for child in obstacle.children),
            default=(float("inf"), obstacle.obstacle_id, obstacle.obstacle_type),
            key=lambda item: item[0],
        )
    return (
        _point_to_segment_distance(obstacle.center, start, end) - obstacle.radius_m,
        obstacle.obstacle_id,
        obstacle.obstacle_type,
    )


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
    for idx in range(21):
        t = idx / 20.0
        point = (
            float(start[0]) + (float(end[0]) - float(start[0])) * t,
            float(start[1]) + (float(end[1]) - float(start[1])) * t,
            float(start[2]) + (float(end[2]) - float(start[2])) * t,
        )
        min_clearance = min(min_clearance, _point_to_aabb_clearance(point, center, half_extents))
    return min_clearance


def _point_to_polygon_prism_clearance(point: Vector3, vertices_xy: tuple[Vector2, ...], z_min: float, z_max: float) -> float:
    horizontal = _point_to_polygon_clearance_2d((point[0], point[1]), vertices_xy)
    if z_min <= float(point[2]) <= z_max:
        vertical = -min(float(point[2]) - z_min, z_max - float(point[2]))
    elif float(point[2]) < z_min:
        vertical = z_min - float(point[2])
    else:
        vertical = float(point[2]) - z_max
    if horizontal > 0.0 and vertical > 0.0:
        return math.sqrt(horizontal * horizontal + vertical * vertical)
    if horizontal > 0.0:
        return horizontal
    if vertical > 0.0:
        return vertical
    return -min(-horizontal, -vertical)


def _segment_to_polygon_prism_clearance(start: Vector3, end: Vector3, vertices_xy: tuple[Vector2, ...], z_min: float, z_max: float) -> float:
    min_clearance = float("inf")
    for idx in range(25):
        t = idx / 24.0
        point = (
            float(start[0]) + (float(end[0]) - float(start[0])) * t,
            float(start[1]) + (float(end[1]) - float(start[1])) * t,
            float(start[2]) + (float(end[2]) - float(start[2])) * t,
        )
        min_clearance = min(min_clearance, _point_to_polygon_prism_clearance(point, vertices_xy, z_min, z_max))
    return min_clearance


def _point_to_polygon_clearance_2d(point: Vector2, vertices: tuple[Vector2, ...]) -> float:
    if not vertices:
        return float("inf")
    min_distance = min(
        _point_to_segment_distance_2d(point, vertices[idx - 1], vertices[idx])
        for idx in range(len(vertices))
    )
    return -min_distance if _point_in_polygon_2d(point, vertices) else min_distance


def _point_in_polygon_2d(point: Vector2, vertices: tuple[Vector2, ...]) -> bool:
    inside = False
    px, py = point
    for idx in range(len(vertices)):
        x0, y0 = vertices[idx - 1]
        x1, y1 = vertices[idx]
        intersects = ((y0 > py) != (y1 > py)) and (
            px < (x1 - x0) * (py - y0) / max(1e-12, y1 - y0) + x0
        )
        if intersects:
            inside = not inside
    return inside


def _point_to_segment_distance_2d(point: Vector2, start: Vector2, end: Vector2) -> float:
    seg_x = float(end[0]) - float(start[0])
    seg_y = float(end[1]) - float(start[1])
    seg_norm_sq = seg_x * seg_x + seg_y * seg_y
    if seg_norm_sq <= 1e-12:
        return math.dist(point, start)
    t = ((float(point[0]) - float(start[0])) * seg_x + (float(point[1]) - float(start[1])) * seg_y) / seg_norm_sq
    t = max(0.0, min(1.0, t))
    closest = (float(start[0]) + t * seg_x, float(start[1]) + t * seg_y)
    return math.dist(point, closest)


def _segment_to_segment_distance(a0: Vector3, a1: Vector3, b0: Vector3, b1: Vector3) -> float:
    best = float("inf")
    for idx in range(21):
        t = idx / 20.0
        point = (
            float(a0[0]) + (float(a1[0]) - float(a0[0])) * t,
            float(a0[1]) + (float(a1[1]) - float(a0[1])) * t,
            float(a0[2]) + (float(a1[2]) - float(a0[2])) * t,
        )
        best = min(best, _point_to_segment_distance(point, b0, b1))
    for idx in range(21):
        t = idx / 20.0
        point = (
            float(b0[0]) + (float(b1[0]) - float(b0[0])) * t,
            float(b0[1]) + (float(b1[1]) - float(b0[1])) * t,
            float(b0[2]) + (float(b1[2]) - float(b0[2])) * t,
        )
        best = min(best, _point_to_segment_distance(point, a0, a1))
    return best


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


def _distance3(left: Vector3, right: Vector3) -> float:
    dx = float(left[0]) - float(right[0])
    dy = float(left[1]) - float(right[1])
    dz = float(left[2]) - float(right[2])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def _vector3_from(value: Any) -> Vector3:
    if isinstance(value, (list, tuple)) and len(value) >= 3:
        return (float(value[0]), float(value[1]), float(value[2]))
    return (0.0, 0.0, 0.0)


def _vector2_from(value: Any) -> Vector2:
    if isinstance(value, (list, tuple)) and len(value) >= 2:
        return (float(value[0]), float(value[1]))
    return (0.0, 0.0)


def _add3(left: Vector3, right: Vector3) -> Vector3:
    return (
        float(left[0]) + float(right[0]),
        float(left[1]) + float(right[1]),
        float(left[2]) + float(right[2]),
    )
