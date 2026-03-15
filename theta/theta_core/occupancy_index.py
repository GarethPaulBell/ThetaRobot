from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class OccupancyWindow:
    reservation_id: str
    zone: str
    start_time_s: float
    end_time_s: float
    center: tuple[float, float, float]
    radius_m: float


class ReservationOccupancyIndex:
    """Deterministic space-time reservation index for Stage 8 coordination.

    The benchmark does not need a full BVH yet. A compact indexed window store
    is enough to make reservation queries explicit, deterministic, and owned by
    one module rather than being reimplemented inside the coordination loop.
    """

    def __init__(self) -> None:
        self._plans: dict[str, dict[str, Any]] = {}
        self._windows: dict[str, tuple[OccupancyWindow, ...]] = {}
        self._query_count = 0

    def prune(self, cutoff_time_s: float) -> None:
        expired = [
            reservation_id
            for reservation_id, plan in self._plans.items()
            if float(plan.get("release_time", 0.0)) <= float(cutoff_time_s)
        ]
        for reservation_id in expired:
            self._plans.pop(reservation_id, None)
            self._windows.pop(reservation_id, None)

    def insert(self, plan: dict[str, Any]) -> None:
        reservation_id = _reservation_id(plan)
        self._plans[reservation_id] = dict(plan)
        self._windows[reservation_id] = occupancy_windows_from_plan(plan)

    def active_plans(self) -> list[dict[str, Any]]:
        return list(self._plans.values())

    def query_related_plans(self, plan: dict[str, Any]) -> list[dict[str, Any]]:
        """Return indexed plans with any overlapping occupancy window."""

        self._query_count += 1
        candidate_windows = occupancy_windows_from_plan(plan)
        related: list[dict[str, Any]] = []
        for reservation_id, other_windows in self._windows.items():
            if any(_windows_overlap(left, right) for left in candidate_windows for right in other_windows):
                related.append(self._plans[reservation_id])
        return related

    @property
    def query_count(self) -> int:
        return int(self._query_count)


def occupancy_windows_from_plan(plan: dict[str, Any]) -> tuple[OccupancyWindow, ...]:
    reservation_id = _reservation_id(plan)
    radius = float(plan.get("buffer_radius_m", 0.08))
    pick_point = tuple(float(value) for value in plan.get("pick_point", (0.0, 0.0, 0.0)))
    place_point = tuple(float(value) for value in plan.get("place_point", (0.0, 0.0, 0.0)))
    transfer_mid = tuple(float(value) for value in plan.get("transfer_mid", pick_point))
    return (
        OccupancyWindow(
            reservation_id=reservation_id,
            zone="pick_zone",
            start_time_s=float(plan.get("pick_start", 0.0)),
            end_time_s=float(plan.get("pick_end", 0.0)),
            center=pick_point,
            radius_m=radius,
        ),
        OccupancyWindow(
            reservation_id=reservation_id,
            zone="corridor",
            start_time_s=float(plan.get("transfer_start", 0.0)),
            end_time_s=float(plan.get("transfer_end", 0.0)),
            center=transfer_mid,
            radius_m=radius + float(plan.get("buffer_forward_extension_m", 0.0)),
        ),
        OccupancyWindow(
            reservation_id=reservation_id,
            zone="place_zone",
            start_time_s=float(plan.get("place_start", 0.0)),
            end_time_s=float(plan.get("place_end", 0.0)),
            center=place_point,
            radius_m=radius,
        ),
    )


def _reservation_id(plan: dict[str, Any]) -> str:
    return str(
        plan.get(
            "reservation_id",
            f"{float(plan.get('pick_start', 0.0)):.6f}:{float(plan.get('release_time', 0.0)):.6f}:{plan.get('archetype', 'direct_corridor')}",
        )
    )


def _windows_overlap(left: OccupancyWindow, right: OccupancyWindow) -> bool:
    if left.end_time_s <= right.start_time_s or right.end_time_s <= left.start_time_s:
        return False
    if left.zone != right.zone and "corridor" not in {left.zone, right.zone}:
        return False
    dx = float(left.center[0]) - float(right.center[0])
    dy = float(left.center[1]) - float(right.center[1])
    dz = float(left.center[2]) - float(right.center[2])
    center_distance_sq = dx * dx + dy * dy + dz * dz
    radius_sum = float(left.radius_m) + float(right.radius_m)
    return center_distance_sq <= radius_sum * radius_sum
