from __future__ import annotations

from typing import Any

from .runtime_types import TaskInstance, WorkspaceState


def native_feasibility_settings(task_model: dict[str, Any]) -> dict[str, float | int]:
    """Return deterministic defaults for the Stage 6 task-feasibility screen.

    The native feasibility pass should stay cheap enough to run inside the
    benchmark precheck, so the defaults deliberately sample a small but
    spatially meaningful grid over the pick/place regions.
    """

    cfg = task_model.get("native_feasibility", {})
    if not isinstance(cfg, dict):
        cfg = {}
    samples_per_axis = max(1, int(cfg.get("samples_per_axis", 2)))
    max_tasks = max(1, int(cfg.get("max_tasks", 9)))
    return {
        "samples_per_axis": samples_per_axis,
        "max_tasks": max_tasks,
        "min_task_feasible_fraction": float(cfg.get("min_task_feasible_fraction", 0.6)),
        "min_source_access_fraction": float(cfg.get("min_source_access_fraction", 0.75)),
        "min_destination_access_fraction": float(cfg.get("min_destination_access_fraction", 0.75)),
        "clearance_margin_m": float(cfg.get("clearance_margin_m", 0.02)),
        "corridor_margin_m": float(cfg.get("corridor_margin_m", 0.02)),
    }


def sample_feasibility_tasks(
    task_model: dict[str, Any],
    workspace: WorkspaceState | None = None,
) -> tuple[TaskInstance, ...]:
    """Sample a deterministic task set for native reachability screening.

    This is intentionally not stochastic. The same config should always
    produce the same feasibility task set so that benchmark precheck results
    are reproducible and easy to debug.
    """

    settings = native_feasibility_settings(task_model)
    pick_region = task_model.get("pick_region_m", [0.0, 0.0, 0.0])
    place_region = task_model.get("place_region_m", [0.0, 0.0, 0.0])
    diameter_mm = _range_mean(task_model.get("diameter_mm", (0.0, 0.0)))
    mass_g = _range_mean(task_model.get("mass_g", (0.0, 0.0)))
    handling = task_model.get("handling_variability", {})
    if not isinstance(handling, dict):
        handling = {}
    settle_time_s = _range_mean(handling.get("settle_time_s", (0.0, 0.0)))

    tasks: list[TaskInstance] = []
    # When Stage 6 has a literal workspace, sample around the actual source and
    # destination regions so reachability is conditioned on real machine
    # geometry. The fallback path preserves the older task-model-only behavior.
    pick_points = _sample_pick_place_points(
        workspace=workspace,
        region_dims=pick_region,
        region_kind="source",
        samples_per_axis=int(settings["samples_per_axis"]),
    )
    place_points = _sample_pick_place_points(
        workspace=workspace,
        region_dims=place_region,
        region_kind="destination",
        samples_per_axis=int(settings["samples_per_axis"]),
    )
    for pick_idx, pick_point in enumerate(pick_points):
        for place_idx, place_point in enumerate(place_points):
            tasks.append(
                TaskInstance(
                    task_id=f"native_feasibility_{pick_idx:02d}_{place_idx:02d}",
                    pick_point=pick_point,
                    place_point=place_point,
                    object_mass_kg=0.001 * mass_g,
                    object_diameter_m=0.001 * diameter_mm,
                    settle_time_s=settle_time_s,
                    service_jitter_s=0.0,
                )
            )
            if len(tasks) >= int(settings["max_tasks"]):
                return tuple(tasks)
    return tuple(tasks)


def _sample_region_points(region_dims: list[float], samples_per_axis: int) -> list[tuple[float, float, float]]:
    x_size = float(region_dims[0]) if len(region_dims) >= 1 else 0.0
    y_size = float(region_dims[1]) if len(region_dims) >= 2 else 0.0
    z_size = float(region_dims[2]) if len(region_dims) >= 3 else 0.0
    x_points = _axis_samples(x_size, samples_per_axis)
    y_points = _axis_samples(y_size, samples_per_axis)
    z_points = _axis_samples(z_size, max(1, min(2, samples_per_axis)))
    return [
        (x, y, z)
        for x in x_points
        for y in y_points
        for z in z_points
    ]


def _sample_pick_place_points(
    *,
    workspace: WorkspaceState | None,
    region_dims: list[float],
    region_kind: str,
    samples_per_axis: int,
) -> list[tuple[float, float, float]]:
    if workspace is None:
        return _sample_region_points(region_dims, samples_per_axis)

    regions = workspace.sources if region_kind == "source" else workspace.destinations
    if not regions:
        return _sample_region_points(region_dims, samples_per_axis)

    region = regions[0]
    radius = min(
        float(region.radius_m),
        0.5 * float(region_dims[0]) if region_dims else 0.0,
        0.5 * float(region_dims[1]) if len(region_dims) >= 2 else 0.0,
    )
    radius = max(0.0, radius)
    x_offsets = _centered_axis_offsets(radius, samples_per_axis)
    y_offsets = _centered_axis_offsets(radius, samples_per_axis)
    z_extent = min(
        float(region.radius_m),
        0.5 * float(region_dims[2]) if len(region_dims) >= 3 else 0.0,
    )
    z_offsets = _centered_axis_offsets(max(0.0, z_extent), max(1, min(2, samples_per_axis)))
    return [
        (
            _clip(region.center[0] + dx, workspace.bounds_min[0], workspace.bounds_max[0]),
            _clip(region.center[1] + dy, workspace.bounds_min[1], workspace.bounds_max[1]),
            _clip(region.center[2] + dz, workspace.bounds_min[2], workspace.bounds_max[2]),
        )
        for dx in x_offsets
        for dy in y_offsets
        for dz in z_offsets
    ]


def _axis_samples(span_m: float, count: int) -> list[float]:
    if count <= 1 or span_m <= 0.0:
        return [0.5 * max(0.0, span_m)]
    return [
        span_m * (idx + 0.5) / count
        for idx in range(count)
    ]


def _centered_axis_offsets(radius_m: float, count: int) -> list[float]:
    if count <= 1 or radius_m <= 0.0:
        return [0.0]
    return [
        -radius_m + (2.0 * radius_m * (idx + 0.5) / count)
        for idx in range(count)
    ]


def _clip(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def _range_mean(value: Any) -> float:
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return 0.5 * (float(value[0]) + float(value[1]))
    return float(value)
