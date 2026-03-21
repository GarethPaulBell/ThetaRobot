from dataclasses import dataclass, replace
from functools import lru_cache
import math
import random
from typing import Any

from benchmark.architecture_types import instantiate_candidate_machine_runtime

from .motion_archetypes import build_motion_actuator_geometry, direct_corridor_only, evaluate_transfer_motion
from .occupancy_index import ReservationOccupancyIndex
from .runtime_types import task_instance_to_mapping
from .task_sampler import sample_feasibility_tasks
from .trajectory_solver import (
    NativeTrajectoryPlan,
    plan_machine_task_trajectory,
    replan_machine_task_trajectory,
)


@dataclass(frozen=True)
class CoordinationResult:
    evaluation_mode: str
    throughput: float
    mover_utilisation: float
    waiting_time_s: float
    conflict_penalty: float
    completed_tasks: int
    queue_delay_s: float
    blocking_delay_s: float
    interference_events: int
    queue_event_fraction: float
    blocking_event_fraction: float
    burst_arrival_fraction: float
    place_congestion_delay_s: float
    retry_delay_s: float
    retry_event_fraction: float
    retry_events: int
    skipped_tasks: int
    skipped_task_fraction: float
    reservation_delay_s: float
    shared_zone_delay_s: float
    corridor_delay_s: float
    shared_zone_conflicts: int
    corridor_conflicts: int
    pick_zone_delay_s: float
    place_zone_delay_s: float
    pick_zone_conflicts: int
    place_zone_conflicts: int
    blocked_release_events: int
    shared_zone_occupied_fraction: float
    corridor_occupied_fraction: float
    motion_archetype_selection_counts: dict[str, int]
    motion_non_direct_selection_rate: float
    motion_shared_volume_exposure_mean: float
    motion_local_zone_exposure_mean: float
    motion_blocked_release_risk_mean: float
    motion_packaging_violation_risk_mean: float
    motion_selected_archetype: str
    motion_manifold_stiffness_mean: float
    scene_conditioned_conflicts: int
    scene_detour_reservations: int
    coordination_warp_events_count: int
    execution_perturbed_task_fraction: float
    execution_recovery_delay_s: float
    execution_state_error_mean_m: float
    execution_latency_mean_s: float
    execution_recovery_event_fraction: float
    execution_replan_event_fraction: float
    execution_failure_event_fraction: float
    execution_recovery_events: int
    execution_replan_events: int
    execution_failure_events: int
    replanning_optimization_event_fraction: float
    replanning_optimization_events: int
    replanning_optimization_selected_tier: str
    evaluated_task_count: int
    evaluated_scene_count: int
    occupancy_query_count: int
    conflict_resolution_count: int
    occupancy_conflict_trace: tuple[dict[str, Any], ...]
    execution_trace: tuple[dict[str, Any], ...]


def run_coordination_sim(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    trajectory_time_s: float | Any,
    seed: int,
) -> CoordinationResult:
    if _use_native_coordination(candidate, trajectory_time_s):
        native_result = _run_native_coordination_sim(candidate, task_model, seed)
        if native_result is not None:
            return native_result

    horizon = float(task_model["evaluation_horizon_s"])
    arrival_cfg = task_model.get("arrival_process", {})
    target_arrival_rate = float(
        arrival_cfg.get("rate_fruit_per_s", task_model["throughput_target_fruit_per_s"])
    )
    workers = _build_workers(candidate, task_model)
    if not workers:
        workers = [_worker_record(0, 0, 0.0, 0.0)]

    rng = random.Random(seed)
    arrival_times, burst_arrivals = _arrival_schedule(
        target_arrival_rate=target_arrival_rate,
        rng=rng,
        task_model=task_model,
        horizon_s=horizon,
    )
    arrivals = len(arrival_times)
    completed = 0
    skipped_tasks = 0
    total_wait = 0.0
    total_busy_time = 0.0
    total_queue_delay = 0.0
    total_reservation_delay = 0.0
    total_shared_zone_delay = 0.0
    total_corridor_delay = 0.0
    total_pick_zone_delay = 0.0
    total_place_zone_delay = 0.0
    total_place_congestion_delay = 0.0
    total_retry_delay = 0.0
    queue_events = 0
    blocking_events = 0
    interference_events = 0
    retry_events = 0
    shared_zone_conflicts = 0
    corridor_conflicts = 0
    pick_zone_conflicts = 0
    place_zone_conflicts = 0
    blocked_release_events = 0
    conflict_resolution_count = 0
    total_shared_zone_occupied_time = 0.0
    total_corridor_occupied_time = 0.0
    motion_shared_volume_total = 0.0
    motion_local_zone_total = 0.0
    motion_blocked_release_risk_total = 0.0
    motion_packaging_risk_total = 0.0
    motion_stiffness_total = 0.0
    motion_archetype_counts: dict[str, int] = {}
    warp_events_count = 0
    place_state = _init_place_state(task_model)
    direct_only = direct_corridor_only(task_model)
    base_trajectory_time = _trajectory_time_value(trajectory_time_s)
    reservation_table: list[dict[str, Any]] = []
    occupancy_index = ReservationOccupancyIndex()

    for arrival_time in arrival_times:
        if not direct_only:
            reservation_table = [
                item for item in reservation_table if float(item["release_time"]) > arrival_time - 1e-9
            ]
            occupancy_index.prune(arrival_time - 1e-9)
        task = _sample_task(rng, task_model)
        worker_idx, service_time, selected_motion = _select_worker(
            candidate=candidate,
            workers=workers,
            task=task,
            trajectory_time_s=base_trajectory_time,
            arrival_time=arrival_time,
            task_model=task_model,
            reservation_table=reservation_table,
            occupancy_index=occupancy_index,
        )
        queued_start = max(arrival_time, float(workers[worker_idx]["available_at"]))
        queue_delay = max(0.0, queued_start - arrival_time)
        start_time = queued_start
        if queue_delay > 0.0:
            queue_events += 1
            total_queue_delay += queue_delay
        if direct_only:
            start_time, reservation = _resolve_direct_reservations_fast_workers(
                candidate=candidate,
                workers=workers,
                worker_idx=worker_idx,
                task=task,
                proposed_start=start_time,
                service_time=service_time,
                task_model=task_model,
            )
        else:
            start_time, reservation = _resolve_reservations(
                candidate=candidate,
                reservation_table=reservation_table,
                worker=workers[worker_idx],
                task=task,
                proposed_start=start_time,
                service_time=service_time,
                task_model=task_model,
                motion_plan=selected_motion,
                occupancy_index=occupancy_index,
            )
        if reservation["reservation_delay"] > 0.0:
            blocking_events += 1
        total_reservation_delay += float(reservation["reservation_delay"])
        total_shared_zone_delay += float(reservation["shared_zone_delay"])
        total_corridor_delay += float(reservation["corridor_delay"])
        total_pick_zone_delay += float(reservation["pick_zone_delay"])
        total_place_zone_delay += float(reservation["place_zone_delay"])
        interference_events += int(reservation["interference_events"])
        conflict_resolution_count += int(reservation.get("conflict_resolution_count", 0))
        shared_zone_conflicts += int(reservation["shared_zone_conflicts"])
        corridor_conflicts += int(reservation["corridor_conflicts"])
        pick_zone_conflicts += int(reservation["pick_zone_conflicts"])
        place_zone_conflicts += int(reservation["place_zone_conflicts"])
        blocked_release_events += int(reservation["blocked_release_events"])
        warp_events_count += int(reservation.get("warp_events", 0))

        wait_time = max(0.0, start_time - arrival_time)
        retry_count, retry_delay, skipped = _failure_adjustment(
            task=task,
            task_model=task_model,
            base_service_time=service_time,
            rng=rng,
        )
        retry_events += retry_count
        total_retry_delay += retry_delay

        actual_service_time = service_time + retry_delay
        congestion_delay = 0.0
        if not skipped:
            congestion_delay = _place_congestion_delay(
                task=task,
                task_model=task_model,
                start_time=start_time,
                service_time=actual_service_time,
                place_state=place_state,
                rng=rng,
            )
            actual_service_time += congestion_delay
            total_place_congestion_delay += congestion_delay

        end_time = start_time + actual_service_time
        if skipped:
            skipped_tasks += 1

        total_wait += wait_time
        total_busy_time += _busy_time_within_horizon(start_time, end_time, horizon)
        if end_time <= horizon and not skipped:
            completed += 1

        if direct_only:
            reservation_plan = _reservation_plan_direct_fast(
                candidate=candidate,
                worker=workers[worker_idx],
                task=task,
                start_time=start_time,
                service_time=actual_service_time,
                task_model=task_model,
            )
        else:
            reservation_plan = _reservation_plan(
                candidate=candidate,
                worker=workers[worker_idx],
                task=task,
                start_time=start_time,
                service_time=actual_service_time,
                task_model=task_model,
                motion_plan=selected_motion,
            )
        workers[worker_idx]["available_at"] = end_time
        workers[worker_idx]["task_start"] = start_time
        workers[worker_idx]["task_end"] = end_time
        workers[worker_idx]["task"] = task
        workers[worker_idx]["reservation"] = reservation_plan
        total_shared_zone_occupied_time += (
            (reservation_plan["pick_end"] - reservation_plan["pick_start"])
            + (reservation_plan["place_end"] - reservation_plan["place_start"])
        )
        total_corridor_occupied_time += (
            reservation_plan["transfer_end"] - reservation_plan["transfer_start"]
        ) * float(reservation_plan.get("shared_volume_exposure", 1.0))
        archetype_name = str(reservation_plan.get("archetype", "direct_corridor"))
        motion_archetype_counts[archetype_name] = motion_archetype_counts.get(archetype_name, 0) + 1
        motion_shared_volume_total += float(reservation_plan.get("shared_volume_exposure", 1.0))
        motion_local_zone_total += float(reservation_plan.get("local_zone_exposure", 0.0))
        motion_blocked_release_risk_total += float(reservation_plan.get("blocked_release_risk", 0.0))
        motion_packaging_risk_total += float(reservation_plan.get("packaging_violation_risk", 0.0))
        motion_stiffness_total += float(reservation_plan.get("manifold_stiffness", 0.0))
        if not direct_only:
            reservation_table.append(reservation_plan)
            occupancy_index.insert(reservation_plan)

    throughput = completed / horizon
    utilisation = min(1.0, total_busy_time / max(1e-9, len(workers) * horizon))
    waiting_avg = total_wait / max(1, arrivals)
    queue_event_fraction = queue_events / max(1, arrivals)
    blocking_event_fraction = blocking_events / max(1, arrivals)
    avg_service_time = total_busy_time / max(1, completed + skipped_tasks)
    reservation_delay_avg = total_reservation_delay / max(1, arrivals)
    shared_zone_pressure = total_shared_zone_delay / max(0.1, arrivals * max(0.1, avg_service_time))
    corridor_pressure = total_corridor_delay / max(0.1, arrivals * max(0.1, avg_service_time))
    interference_pressure = interference_events / max(1, arrivals * len(workers))
    shared_zone_occupied_fraction = total_shared_zone_occupied_time / max(0.1, len(workers) * horizon)
    corridor_occupied_fraction = total_corridor_occupied_time / max(0.1, len(workers) * horizon)
    stiffness_pressure = min(1.0, motion_stiffness_total / max(1, arrivals))
    non_direct_count = sum(
        count for archetype, count in motion_archetype_counts.items() if archetype != "direct_corridor"
    )
    selected_archetype = max(
        motion_archetype_counts,
        key=motion_archetype_counts.get,
        default="direct_corridor" if direct_only else "none",
    )
    conflict_penalty = min(
        1.0,
        0.25 * (shared_zone_pressure / (1.0 + shared_zone_pressure))
        + 0.25 * (corridor_pressure / (1.0 + corridor_pressure))
        + 0.15 * interference_pressure
        + 0.15 * min(1.0, shared_zone_occupied_fraction)
        + 0.15 * min(1.0, corridor_occupied_fraction)
        + 0.05 * min(1.0, blocked_release_events / max(1, arrivals)),
        + 0.16 * stiffness_pressure,
    )

    return CoordinationResult(
        evaluation_mode="proxy_mode",
        throughput=round(throughput, 6),
        mover_utilisation=round(utilisation, 6),
        waiting_time_s=round(waiting_avg, 6),
        conflict_penalty=round(conflict_penalty, 6),
        completed_tasks=completed,
        queue_delay_s=round(total_queue_delay / max(1, arrivals), 6),
        blocking_delay_s=round(reservation_delay_avg, 6),
        interference_events=int(interference_events),
        queue_event_fraction=round(queue_event_fraction, 6),
        blocking_event_fraction=round(blocking_event_fraction, 6),
        burst_arrival_fraction=round(burst_arrivals / max(1, arrivals), 6),
        place_congestion_delay_s=round(total_place_congestion_delay / max(1, arrivals), 6),
        retry_delay_s=round(total_retry_delay / max(1, arrivals), 6),
        retry_event_fraction=round(retry_events / max(1, arrivals), 6),
        retry_events=int(retry_events),
        skipped_tasks=int(skipped_tasks),
        skipped_task_fraction=round(skipped_tasks / max(1, arrivals), 6),
        reservation_delay_s=round(total_reservation_delay / max(1, arrivals), 6),
        shared_zone_delay_s=round(total_shared_zone_delay / max(1, arrivals), 6),
        corridor_delay_s=round(total_corridor_delay / max(1, arrivals), 6),
        shared_zone_conflicts=int(shared_zone_conflicts),
        corridor_conflicts=int(corridor_conflicts),
        pick_zone_delay_s=round(total_pick_zone_delay / max(1, arrivals), 6),
        place_zone_delay_s=round(total_place_zone_delay / max(1, arrivals), 6),
        pick_zone_conflicts=int(pick_zone_conflicts),
        place_zone_conflicts=int(place_zone_conflicts),
        blocked_release_events=int(blocked_release_events),
        shared_zone_occupied_fraction=round(shared_zone_occupied_fraction, 6),
        corridor_occupied_fraction=round(corridor_occupied_fraction, 6),
        motion_archetype_selection_counts={key: int(value) for key, value in sorted(motion_archetype_counts.items())},
        motion_non_direct_selection_rate=round(non_direct_count / max(1, arrivals), 6),
        motion_shared_volume_exposure_mean=round(motion_shared_volume_total / max(1, arrivals), 6),
        motion_local_zone_exposure_mean=round(motion_local_zone_total / max(1, arrivals), 6),
        motion_blocked_release_risk_mean=round(motion_blocked_release_risk_total / max(1, arrivals), 6),
        motion_packaging_violation_risk_mean=round(motion_packaging_risk_total / max(1, arrivals), 6),
        motion_selected_archetype=selected_archetype,
        motion_manifold_stiffness_mean=round(motion_stiffness_total / max(1, arrivals), 6),
        scene_conditioned_conflicts=0,
        scene_detour_reservations=0,
        coordination_warp_events_count=int(warp_events_count),
        execution_perturbed_task_fraction=0.0,
        execution_recovery_delay_s=0.0,
        execution_state_error_mean_m=0.0,
        execution_latency_mean_s=0.0,
        execution_recovery_event_fraction=0.0,
        execution_replan_event_fraction=0.0,
        execution_failure_event_fraction=0.0,
        execution_recovery_events=0,
        execution_replan_events=0,
        execution_failure_events=0,
        replanning_optimization_event_fraction=0.0,
        replanning_optimization_events=0,
        replanning_optimization_selected_tier="none",
        evaluated_task_count=int(arrivals),
        evaluated_scene_count=1,
        occupancy_query_count=int(occupancy_index.query_count),
        conflict_resolution_count=int(conflict_resolution_count),
        occupancy_conflict_trace=tuple(),
        execution_trace=tuple(),
    )


def _use_native_coordination(candidate: dict[str, Any], trajectory_time_s: float | Any) -> bool:
    return (
        isinstance(candidate.get("machine_genotype"), dict)
        and str(getattr(trajectory_time_s, "planner_mode", "")) == "task_native"
    )


def _run_native_coordination_sim(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    seed: int,
) -> CoordinationResult | None:
    """Run the Stage 9 native coordination path for genotype-backed candidates."""

    try:
        runtime = instantiate_candidate_machine_runtime(candidate)
    except ValueError:
        return None

    horizon = float(task_model["evaluation_horizon_s"])
    arrival_cfg = task_model.get("arrival_process", {})
    target_arrival_rate = float(
        arrival_cfg.get("rate_fruit_per_s", task_model["throughput_target_fruit_per_s"])
    )
    rng = random.Random(seed)
    arrival_times, burst_arrivals = _arrival_schedule(
        target_arrival_rate=target_arrival_rate,
        rng=rng,
        task_model=task_model,
        horizon_s=horizon,
    )
    task_bank = sample_feasibility_tasks(task_model, runtime.workspace)
    if not task_bank:
        return None

    occupancy_index = ReservationOccupancyIndex()
    workers = [
        {
            "worker_id": actuator.actuator_id,
            "available_at": 0.0,
            "reservation": None,
        }
        for actuator in runtime.actuators
    ] or [{"worker_id": "worker_0", "available_at": 0.0, "reservation": None}]

    arrivals = len(arrival_times)
    completed = 0
    skipped_tasks = 0
    total_wait = 0.0
    total_busy_time = 0.0
    total_queue_delay = 0.0
    total_reservation_delay = 0.0
    total_shared_zone_delay = 0.0
    total_corridor_delay = 0.0
    total_pick_zone_delay = 0.0
    total_place_zone_delay = 0.0
    total_place_congestion_delay = 0.0
    total_retry_delay = 0.0
    queue_events = 0
    blocking_events = 0
    interference_events = 0
    retry_events = 0
    shared_zone_conflicts = 0
    corridor_conflicts = 0
    pick_zone_conflicts = 0
    place_zone_conflicts = 0
    blocked_release_events = 0
    conflict_resolution_count = 0
    total_shared_zone_occupied_time = 0.0
    total_corridor_occupied_time = 0.0
    motion_shared_volume_total = 0.0
    motion_local_zone_total = 0.0
    motion_blocked_release_risk_total = 0.0
    motion_packaging_risk_total = 0.0
    motion_stiffness_total = 0.0
    motion_archetype_counts: dict[str, int] = {}
    scene_conditioned_conflicts = 0
    scene_detour_reservations = 0
    warp_events_count = 0
    conflict_trace: list[dict[str, Any]] = []
    execution_trace: list[dict[str, Any]] = []
    execution_perturbed_tasks = 0
    execution_recovery_delay_total = 0.0
    execution_state_error_total = 0.0
    execution_latency_total = 0.0
    execution_recovery_events = 0
    execution_replan_events = 0
    execution_failure_events = 0
    replanning_optimization_events = 0
    replanning_optimization_tiers: dict[str, int] = {}
    evaluated_scene_ids = {str(getattr(task, "scene_id", "scene_base")) for task in task_bank}
    place_state = _init_place_state(task_model)

    for task_idx, arrival_time in enumerate(arrival_times):
        occupancy_index.prune(arrival_time - 1e-9)
        task_instance = task_bank[task_idx % len(task_bank)]
        task_mapping = task_instance_to_mapping(task_instance)

        bundle = plan_machine_task_trajectory(runtime, task_instance, task_model)
        selected_plan = bundle.selected
        if selected_plan is None or not selected_plan.feasible:
            skipped_tasks += 1
            continue
        if bool(getattr(selected_plan, "scene_detour_required", False)):
            scene_detour_reservations += 1

        worker_idx = min(range(len(workers)), key=lambda idx: float(workers[idx]["available_at"]))
        worker_id = str(workers[worker_idx]["worker_id"])
        queued_start = max(arrival_time, float(workers[worker_idx]["available_at"]))
        queue_delay = max(0.0, queued_start - arrival_time)
        if queue_delay > 0.0:
            queue_events += 1
            total_queue_delay += queue_delay

        start_time = queued_start
        reservation_plan = _native_reservation_plan(
            worker_id=worker_id,
            task=task_instance,
            plan=selected_plan,
            start_time=start_time,
            task_model=task_model,
        )
        conflicts = _detect_reservation_conflicts(
            reservation_plan,
            occupancy_index.active_plans(),
            task_model,
            occupancy_index=occupancy_index,
        )
        if conflicts:
            optimized_plan, optimized_conflicts = _attempt_native_occupancy_replan(
                runtime=runtime,
                task=task_instance,
                current_plan=selected_plan,
                current_conflicts=conflicts,
                occupancy_index=occupancy_index,
                task_model=task_model,
                worker_id=worker_id,
                start_time=start_time,
                trigger="occupancy_conflict",
            )
            if optimized_plan is not None:
                selected_plan = optimized_plan
                reservation_plan = _native_reservation_plan(
                    worker_id=worker_id,
                    task=task_instance,
                    plan=selected_plan,
                    start_time=start_time,
                    task_model=task_model,
                )
                conflicts = optimized_conflicts
                replanning_optimization_events += 1
                tier = str(getattr(selected_plan, "optimization_tier", "local_optimization"))
                replanning_optimization_tiers[tier] = replanning_optimization_tiers.get(tier, 0) + 1
            scene_conditioned_flags = [
                _is_scene_conditioned_conflict(task_instance, selected_plan, conflict)
                for conflict in conflicts
            ]
            if conflicts:
                blocking_events += 1
                conflict_resolution_count += len(conflicts)
                delay_to_release = max(float(conflict["delay_to_release"]) for conflict in conflicts)
                start_time += delay_to_release
                total_reservation_delay += delay_to_release
                total_shared_zone_delay += sum(float(conflict["shared_zone_delay"]) for conflict in conflicts)
                total_corridor_delay += sum(float(conflict["corridor_delay"]) for conflict in conflicts)
                total_pick_zone_delay += sum(float(conflict["pick_zone_delay"]) for conflict in conflicts)
                total_place_zone_delay += sum(float(conflict["place_zone_delay"]) for conflict in conflicts)
                shared_zone_conflicts += sum(1 for conflict in conflicts if float(conflict["shared_zone_delay"]) > 0.0)
                corridor_conflicts += sum(1 for conflict in conflicts if float(conflict["corridor_delay"]) > 0.0)
                pick_zone_conflicts += sum(1 for conflict in conflicts if float(conflict["pick_zone_delay"]) > 0.0)
                place_zone_conflicts += sum(1 for conflict in conflicts if float(conflict["place_zone_delay"]) > 0.0)
                blocked_release_events += sum(int(conflict["blocked_release"]) for conflict in conflicts)
                interference_events += len(conflicts)
                scene_conditioned_conflicts += sum(1 for flag in scene_conditioned_flags if flag)
                warp_events_count += sum(int(conflict.get("warp_only_resolved", 0)) for conflict in conflicts)
                conflict_trace.append(
                    {
                        "task_id": task_instance.task_id,
                        "scene_id": str(getattr(task_instance, "scene_id", "scene_base")),
                        "scene_detour_required": bool(getattr(selected_plan, "scene_detour_required", False)),
                        "optimization_tier": str(getattr(selected_plan, "optimization_tier", "none")),
                        "worker_id": str(workers[worker_idx]["worker_id"]),
                        "arrival_time_s": round(float(arrival_time), 6),
                        "proposed_start_time_s": round(float(queued_start), 6),
                        "resolved_start_time_s": round(float(start_time), 6),
                        "conflict_count": len(conflicts),
                        "conflicts": tuple(
                            {
                                "other_reservation_id": str(conflict["other_plan"].get("reservation_id", "")),
                                "other_scene_id": str(conflict["other_plan"].get("scene_id", "scene_base")),
                                "other_scene_detour_required": bool(conflict["other_plan"].get("scene_detour_required", False)),
                                "scene_conditioned": bool(scene_conditioned_flags[idx]),
                                "delay_to_release_s": round(float(conflict["delay_to_release"]), 6),
                                "shared_zone_delay_s": round(float(conflict["shared_zone_delay"]), 6),
                                "corridor_delay_s": round(float(conflict["corridor_delay"]), 6),
                                "pick_zone_delay_s": round(float(conflict["pick_zone_delay"]), 6),
                                "place_zone_delay_s": round(float(conflict["place_zone_delay"]), 6),
                                "severity": round(float(conflict.get("severity", 0.0)), 6),
                                "buffer_gap_m": round(float(conflict.get("buffer_gap", 0.0)), 6),
                                "path_distance_m": round(float(conflict.get("path_distance", 0.0)), 6),
                                "blocked_release": bool(conflict.get("blocked_release", False)),
                            }
                            for idx, conflict in enumerate(conflicts)
                        ),
                    }
                )
                reservation_plan = _native_reservation_plan(
                    worker_id=worker_id,
                    task=task_instance,
                    plan=selected_plan,
                    start_time=start_time,
                    task_model=task_model,
                )

        execution_result = _simulate_native_execution(
            runtime=runtime,
            task=task_instance,
            nominal_plan=selected_plan,
            worker_id=worker_id,
            start_time=start_time,
            task_model=task_model,
            rng=rng,
        )
        start_time = float(execution_result["start_time_s"])
        executed_plan = execution_result["plan"]
        reservation_plan = _native_reservation_plan(
            worker_id=worker_id,
            task=task_instance,
            plan=executed_plan,
            start_time=start_time,
            task_model=task_model,
        )
        execution_conflicts = _detect_reservation_conflicts(
            reservation_plan,
            occupancy_index.active_plans(),
            task_model,
            occupancy_index=occupancy_index,
        )
        if execution_conflicts:
            optimized_plan, optimized_conflicts = _attempt_native_occupancy_replan(
                runtime=runtime,
                task=task_instance,
                current_plan=executed_plan,
                current_conflicts=execution_conflicts,
                occupancy_index=occupancy_index,
                task_model=task_model,
                worker_id=worker_id,
                start_time=start_time,
                trigger="execution_conflict",
            )
            if optimized_plan is not None:
                executed_plan = optimized_plan
                execution_result["plan"] = executed_plan
                reservation_plan = _native_reservation_plan(
                    worker_id=worker_id,
                    task=task_instance,
                    plan=executed_plan,
                    start_time=start_time,
                    task_model=task_model,
                )
                execution_conflicts = optimized_conflicts
                replanning_optimization_events += 1
                tier = str(getattr(executed_plan, "optimization_tier", "local_optimization"))
                replanning_optimization_tiers[tier] = replanning_optimization_tiers.get(tier, 0) + 1
            if execution_conflicts:
                occupancy_delay = max(float(conflict["delay_to_release"]) for conflict in execution_conflicts)
                start_time += occupancy_delay
                execution_result["occupancy_recovery_delay_s"] = round(occupancy_delay, 6)
                reservation_plan = _native_reservation_plan(
                    worker_id=worker_id,
                    task=task_instance,
                    plan=executed_plan,
                    start_time=start_time,
                    task_model=task_model,
                )
        wait_time = max(0.0, start_time - arrival_time)
        retry_count = int(execution_result["retry_count"])
        retry_delay = float(execution_result["retry_delay_s"])
        skipped = bool(execution_result["skipped"])
        retry_events += retry_count
        total_retry_delay += retry_delay
        actual_service_time = float(execution_result["actual_service_time_s"])
        congestion_delay = 0.0
        if not skipped:
            congestion_delay = _place_congestion_delay(
                task=task_mapping,
                task_model=task_model,
                start_time=start_time,
                service_time=actual_service_time,
                place_state=place_state,
                rng=rng,
            )
            actual_service_time += congestion_delay
            total_place_congestion_delay += congestion_delay

        reservation_plan = _rescale_reservation_plan_timing(reservation_plan, start_time, actual_service_time)
        end_time = float(reservation_plan["release_time"])
        if skipped:
            skipped_tasks += 1
        total_wait += wait_time
        total_busy_time += _busy_time_within_horizon(start_time, end_time, horizon)
        if end_time <= horizon and not skipped:
            completed += 1

        workers[worker_idx]["available_at"] = end_time
        workers[worker_idx]["reservation"] = reservation_plan
        occupancy_index.insert(reservation_plan)

        total_shared_zone_occupied_time += (
            float(reservation_plan["pick_end"]) - float(reservation_plan["pick_start"])
            + float(reservation_plan["place_end"]) - float(reservation_plan["place_start"])
        )
        total_corridor_occupied_time += (
            float(reservation_plan["transfer_end"]) - float(reservation_plan["transfer_start"])
        ) * float(reservation_plan.get("shared_volume_exposure", 1.0))
        motion_archetype_counts[executed_plan.archetype] = motion_archetype_counts.get(executed_plan.archetype, 0) + 1
        motion_shared_volume_total += float(executed_plan.shared_volume_exposure)
        motion_local_zone_total += float(executed_plan.local_zone_exposure)
        motion_blocked_release_risk_total += float(executed_plan.blocked_release_risk)
        motion_packaging_risk_total += float(executed_plan.packaging_violation_risk)
        motion_stiffness_total += float(reservation_plan.get("manifold_stiffness", 0.0))
        execution_perturbed_tasks += int(execution_result["perturbed"])
        execution_recovery_delay_total += float(execution_result["recovery_delay_s"]) + float(
            execution_result.get("occupancy_recovery_delay_s", 0.0)
        )
        execution_state_error_total += float(execution_result["state_error_norm_m"])
        execution_latency_total += float(execution_result["latency_s"])
        execution_recovery_events += int(execution_result["recovery_event"])
        execution_replan_events += int(execution_result["replan_event"])
        execution_failure_events += int(execution_result["failure_event"])
        execution_trace.append(
            {
                "task_id": task_instance.task_id,
                "scene_id": str(getattr(task_instance, "scene_id", "scene_base")),
                "worker_id": worker_id,
                "arrival_time_s": round(float(arrival_time), 6),
                "nominal_start_time_s": round(float(queued_start), 6),
                "resolved_start_time_s": round(float(start_time), 6),
                "nominal_plan": _serialize_native_execution_plan(selected_plan),
                "executed_plan": _serialize_native_execution_plan(executed_plan),
                "execution": _serialize_execution_result(execution_result),
            }
        )

    throughput = completed / horizon
    utilisation = min(1.0, total_busy_time / max(1e-9, len(workers) * horizon))
    waiting_avg = total_wait / max(1, arrivals)
    queue_event_fraction = queue_events / max(1, arrivals)
    blocking_event_fraction = blocking_events / max(1, arrivals)
    avg_service_time = total_busy_time / max(1, completed + skipped_tasks)
    reservation_delay_avg = total_reservation_delay / max(1, arrivals)
    shared_zone_pressure = total_shared_zone_delay / max(0.1, arrivals * max(0.1, avg_service_time))
    corridor_pressure = total_corridor_delay / max(0.1, arrivals * max(0.1, avg_service_time))
    interference_pressure = interference_events / max(1, arrivals * len(workers))
    shared_zone_occupied_fraction = total_shared_zone_occupied_time / max(0.1, len(workers) * horizon)
    corridor_occupied_fraction = total_corridor_occupied_time / max(0.1, len(workers) * horizon)
    stiffness_pressure = min(1.0, motion_stiffness_total / max(1, arrivals))
    non_direct_count = sum(count for archetype, count in motion_archetype_counts.items() if archetype != "direct_corridor")
    selected_archetype = max(motion_archetype_counts, key=motion_archetype_counts.get, default="none")
    conflict_penalty = min(
        1.0,
        0.25 * (shared_zone_pressure / (1.0 + shared_zone_pressure))
        + 0.25 * (corridor_pressure / (1.0 + corridor_pressure))
        + 0.15 * interference_pressure
        + 0.15 * min(1.0, shared_zone_occupied_fraction)
        + 0.15 * min(1.0, corridor_occupied_fraction)
        + 0.05 * min(1.0, blocked_release_events / max(1, arrivals))
        + 0.16 * stiffness_pressure,
    )

    return CoordinationResult(
        evaluation_mode="native_mode",
        throughput=round(throughput, 6),
        mover_utilisation=round(utilisation, 6),
        waiting_time_s=round(waiting_avg, 6),
        conflict_penalty=round(conflict_penalty, 6),
        completed_tasks=completed,
        queue_delay_s=round(total_queue_delay / max(1, arrivals), 6),
        blocking_delay_s=round(reservation_delay_avg, 6),
        interference_events=int(interference_events),
        queue_event_fraction=round(queue_event_fraction, 6),
        blocking_event_fraction=round(blocking_event_fraction, 6),
        burst_arrival_fraction=round(burst_arrivals / max(1, arrivals), 6),
        place_congestion_delay_s=round(total_place_congestion_delay / max(1, arrivals), 6),
        retry_delay_s=round(total_retry_delay / max(1, arrivals), 6),
        retry_event_fraction=round(retry_events / max(1, arrivals), 6),
        retry_events=int(retry_events),
        skipped_tasks=int(skipped_tasks),
        skipped_task_fraction=round(skipped_tasks / max(1, arrivals), 6),
        reservation_delay_s=round(total_reservation_delay / max(1, arrivals), 6),
        shared_zone_delay_s=round(total_shared_zone_delay / max(1, arrivals), 6),
        corridor_delay_s=round(total_corridor_delay / max(1, arrivals), 6),
        shared_zone_conflicts=int(shared_zone_conflicts),
        corridor_conflicts=int(corridor_conflicts),
        pick_zone_delay_s=round(total_pick_zone_delay / max(1, arrivals), 6),
        place_zone_delay_s=round(total_place_zone_delay / max(1, arrivals), 6),
        pick_zone_conflicts=int(pick_zone_conflicts),
        place_zone_conflicts=int(place_zone_conflicts),
        blocked_release_events=int(blocked_release_events),
        shared_zone_occupied_fraction=round(shared_zone_occupied_fraction, 6),
        corridor_occupied_fraction=round(corridor_occupied_fraction, 6),
        motion_archetype_selection_counts={key: int(value) for key, value in sorted(motion_archetype_counts.items())},
        motion_non_direct_selection_rate=round(non_direct_count / max(1, arrivals), 6),
        motion_shared_volume_exposure_mean=round(motion_shared_volume_total / max(1, arrivals), 6),
        motion_local_zone_exposure_mean=round(motion_local_zone_total / max(1, arrivals), 6),
        motion_blocked_release_risk_mean=round(motion_blocked_release_risk_total / max(1, arrivals), 6),
        motion_packaging_violation_risk_mean=round(motion_packaging_risk_total / max(1, arrivals), 6),
        motion_selected_archetype=selected_archetype,
        motion_manifold_stiffness_mean=round(motion_stiffness_total / max(1, arrivals), 6),
        scene_conditioned_conflicts=int(scene_conditioned_conflicts),
        scene_detour_reservations=int(scene_detour_reservations),
        coordination_warp_events_count=int(warp_events_count),
        execution_perturbed_task_fraction=round(execution_perturbed_tasks / max(1, arrivals), 6),
        execution_recovery_delay_s=round(execution_recovery_delay_total / max(1, arrivals), 6),
        execution_state_error_mean_m=round(execution_state_error_total / max(1, arrivals), 6),
        execution_latency_mean_s=round(execution_latency_total / max(1, arrivals), 6),
        execution_recovery_event_fraction=round(execution_recovery_events / max(1, arrivals), 6),
        execution_replan_event_fraction=round(execution_replan_events / max(1, arrivals), 6),
        execution_failure_event_fraction=round(execution_failure_events / max(1, arrivals), 6),
        execution_recovery_events=int(execution_recovery_events),
        execution_replan_events=int(execution_replan_events),
        execution_failure_events=int(execution_failure_events),
        replanning_optimization_event_fraction=round(replanning_optimization_events / max(1, arrivals), 6),
        replanning_optimization_events=int(replanning_optimization_events),
        replanning_optimization_selected_tier=max(
            replanning_optimization_tiers,
            key=replanning_optimization_tiers.get,
            default="none",
        ),
        evaluated_task_count=int(arrivals),
        evaluated_scene_count=max(1, len(evaluated_scene_ids)),
        occupancy_query_count=int(occupancy_index.query_count),
        conflict_resolution_count=int(conflict_resolution_count),
        occupancy_conflict_trace=tuple(conflict_trace),
        execution_trace=tuple(execution_trace),
    )


def _select_worker(
    candidate: dict[str, Any],
    workers: list[dict[str, Any]],
    task: dict[str, Any],
    trajectory_time_s: float,
    arrival_time: float,
    task_model: dict[str, Any],
    reservation_table: list[dict[str, Any]],
    occupancy_index: ReservationOccupancyIndex | None = None,
) -> tuple[int, float, Any | None]:
    best_idx = 0
    best_finish = float("inf")
    best_objective = float("inf")
    best_service = max(0.05, trajectory_time_s)
    best_motion = None
    if direct_corridor_only(task_model):
        for idx, worker in enumerate(workers):
            service_time, motion_plan = _service_time(candidate, worker, task, trajectory_time_s, task_model)
            predicted_start = max(arrival_time, float(worker["available_at"]))
            predicted_finish = predicted_start + service_time
            if predicted_finish < best_finish:
                best_idx = idx
                best_finish = predicted_finish
                best_service = service_time
                best_motion = motion_plan
        return (best_idx, best_service, best_motion)
    for idx, worker in enumerate(workers):
        service_time, motion_plan = _service_time(candidate, worker, task, trajectory_time_s, task_model)
        predicted_start = max(arrival_time, float(worker["available_at"]))
        reservation_metrics = _preview_reservation_load(
            candidate=candidate,
            reservation_table=reservation_table,
            occupancy_index=occupancy_index,
            worker=worker,
            task=task,
            proposed_start=predicted_start,
            service_time=service_time,
            task_model=task_model,
            motion_plan=motion_plan,
        )
        predicted_finish = predicted_start + service_time + float(reservation_metrics["reservation_delay"])
        predicted_objective = predicted_finish + 0.15 * float(
            reservation_metrics.get("conflict_load", 0.0)
        )
        if predicted_objective < best_objective or (
            predicted_objective <= best_objective + 1e-9 and predicted_finish < best_finish
        ):
            best_idx = idx
            best_finish = predicted_finish
            best_objective = predicted_objective
            best_service = service_time
            best_motion = motion_plan
    return (best_idx, best_service, best_motion)


def _resolve_reservations(
    candidate: dict[str, Any],
    reservation_table: list[dict[str, Any]],
    occupancy_index: ReservationOccupancyIndex | None,
    worker: dict[str, Any],
    task: dict[str, Any],
    proposed_start: float,
    service_time: float,
    task_model: dict[str, Any],
    motion_plan: Any | None = None,
    commit: bool = True,
) -> tuple[float, dict[str, float | int]]:
    start_time = proposed_start
    conflict_gain = _coordination_conflict_gain(candidate)
    total_shared_zone_delay = 0.0
    total_corridor_delay = 0.0
    total_pick_zone_delay = 0.0
    total_place_zone_delay = 0.0
    shared_zone_conflicts = 0
    corridor_conflicts = 0
    pick_zone_conflicts = 0
    place_zone_conflicts = 0
    interference_events = 0
    blocked_release_events = 0
    warp_events = 0
    conflict_load = 0.0
    conflict_resolution_count = 0
    plan = _reservation_plan(candidate, worker, task, start_time, service_time, task_model, motion_plan=motion_plan)
    for _ in range(len(reservation_table) + 6):
        conflicts = _detect_reservation_conflicts(plan, reservation_table, task_model, occupancy_index=occupancy_index)
        if not conflicts:
            return (
                start_time,
                {
                    "reservation_delay": round((start_time - proposed_start), 6),
                    "shared_zone_delay": round(total_shared_zone_delay, 6),
                    "corridor_delay": round(total_corridor_delay, 6),
                    "shared_zone_conflicts": shared_zone_conflicts,
                    "corridor_conflicts": corridor_conflicts,
                    "pick_zone_delay": round(total_pick_zone_delay, 6),
                    "place_zone_delay": round(total_place_zone_delay, 6),
                    "pick_zone_conflicts": pick_zone_conflicts,
                    "place_zone_conflicts": place_zone_conflicts,
                    "blocked_release_events": blocked_release_events,
                    "interference_events": interference_events,
                    "warp_events": warp_events,
                    "conflict_resolution_count": conflict_resolution_count,
                    "conflict_load": round(conflict_load, 6),
                },
            )
        updated = False
        conflict_resolution_count += len(conflicts)
        for conflict in conflicts:
            interference_events += conflict_gain
            conflict_load += float(conflict.get("severity", 0.0))
            total_shared_zone_delay += float(conflict["shared_zone_delay"])
            total_corridor_delay += float(conflict["corridor_delay"])
            total_pick_zone_delay += float(conflict["pick_zone_delay"])
            total_place_zone_delay += float(conflict["place_zone_delay"])
            if float(conflict["shared_zone_delay"]) > 0.0:
                shared_zone_conflicts += conflict_gain
            if float(conflict["corridor_delay"]) > 0.0:
                corridor_conflicts += conflict_gain
            if float(conflict["pick_zone_delay"]) > 0.0:
                pick_zone_conflicts += conflict_gain
            if float(conflict["place_zone_delay"]) > 0.0:
                place_zone_conflicts += conflict_gain
            blocked_release_events += int(conflict["blocked_release"])
            negotiated_plan, negotiation = _negotiate_reservation_conflict(
                plan=plan,
                other_plan=conflict["other_plan"],
                conflict=conflict,
                task_model=task_model,
            )
            plan = negotiated_plan
            start_time = float(plan["pick_start"])
            if int(negotiation.get("warp_events", 0)) > 0:
                warp_events += int(negotiation["warp_events"])
            if float(negotiation.get("delay_added", 0.0)) > 0.0:
                updated = True
        if not updated and all(int(conflict.get("warp_only_resolved", 0)) > 0 for conflict in conflicts):
            break
        if not updated:
            start_time += max(0.01, max(float(conflict["delay_to_release"]) for conflict in conflicts))
            plan = _reservation_plan(candidate, worker, task, start_time, service_time, task_model, motion_plan=motion_plan)
    return (
        start_time,
        {
            "reservation_delay": round((start_time - proposed_start), 6),
            "shared_zone_delay": round(total_shared_zone_delay, 6),
            "corridor_delay": round(total_corridor_delay, 6),
            "shared_zone_conflicts": shared_zone_conflicts,
            "corridor_conflicts": corridor_conflicts,
            "pick_zone_delay": round(total_pick_zone_delay, 6),
            "place_zone_delay": round(total_place_zone_delay, 6),
            "pick_zone_conflicts": pick_zone_conflicts,
            "place_zone_conflicts": place_zone_conflicts,
            "blocked_release_events": blocked_release_events,
            "interference_events": interference_events,
            "warp_events": warp_events,
            "conflict_resolution_count": conflict_resolution_count,
            "conflict_load": round(conflict_load, 6),
        },
    )


def _preview_reservation_load(
    *,
    candidate: dict[str, Any],
    reservation_table: list[dict[str, Any]],
    occupancy_index: ReservationOccupancyIndex | None,
    worker: dict[str, Any],
    task: dict[str, Any],
    proposed_start: float,
    service_time: float,
    task_model: dict[str, Any],
    motion_plan: Any | None,
) -> dict[str, float]:
    preview_plan = _reservation_plan(
        candidate,
        worker,
        task,
        proposed_start,
        service_time,
        task_model,
        motion_plan=motion_plan,
    )
    active = [
        item
        for item in reservation_table[-16:]
        if float(item["release_time"]) > proposed_start and float(item["pick_start"]) < preview_plan["place_end"]
    ]
    conflicts = _detect_reservation_conflicts(preview_plan, active, task_model, occupancy_index=occupancy_index)
    if not conflicts:
        return {"reservation_delay": 0.0, "conflict_load": 0.0}
    best_delay = max(float(conflict["delay_to_release"]) for conflict in conflicts)
    conflict_load = sum(float(conflict.get("severity", 0.0)) for conflict in conflicts)
    return {
        "reservation_delay": round(best_delay, 6),
        "conflict_load": round(conflict_load, 6),
    }


def _resolve_direct_reservations_fast_workers(
    *,
    candidate: dict[str, Any],
    workers: list[dict[str, Any]],
    worker_idx: int,
    task: dict[str, Any],
    proposed_start: float,
    service_time: float,
    task_model: dict[str, Any],
) -> tuple[float, dict[str, float | int]]:
    start_time = proposed_start
    total_shared_zone_delay = 0.0
    total_corridor_delay = 0.0
    total_pick_zone_delay = 0.0
    total_place_zone_delay = 0.0
    shared_zone_conflicts = 0
    corridor_conflicts = 0
    pick_zone_conflicts = 0
    place_zone_conflicts = 0
    interference_events = 0
    blocked_release_events = 0
    conflict_resolution_count = 0
    conflict_gain = _coordination_conflict_gain(candidate)
    worker = workers[worker_idx]
    for _ in range(len(workers) + 4):
        plan = _reservation_plan_direct_fast(candidate, worker, task, start_time, service_time, task_model)
        next_start = start_time
        shared_hit = False
        corridor_hit = False
        for idx, other in enumerate(workers):
            if idx == worker_idx or other.get("reservation") is None:
                continue
            other_plan = other["reservation"]
            if float(other_plan["release_time"]) <= start_time:
                continue
            conflict = _reservation_conflict(candidate, worker, other, plan, other_plan, task_model)
            if not conflict["conflict"]:
                continue
            conflict_resolution_count += 1
            interference_events += conflict_gain
            next_start = max(next_start, start_time + float(conflict["delay_to_release"]))
            total_shared_zone_delay += float(conflict["shared_zone_delay"])
            total_corridor_delay += float(conflict["corridor_delay"])
            total_pick_zone_delay += float(conflict["pick_zone_delay"])
            total_place_zone_delay += float(conflict["place_zone_delay"])
            if float(conflict["shared_zone_delay"]) > 0.0:
                shared_zone_conflicts += conflict_gain
                shared_hit = True
            if float(conflict["corridor_delay"]) > 0.0:
                corridor_conflicts += conflict_gain
                corridor_hit = True
            if float(conflict["pick_zone_delay"]) > 0.0:
                pick_zone_conflicts += conflict_gain
            if float(conflict["place_zone_delay"]) > 0.0:
                place_zone_conflicts += conflict_gain
            blocked_release_events += int(conflict["blocked_release"])
        if next_start <= start_time + 1e-9:
            break
        if not shared_hit and not corridor_hit:
            break
        start_time = next_start
    return (
        start_time,
        {
            "reservation_delay": round((start_time - proposed_start), 6),
            "shared_zone_delay": round(total_shared_zone_delay, 6),
            "corridor_delay": round(total_corridor_delay, 6),
            "shared_zone_conflicts": shared_zone_conflicts,
            "corridor_conflicts": corridor_conflicts,
            "pick_zone_delay": round(total_pick_zone_delay, 6),
            "place_zone_delay": round(total_place_zone_delay, 6),
            "pick_zone_conflicts": pick_zone_conflicts,
            "place_zone_conflicts": place_zone_conflicts,
            "blocked_release_events": blocked_release_events,
            "interference_events": interference_events,
            "warp_events": 0,
            "conflict_resolution_count": conflict_resolution_count,
            "conflict_load": round(total_shared_zone_delay + total_corridor_delay, 6),
        },
    )


def _reservation_plan(
    candidate: dict[str, Any],
    worker: dict[str, Any],
    task: dict[str, Any],
    start_time: float,
    service_time: float,
    task_model: dict[str, Any],
    motion_plan: Any | None = None,
) -> dict[str, Any]:
    if motion_plan is not None:
        pick_fraction, transfer_fraction, place_fraction = tuple(getattr(motion_plan, "phase_profile", _phase_profile(candidate)))
    else:
        pick_fraction, transfer_fraction, place_fraction = _phase_profile(candidate)
    pick_duration = max(0.05, service_time * pick_fraction)
    transfer_duration = max(0.08, service_time * transfer_fraction)
    place_duration = max(0.05, service_time * place_fraction)
    total = pick_duration + transfer_duration + place_duration
    if total > 0.0 and abs(total - service_time) > 1e-9:
        scale = service_time / total
        pick_duration *= scale
        transfer_duration *= scale
        place_duration *= scale
    pick_point = (task["pick"][0], task["pick"][1], float(task["pick_height_m"]))
    place_point = (task["place"][0], task["place"][1], float(task["place_height_m"]))
    if motion_plan is not None:
        transfer_polyline = tuple(tuple(point) for point in getattr(motion_plan, "waypoints", (pick_point, place_point)))
        transfer_mid = transfer_polyline[min(len(transfer_polyline) - 1, len(transfer_polyline) // 2)]
        shared_volume_exposure = float(getattr(motion_plan, "shared_volume_exposure", 1.0))
        local_zone_exposure = float(getattr(motion_plan, "local_zone_exposure", 0.0))
        blocked_release_risk = float(getattr(motion_plan, "blocked_release_risk", 0.0))
        packaging_violation_risk = float(getattr(motion_plan, "packaging_violation_risk", 0.0))
        clearance_margin = float(getattr(motion_plan, "clearance_margin", 0.0))
        zone_exposure_map = dict(getattr(motion_plan, "zone_exposure_map", {}))
        archetype = str(getattr(motion_plan, "archetype", "direct_corridor"))
    else:
        transfer_mid = (
            0.5 * (pick_point[0] + place_point[0]),
            0.5 * (pick_point[1] + place_point[1]),
            0.5 * (pick_point[2] + place_point[2]) + _vertical_relief(candidate, task_model),
        )
        transfer_polyline = (pick_point, transfer_mid, place_point)
        shared_volume_exposure = 1.0
        local_zone_exposure = 0.0
        blocked_release_risk = 0.0
        packaging_violation_risk = 0.0
        clearance_margin = 0.0
        zone_exposure_map = {
            "source_local": round(pick_fraction, 6),
            "destination_local": round(place_fraction, 6),
            "shared_corridor": round(transfer_fraction, 6),
            "high_clearance": 0.0,
            "safe_shell": 0.0,
            "congested_release_band": round(place_fraction, 6),
        }
        archetype = "direct_corridor"
    pick_end = start_time + pick_duration
    transfer_end = pick_end + transfer_duration
    place_end = transfer_end + place_duration
    dynamic = _dynamic_reservation_state(candidate, task_model, transfer_polyline, transfer_duration, motion_plan)
    return {
        "pick_start": start_time,
        "pick_end": pick_end,
        "transfer_start": pick_end,
        "transfer_end": transfer_end,
        "place_start": transfer_end,
        "place_end": place_end,
        "release_time": place_end,
        "pick_point": pick_point,
        "place_point": place_point,
        "transfer_mid": transfer_mid,
        "transfer_polyline": transfer_polyline,
        "worker_anchor": (float(worker["anchor_x"]), float(worker["anchor_y"])),
        "worker_point": (float(worker["anchor_x"]), float(worker["anchor_y"]), _vertical_relief(candidate, task_model)),
        "archetype": archetype,
        "shared_volume_exposure": shared_volume_exposure,
        "local_zone_exposure": local_zone_exposure,
        "blocked_release_risk": blocked_release_risk,
        "packaging_violation_risk": packaging_violation_risk,
        "clearance_margin": clearance_margin,
        "zone_exposure_map": zone_exposure_map,
        "motion_plan": motion_plan,
        "transfer_duration": transfer_duration,
        "buffer_radius_m": dynamic["buffer_radius_m"],
        "buffer_forward_extension_m": dynamic["buffer_forward_extension_m"],
        "avg_speed_m_per_s": dynamic["avg_speed_m_per_s"],
        "traction_ratio": dynamic["traction_ratio"],
        "manifold_stiffness": dynamic["manifold_stiffness"],
        "warp_compression": 0.0,
        "shape_warped": False,
        "reservation_vector": dynamic["reservation_vector"],
        "candidate_family": str(candidate.get("family", "")),
        "candidate_params": dict(candidate.get("parameters", {})),
    }


def _native_reservation_plan(
    *,
    worker_id: str,
    task: Any,
    plan: NativeTrajectoryPlan,
    start_time: float,
    task_model: dict[str, Any],
) -> dict[str, Any]:
    """Build a family-independent reservation plan from a native trajectory."""

    total_time = max(0.1, float(plan.total_time_s))
    pick_duration = 0.22 * total_time
    place_duration = 0.22 * total_time
    transfer_duration = max(0.08, total_time - pick_duration - place_duration)
    pick_point = tuple(float(value) for value in task.pick_point)
    place_point = tuple(float(value) for value in task.place_point)
    transfer_polyline = _native_plan_polyline(plan, pick_point, place_point)
    transfer_mid = transfer_polyline[min(len(transfer_polyline) - 1, len(transfer_polyline) // 2)]
    pick_end = start_time + pick_duration
    transfer_end = pick_end + transfer_duration
    place_end = transfer_end + place_duration
    avg_speed = _polyline_length_3d(transfer_polyline) / max(0.08, transfer_duration)
    buffer_radius = max(0.05, 0.5 * float(task.object_diameter_m) + 0.04)
    buffer_forward_extension = avg_speed * 0.04
    stiffness = _compute_manifold_stiffness(
        packaging_risk=float(plan.packaging_violation_risk),
        clearance_margin=float(plan.clearance_margin),
        traction_ratio=max(0.0, float(plan.tangential_force_n) / max(1.0, float(plan.traction_limit_force_n))),
        family="native_runtime",
    )
    return {
        "reservation_id": f"{worker_id}:{task.task_id}:{start_time:.6f}",
        "scene_id": str(getattr(task, "scene_id", "scene_base")),
        "pick_start": start_time,
        "pick_end": pick_end,
        "transfer_start": pick_end,
        "transfer_end": transfer_end,
        "place_start": transfer_end,
        "place_end": place_end,
        "release_time": place_end,
        "pick_point": pick_point,
        "place_point": place_point,
        "transfer_mid": transfer_mid,
        "transfer_polyline": transfer_polyline,
        "worker_anchor": (0.0, 0.0),
        "worker_point": pick_point,
        "archetype": str(plan.archetype),
        "shared_volume_exposure": float(plan.shared_volume_exposure),
        "local_zone_exposure": float(plan.local_zone_exposure),
        "blocked_release_risk": float(plan.blocked_release_risk),
        "packaging_violation_risk": float(plan.packaging_violation_risk),
        "clearance_margin": float(plan.clearance_margin),
        "scene_obstacle_count": int(getattr(plan, "scene_obstacle_count", 0)),
        "scene_direct_path_blocked": bool(getattr(plan, "scene_direct_path_blocked", False)),
        "scene_detour_required": bool(getattr(plan, "scene_detour_required", False)),
        "scene_obstacle_pressure": float(getattr(plan, "scene_obstacle_pressure", 0.0)),
        "zone_exposure_map": {
            "source_local": round(pick_duration / total_time, 6),
            "destination_local": round(place_duration / total_time, 6),
            "shared_corridor": round(transfer_duration / total_time, 6),
            "high_clearance": round(max(0.0, float(plan.vertical_path_m) / max(0.1, float(plan.path_length_m))), 6),
            "safe_shell": round(0.4 if str(plan.archetype) == "safe_shell" else 0.0, 6),
            "congested_release_band": round(place_duration / total_time, 6),
        },
        "motion_plan": plan,
        "transfer_duration": transfer_duration,
        "buffer_radius_m": round(buffer_radius, 6),
        "buffer_forward_extension_m": round(buffer_forward_extension, 6),
        "avg_speed_m_per_s": round(avg_speed, 6),
        "traction_ratio": round(max(0.0, float(plan.tangential_force_n) / max(1.0, float(plan.traction_limit_force_n))), 6),
        "manifold_stiffness": round(stiffness, 6),
        "warp_compression": 0.0,
        "shape_warped": False,
        "reservation_vector": _polyline_direction_3d(transfer_polyline),
        "candidate_family": "native_runtime",
        "candidate_params": {},
    }


def _is_scene_conditioned_conflict(task: Any, plan: NativeTrajectoryPlan, conflict: dict[str, Any]) -> bool:
    current_scene = str(getattr(task, "scene_id", "scene_base"))
    other_scene = str(conflict.get("other_plan", {}).get("scene_id", "scene_base"))
    if current_scene != "scene_base" or other_scene != "scene_base":
        return True
    if bool(getattr(plan, "scene_detour_required", False)):
        return True
    return bool(conflict.get("other_plan", {}).get("scene_detour_required", False))


def _execution_uncertainty_config(task_model: dict[str, Any]) -> dict[str, Any]:
    config = task_model.get("execution_uncertainty", {})
    if not isinstance(config, dict):
        config = {}
    return {
        "enabled": bool(config.get("enabled", False)),
        "arrival_perturbation_s": _range_tuple(config.get("arrival_perturbation_s", (0.0, 0.0))),
        "latency_spread_s": _range_tuple(config.get("latency_spread_s", (0.0, 0.0))),
        "response_time_scale": _range_tuple(config.get("response_time_scale", (1.0, 1.0))),
        "state_estimation_error_m": _vector_tuple(config.get("state_estimation_error_m", (0.0, 0.0, 0.0))),
        "grasp_execution_error_m": _vector_tuple(config.get("grasp_execution_error_m", (0.0, 0.0, 0.0))),
        "place_execution_error_m": _vector_tuple(config.get("place_execution_error_m", (0.0, 0.0, 0.0))),
        "recovery_state_error_trigger_m": float(config.get("recovery_state_error_trigger_m", 0.025)),
        "recovery_clearance_margin_trigger_m": float(config.get("recovery_clearance_margin_trigger_m", 0.05)),
        "recovery_delay_s": _range_tuple(config.get("recovery_delay_s", (0.0, 0.0))),
        "replan_delay_s": _range_tuple(config.get("replan_delay_s", (0.0, 0.0))),
        "replan_on_scene_blocking": bool(config.get("replan_on_scene_blocking", True)),
        "max_recovery_attempts": max(0, int(config.get("max_recovery_attempts", 0))),
    }


def _replanning_optimization_config(task_model: dict[str, Any]) -> dict[str, Any]:
    config = task_model.get("replanning_optimization", {})
    if not isinstance(config, dict):
        config = {}
    return {
        "enabled": bool(config.get("enabled", False)),
        "occupancy_aware_active": bool(config.get("occupancy_aware_active", False)),
    }


def _simulate_native_execution(
    *,
    runtime: Any,
    task: Any,
    nominal_plan: NativeTrajectoryPlan,
    worker_id: str,
    start_time: float,
    task_model: dict[str, Any],
    rng: random.Random,
) -> dict[str, Any]:
    config = _execution_uncertainty_config(task_model)
    base_task = task_instance_to_mapping(task)
    if not config["enabled"]:
        return {
            "perturbed": False,
            "start_time_s": round(float(start_time), 6),
            "actual_service_time_s": round(float(nominal_plan.total_time_s), 6),
            "latency_s": 0.0,
            "arrival_delay_s": 0.0,
            "retry_count": 0,
            "retry_delay_s": 0.0,
            "recovery_delay_s": 0.0,
            "recovery_event": False,
            "replan_event": False,
            "failure_event": False,
            "skipped": False,
            "state_error_norm_m": 0.0,
            "grasp_error_norm_m": 0.0,
            "place_error_norm_m": 0.0,
            "plan": nominal_plan,
            "nominal_plan": nominal_plan,
            "recovery_action": "none",
            "recovery_attempt_count": 0,
            "occupancy_recovery_delay_s": 0.0,
            "optimization_replan_used": False,
        }

    arrival_delay = max(0.0, _sample_range(rng, config["arrival_perturbation_s"]))
    latency_s = max(0.0, _sample_range(rng, config["latency_spread_s"]))
    response_scale = max(0.6, _sample_range(rng, config["response_time_scale"]))
    state_error = _sample_vector(rng, config["state_estimation_error_m"])
    grasp_error = _sample_vector(rng, config["grasp_execution_error_m"])
    place_error = _sample_vector(rng, config["place_execution_error_m"])
    state_error_norm = _distance3((0.0, 0.0, 0.0), state_error)
    grasp_error_norm = _distance3((0.0, 0.0, 0.0), grasp_error)
    place_error_norm = _distance3((0.0, 0.0, 0.0), place_error)
    actual_start = float(start_time) + arrival_delay + latency_s

    retry_count = 0
    retry_delay_s = 0.0
    recovery_delay_s = 0.0
    recovery_event = False
    replan_event = False
    failure_event = False
    skipped = False
    recovery_action = "none"
    recovery_attempt_count = 0
    executed_plan = nominal_plan

    base_failure_probability = max(
        0.0,
        min(0.95, float(task_model.get("failure_handling", {}).get("grasp_failure_probability", 0.0))),
    )
    failure_pressure = min(
        1.5,
        0.45 * (state_error_norm / max(1e-6, config["recovery_state_error_trigger_m"]))
        + 0.4 * (grasp_error_norm / max(1e-6, config["recovery_state_error_trigger_m"]))
        + 0.25 * (place_error_norm / max(1e-6, config["recovery_state_error_trigger_m"]))
        + 0.18 * float(getattr(nominal_plan, "scene_obstacle_pressure", 0.0))
        + 0.3
        * max(
            0.0,
            config["recovery_clearance_margin_trigger_m"] - float(getattr(nominal_plan, "clearance_margin", 0.0)),
        )
        / max(1e-6, config["recovery_clearance_margin_trigger_m"]),
    )
    requires_recovery = (
        failure_pressure >= 1.0
        or rng.random() < min(0.95, base_failure_probability + 0.2 * failure_pressure)
    )
    if requires_recovery:
        recovery_event = True
        recovery_attempt_count = 1
        severe_clearance = float(getattr(nominal_plan, "clearance_margin", 0.0)) < float(
            config["recovery_clearance_margin_trigger_m"]
        )
        if bool(config["replan_on_scene_blocking"]) and (
            severe_clearance or bool(getattr(nominal_plan, "scene_direct_path_blocked", False))
        ):
            recovery_action = "local_replan"
            replan_event = True
            recovery_delay_s += max(0.0, _sample_range(rng, config["replan_delay_s"]))
            replanned_task = replace(
                task,
                task_id=f"{task.task_id}::recovery",
                pick_point=_clamp_point(_add3(task.pick_point, _add3(state_error, grasp_error)), runtime.workspace),
                place_point=_clamp_point(_add3(task.place_point, _add3(state_error, place_error)), runtime.workspace),
            )
            replanned_bundle = replan_machine_task_trajectory(
                runtime,
                replanned_task,
                task_model,
                nominal_plan,
                trigger="execution_recovery",
            )
            if replanned_bundle.selected is None:
                replanned_bundle = plan_machine_task_trajectory(runtime, replanned_task, task_model)
            if replanned_bundle.selected is not None and replanned_bundle.selected.feasible:
                executed_plan = replanned_bundle.selected
                if failure_pressure >= 1.25 and float(executed_plan.clearance_margin) < float(
                    config["recovery_clearance_margin_trigger_m"]
                ):
                    failure_event = True
                    skipped = True
            else:
                failure_event = True
                skipped = True
        else:
            recovery_action = "settle_and_retry"
            recovery_delay_s += max(0.0, _sample_range(rng, config["recovery_delay_s"]))
            retry_count, retry_delay_s, skipped = _failure_adjustment(
                task=base_task,
                task_model=task_model,
                base_service_time=float(nominal_plan.total_time_s),
                rng=rng,
            )
            failure_event = bool(skipped)

        if failure_event and recovery_attempt_count < int(config["max_recovery_attempts"]):
            recovery_attempt_count += 1
            recovery_delay_s += max(0.0, _sample_range(rng, config["recovery_delay_s"]))
            failure_event = False
            skipped = False

    actual_service_time = max(
        0.05,
        float(executed_plan.total_time_s) * response_scale + retry_delay_s + recovery_delay_s,
    )
    if failure_event and retry_count <= 0:
        retry_count = 1
    return {
        "perturbed": bool(
            arrival_delay > 0.0
            or latency_s > 0.0
            or state_error_norm > 0.0
            or grasp_error_norm > 0.0
            or place_error_norm > 0.0
            or recovery_event
        ),
        "start_time_s": round(actual_start, 6),
        "actual_service_time_s": round(actual_service_time, 6),
        "latency_s": round(latency_s, 6),
        "arrival_delay_s": round(arrival_delay, 6),
        "retry_count": int(retry_count),
        "retry_delay_s": round(retry_delay_s, 6),
        "recovery_delay_s": round(recovery_delay_s, 6),
        "recovery_event": bool(recovery_event),
        "replan_event": bool(replan_event),
        "failure_event": bool(failure_event),
        "skipped": bool(skipped),
        "state_error_norm_m": round(state_error_norm, 6),
        "grasp_error_norm_m": round(grasp_error_norm, 6),
        "place_error_norm_m": round(place_error_norm, 6),
        "state_error_vector_m": [round(float(value), 6) for value in state_error],
        "grasp_error_vector_m": [round(float(value), 6) for value in grasp_error],
        "place_error_vector_m": [round(float(value), 6) for value in place_error],
        "response_scale": round(response_scale, 6),
        "plan": executed_plan,
        "nominal_plan": nominal_plan,
        "recovery_action": recovery_action,
        "recovery_attempt_count": int(recovery_attempt_count),
        "occupancy_recovery_delay_s": 0.0,
        "optimization_replan_used": _optimization_tier_used(executed_plan),
        "worker_id": worker_id,
    }


def _serialize_native_execution_plan(plan: NativeTrajectoryPlan) -> dict[str, Any]:
    return {
        "task_id": str(plan.task_id),
        "archetype": str(plan.archetype),
        "planner_mode": str(plan.planner_mode),
        "total_time_s": round(float(plan.total_time_s), 6),
        "clearance_margin": round(float(plan.clearance_margin), 6),
        "scene_detour_required": bool(getattr(plan, "scene_detour_required", False)),
        "scene_direct_path_blocked": bool(getattr(plan, "scene_direct_path_blocked", False)),
        "scene_obstacle_pressure": round(float(getattr(plan, "scene_obstacle_pressure", 0.0)), 6),
        "constraining_geometry_id": str(getattr(plan, "constraining_geometry_id", "")),
        "constraining_geometry_type": str(getattr(plan, "constraining_geometry_type", "")),
        "refinement_tier": str(getattr(plan, "refinement_tier", "topology_only")),
        "refinement_iteration": int(getattr(plan, "refinement_iteration", 0)),
        "optimization_tier": str(getattr(plan, "optimization_tier", "none")),
        "optimization_iteration": int(getattr(plan, "optimization_iteration", 0)),
        "optimization_trigger": str(getattr(plan, "optimization_trigger", "none")),
        "segment_count": len(getattr(plan, "segments", ()) or ()),
    }


def _serialize_execution_result(result: dict[str, Any]) -> dict[str, Any]:
    return {
        "perturbed": bool(result["perturbed"]),
        "start_time_s": round(float(result["start_time_s"]), 6),
        "actual_service_time_s": round(float(result["actual_service_time_s"]), 6),
        "latency_s": round(float(result["latency_s"]), 6),
        "arrival_delay_s": round(float(result["arrival_delay_s"]), 6),
        "retry_count": int(result["retry_count"]),
        "retry_delay_s": round(float(result["retry_delay_s"]), 6),
        "recovery_delay_s": round(float(result["recovery_delay_s"]), 6),
        "occupancy_recovery_delay_s": round(float(result.get("occupancy_recovery_delay_s", 0.0)), 6),
        "recovery_event": bool(result["recovery_event"]),
        "replan_event": bool(result["replan_event"]),
        "failure_event": bool(result["failure_event"]),
        "skipped": bool(result["skipped"]),
        "state_error_norm_m": round(float(result["state_error_norm_m"]), 6),
        "grasp_error_norm_m": round(float(result["grasp_error_norm_m"]), 6),
        "place_error_norm_m": round(float(result["place_error_norm_m"]), 6),
        "state_error_vector_m": list(result.get("state_error_vector_m", [])),
        "grasp_error_vector_m": list(result.get("grasp_error_vector_m", [])),
        "place_error_vector_m": list(result.get("place_error_vector_m", [])),
        "response_scale": round(float(result.get("response_scale", 1.0)), 6),
        "recovery_action": str(result.get("recovery_action", "none")),
        "recovery_attempt_count": int(result.get("recovery_attempt_count", 0)),
        "optimization_replan_used": bool(result.get("optimization_replan_used", False)),
    }


def _attempt_native_occupancy_replan(
    *,
    runtime: Any,
    task: Any,
    current_plan: NativeTrajectoryPlan,
    current_conflicts: list[dict[str, Any]],
    occupancy_index: ReservationOccupancyIndex,
    task_model: dict[str, Any],
    worker_id: str,
    start_time: float,
    trigger: str,
) -> tuple[NativeTrajectoryPlan | None, list[dict[str, Any]]]:
    config = _replanning_optimization_config(task_model)
    if not (config["enabled"] and config["occupancy_aware_active"]):
        return (None, current_conflicts)
    avoid_polylines = _conflict_avoidance_polylines(current_conflicts)
    replanned_bundle = replan_machine_task_trajectory(
        runtime,
        task,
        task_model,
        current_plan,
        avoid_polylines=avoid_polylines,
        trigger=trigger,
    )
    optimized_plan = replanned_bundle.selected
    if optimized_plan is None or not _optimization_tier_used(optimized_plan):
        return (None, current_conflicts)
    candidate_reservation = _native_reservation_plan(
        worker_id=worker_id,
        task=task,
        plan=optimized_plan,
        start_time=start_time,
        task_model=task_model,
    )
    optimized_conflicts = _detect_reservation_conflicts(
        candidate_reservation,
        occupancy_index.active_plans(),
        task_model,
        occupancy_index=occupancy_index,
    )
    current_score = _conflict_severity_score(current_conflicts)
    optimized_score = _conflict_severity_score(optimized_conflicts)
    if optimized_score + 1e-9 < current_score:
        return (optimized_plan, optimized_conflicts)
    return (None, current_conflicts)


def _conflict_avoidance_polylines(conflicts: list[dict[str, Any]]) -> tuple[tuple[tuple[float, float, float], ...], ...]:
    polylines: list[tuple[tuple[float, float, float], ...]] = []
    for conflict in conflicts:
        polyline = tuple(
            tuple(float(value) for value in point)
            for point in conflict.get("other_plan", {}).get("transfer_polyline", ())
        )
        if len(polyline) >= 2:
            polylines.append(polyline)
    return tuple(polylines)


def _conflict_severity_score(conflicts: list[dict[str, Any]]) -> float:
    if not conflicts:
        return 0.0
    return sum(
        float(conflict.get("severity", 0.0))
        + 0.35 * float(conflict.get("delay_to_release", 0.0))
        + 0.25 * max(0.0, float(conflict.get("buffer_gap", 0.0)) - float(conflict.get("path_distance", 0.0)))
        for conflict in conflicts
    )


def _optimization_tier_used(plan: NativeTrajectoryPlan) -> bool:
    return str(getattr(plan, "optimization_tier", "none")) != "none"


def _native_plan_polyline(
    plan: NativeTrajectoryPlan,
    pick_point: tuple[float, float, float],
    place_point: tuple[float, float, float],
) -> tuple[tuple[float, float, float], ...]:
    points: list[tuple[float, float, float]] = [pick_point]
    for segment in plan.segments:
        for point in segment.waypoints[1:]:
            point_tuple = tuple(float(value) for value in point)
            if point_tuple != points[-1]:
                points.append(point_tuple)
    if points[-1] != place_point:
        points.append(place_point)
    return tuple(points)


def _rescale_reservation_plan_timing(
    plan: dict[str, Any],
    start_time: float,
    total_service_time: float,
) -> dict[str, Any]:
    updated = dict(plan)
    pick_duration = max(0.0, float(plan["pick_end"]) - float(plan["pick_start"]))
    transfer_duration = max(0.0, float(plan["transfer_end"]) - float(plan["transfer_start"]))
    place_duration = max(0.0, float(plan["place_end"]) - float(plan["place_start"]))
    total_nominal = max(1e-9, pick_duration + transfer_duration + place_duration)
    scale = max(0.05, float(total_service_time)) / total_nominal
    pick_duration *= scale
    transfer_duration *= scale
    place_duration *= scale
    updated["pick_start"] = float(start_time)
    updated["pick_end"] = float(start_time) + pick_duration
    updated["transfer_start"] = updated["pick_end"]
    updated["transfer_end"] = updated["transfer_start"] + transfer_duration
    updated["place_start"] = updated["transfer_end"]
    updated["place_end"] = updated["place_start"] + place_duration
    updated["release_time"] = updated["place_end"]
    updated["transfer_duration"] = transfer_duration
    return updated


def _reservation_plan_direct_fast(
    candidate: dict[str, Any],
    worker: dict[str, Any],
    task: dict[str, Any],
    start_time: float,
    service_time: float,
    task_model: dict[str, Any],
) -> dict[str, Any]:
    pick_fraction, transfer_fraction, place_fraction = _phase_profile(candidate)
    pick_duration = max(0.05, service_time * pick_fraction)
    transfer_duration = max(0.08, service_time * transfer_fraction)
    place_duration = max(0.05, service_time * place_fraction)
    total = pick_duration + transfer_duration + place_duration
    if total > 0.0 and abs(total - service_time) > 1e-9:
        scale = service_time / total
        pick_duration *= scale
        transfer_duration *= scale
        place_duration *= scale
    pick_point = (task["pick"][0], task["pick"][1], float(task["pick_height_m"]))
    place_point = (task["place"][0], task["place"][1], float(task["place_height_m"]))
    transfer_mid = (
        0.5 * (pick_point[0] + place_point[0]),
        0.5 * (pick_point[1] + place_point[1]),
        0.5 * (pick_point[2] + place_point[2]) + _vertical_relief(candidate, task_model),
    )
    profile = _direct_candidate_profile(
        (
            str(candidate.get("family", "")),
            int(candidate.get("mover_count", 1)),
            tuple(sorted((str(key), float(value)) for key, value in candidate.get("parameters", {}).items())),
            _range_mean(task_model.get("diameter_mm", (0.0, 0.0))),
        )
    )
    pick_end = start_time + pick_duration
    transfer_end = pick_end + transfer_duration
    place_end = transfer_end + place_duration
    return {
        "pick_start": start_time,
        "pick_end": pick_end,
        "transfer_start": pick_end,
        "transfer_end": transfer_end,
        "place_start": transfer_end,
        "place_end": place_end,
        "release_time": place_end,
        "pick_point": pick_point,
        "place_point": place_point,
        "transfer_mid": transfer_mid,
        "transfer_polyline": (pick_point, transfer_mid, place_point),
        "worker_anchor": (float(worker["anchor_x"]), float(worker["anchor_y"])),
        "worker_point": (float(worker["anchor_x"]), float(worker["anchor_y"]), _vertical_relief(candidate, task_model)),
        "archetype": "direct_corridor",
        "shared_volume_exposure": 1.0,
        "local_zone_exposure": 0.0,
        "blocked_release_risk": 0.0,
        "packaging_violation_risk": 0.0,
        "clearance_margin": 0.0,
        "zone_exposure_map": {
            "source_local": round(pick_fraction, 6),
            "destination_local": round(place_fraction, 6),
            "shared_corridor": round(transfer_fraction, 6),
            "high_clearance": 0.0,
            "safe_shell": 0.0,
            "congested_release_band": round(place_fraction, 6),
        },
        "motion_plan": None,
        "transfer_duration": transfer_duration,
        "buffer_radius_m": float(profile["buffer_radius_m"]),
        "buffer_forward_extension_m": float(profile["buffer_forward_extension_m"]),
        "avg_speed_m_per_s": float(profile["avg_speed_m_per_s"]),
        "traction_ratio": float(profile["traction_ratio"]),
        "manifold_stiffness": float(profile["manifold_stiffness"]),
        "warp_compression": 0.0,
        "shape_warped": False,
        "reservation_vector": _polyline_direction_3d((pick_point, transfer_mid, place_point)),
        "candidate_family": str(candidate.get("family", "")),
        "candidate_params": dict(candidate.get("parameters", {})),
    }


@lru_cache(maxsize=256)
def _direct_candidate_profile(signature: tuple) -> dict[str, float]:
    family, mover_count, params_items, diameter_mean = signature
    candidate = {"family": family, "mover_count": mover_count, "parameters": dict(params_items)}
    profile = _candidate_dynamic_profile((family, mover_count, params_items))
    buffer_radius = float(profile["reference_radius_m"]) + 0.0006 * float(diameter_mean)
    if family == "gantry_multi_head":
        buffer_radius *= 1.0 + 0.9 * max(0.0, 0.18 - float(candidate["parameters"].get("head_spacing_m", 0.18)))
    elif family == "cartesian_multi_arm":
        buffer_radius *= 1.0 + 0.6 * max(0.0, 0.24 - float(candidate["parameters"].get("arm_spacing_m", 0.24)))
    elif family == "rod_link_grabber_array":
        buffer_radius *= 1.0 + 0.5 * max(0.0, 0.5 - float(candidate["parameters"].get("pivot_spacing_m", 0.5)))
    stiffness = _compute_manifold_stiffness(
        packaging_risk=0.0,
        clearance_margin=0.0,
        traction_ratio=0.25,
        family=family,
    )
    return {
        "buffer_radius_m": round(max(0.06, buffer_radius), 6),
        "buffer_forward_extension_m": round(0.18 + 0.02 * max(0, mover_count - 1), 6),
        "avg_speed_m_per_s": 1.0,
        "traction_ratio": 0.25,
        "manifold_stiffness": round(stiffness, 6),
    }


def _dynamic_reservation_state(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    transfer_polyline: tuple[tuple[float, float, float], ...],
    transfer_duration: float,
    motion_plan: Any | None,
) -> dict[str, float | tuple[float, float, float]]:
    params = candidate.get("parameters", {})
    family = str(candidate.get("family", ""))
    profile = _candidate_dynamic_profile(
        (
            family,
            int(candidate.get("mover_count", 1)),
            tuple(sorted((str(key), float(value)) for key, value in params.items())),
        )
    )
    path_length = _polyline_length_3d(transfer_polyline)
    avg_speed = path_length / max(0.08, transfer_duration)
    direction = _polyline_direction_3d(transfer_polyline)
    buffer_forward_extension = (
        avg_speed * float(profile["control_latency_s"])
        + (avg_speed * avg_speed) / max(1.0, 2.0 * float(profile["max_deceleration_m_per_s2"]))
    )
    object_radius = 0.0006 * _range_mean(task_model.get("diameter_mm", (0.0, 0.0)))
    buffer_radius = max(0.06, float(profile["reference_radius_m"]) + object_radius)
    if family == "gantry_multi_head":
        buffer_radius *= 1.0 + 0.9 * max(0.0, 0.18 - float(params.get("head_spacing_m", 0.18)))
    elif family == "cartesian_multi_arm":
        buffer_radius *= 1.0 + 0.6 * max(0.0, 0.24 - float(params.get("arm_spacing_m", 0.24)))
    elif family == "rod_link_grabber_array":
        buffer_radius *= 1.0 + 0.5 * max(0.0, 0.5 - float(params.get("pivot_spacing_m", 0.5)))
    transfer_accel = min(
        float(task_model.get("max_effector_acceleration_m_per_s2", 1.0)),
        4.0 * path_length / max(0.05, transfer_duration * transfer_duration),
    )
    traction_capacity = max(1e-6, float(profile["traction_capacity_n"]))
    traction_demand = float(profile["mass_kg"]) * transfer_accel
    traction_ratio = traction_demand / traction_capacity
    packaging_risk = float(getattr(motion_plan, "packaging_violation_risk", 0.0)) if motion_plan is not None else 0.0
    clearance_margin = float(getattr(motion_plan, "clearance_margin", 0.0)) if motion_plan is not None else 0.0
    stiffness = _compute_manifold_stiffness(
        packaging_risk=packaging_risk,
        clearance_margin=clearance_margin,
        traction_ratio=traction_ratio,
        family=str(candidate.get("family", "")),
    )
    if family == "gantry_multi_head":
        stiffness *= 1.0 + 0.6 * max(0.0, 0.18 - float(params.get("head_spacing_m", 0.18)))
    elif family == "cartesian_multi_arm":
        stiffness *= 1.0 + 0.4 * max(0.0, 0.24 - float(params.get("arm_spacing_m", 0.24)))
    elif family == "rod_link_grabber_array":
        stiffness *= 1.0 + 0.3 * max(0.0, 0.5 - float(params.get("pivot_spacing_m", 0.5)))
    return {
        "buffer_radius_m": round(buffer_radius, 6),
        "buffer_forward_extension_m": round(buffer_forward_extension, 6),
        "avg_speed_m_per_s": round(avg_speed, 6),
        "traction_ratio": round(traction_ratio, 6),
        "manifold_stiffness": round(stiffness, 6),
        "reservation_vector": direction,
    }


@lru_cache(maxsize=256)
def _candidate_dynamic_profile(signature: tuple) -> dict[str, float]:
    family, mover_count, params_items = signature
    geometry = build_motion_actuator_geometry(
        {
            "family": family,
            "mover_count": mover_count,
            "parameters": dict(params_items),
        }
    )
    swept = geometry.swept_volume()
    return {
        "reference_radius_m": float(swept.reference_radius_m),
        "mass_kg": float(geometry.morphology.mass_kg),
        "control_latency_s": float(geometry.state.anchor.control_latency_s),
        "max_deceleration_m_per_s2": float(geometry.state.anchor.max_deceleration_m_per_s2),
        "traction_capacity_n": float(geometry.state.anchor.traction_mu * abs(geometry.state.anchor.normal_force[2])),
    }


def _compute_manifold_stiffness(
    *,
    packaging_risk: float,
    clearance_margin: float,
    traction_ratio: float,
    family: str,
) -> float:
    family_bias = {
        "cartesian_multi_arm": 1.05,
        "rod_link_grabber_array": 0.92,
        "gantry_multi_head": 1.12,
    }.get(family, 1.0)
    manipulability_proxy = max(0.08, 1.15 - 0.45 * max(0.0, clearance_margin) + 0.35 * packaging_risk)
    return family_bias * (0.7 * (1.0 / manipulability_proxy) + 0.9 * max(0.0, traction_ratio))


def _detect_reservation_conflicts(
    plan: dict[str, Any],
    reservation_table: list[dict[str, Any]],
    task_model: dict[str, Any],
    *,
    occupancy_index: ReservationOccupancyIndex | None = None,
) -> list[dict[str, Any]]:
    conflicts: list[dict[str, Any]] = []
    indexed_candidates = occupancy_index.query_related_plans(plan) if occupancy_index is not None else reservation_table
    seen_ids: set[int] = set()
    for other_plan in indexed_candidates:
        key = id(other_plan)
        if key in seen_ids:
            continue
        seen_ids.add(key)
        if float(other_plan["release_time"]) <= float(plan["pick_start"]):
            continue
        candidate_meta = {
            "family": plan.get("candidate_family", ""),
            "parameters": plan.get("candidate_params", {}),
        }
        conflict = _reservation_conflict(
            candidate_meta,
            {"mover_idx": -1},
            {"mover_idx": -2},
            plan,
            other_plan,
            task_model,
        )
        if not conflict["conflict"]:
            continue
        path_distance = _polyline_distance_3d(
            tuple(plan.get("transfer_polyline", (plan["pick_point"], plan["place_point"]))),
            tuple(other_plan.get("transfer_polyline", (other_plan["pick_point"], other_plan["place_point"]))),
        )
        buffer_gap = float(plan.get("buffer_radius_m", 0.08)) + float(other_plan.get("buffer_radius_m", 0.08))
        severity = max(0.0, buffer_gap - path_distance) + float(conflict["shared_zone_delay"]) + 0.5 * float(conflict["corridor_delay"])
        conflicts.append(
            {
                **conflict,
                "other_plan": other_plan,
                "path_distance": path_distance,
                "buffer_gap": buffer_gap,
                "severity": severity,
                "warp_only_resolved": 0,
            }
        )
    conflicts.sort(key=lambda item: float(item["severity"]), reverse=True)
    return conflicts


def _negotiate_reservation_conflict(
    *,
    plan: dict[str, Any],
    other_plan: dict[str, Any],
    conflict: dict[str, Any],
    task_model: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, float | int]]:
    stiffness_i = max(1e-6, float(plan.get("manifold_stiffness", 1.0)))
    stiffness_j = max(1e-6, float(other_plan.get("manifold_stiffness", 1.0)))
    weight_i = stiffness_j / (stiffness_i + stiffness_j)
    adjusted = dict(plan)
    warp_events = 0
    delay_added = 0.0
    lateral_shift = _conflict_lateral_shift(plan, other_plan, conflict, weight_i)
    if lateral_shift > 1e-6:
        adjusted = _shift_transfer_polyline(adjusted, other_plan, lateral_shift)
        adjusted["manifold_stiffness"] = round(
            float(adjusted.get("manifold_stiffness", stiffness_i)) * (1.0 + 0.08 * lateral_shift),
            6,
        )
    if _plans_still_conflict(adjusted, other_plan, task_model):
        traction_ratio = float(adjusted.get("traction_ratio", 0.0))
        if traction_ratio < 0.92:
            compression = min(0.32, 0.08 + 0.22 * weight_i)
            adjusted["warp_compression"] = round(
                min(0.5, float(adjusted.get("warp_compression", 0.0)) + compression),
                6,
            )
            adjusted["shape_warped"] = True
            adjusted["buffer_radius_m"] = round(
                max(0.04, float(adjusted.get("buffer_radius_m", 0.08)) * (1.0 - adjusted["warp_compression"])),
                6,
            )
            adjusted["shared_volume_exposure"] = round(
                max(0.1, float(adjusted.get("shared_volume_exposure", 1.0)) * (1.0 - 0.45 * adjusted["warp_compression"])),
                6,
            )
            warp_events = 1
        if _plans_still_conflict(adjusted, other_plan, task_model):
            delay_added = max(0.0, float(conflict["delay_to_release"])) * max(0.2, 1.0 - 0.5 * weight_i)
            adjusted = _delay_plan(adjusted, delay_added)
    if not _plans_still_conflict(adjusted, other_plan, task_model) and delay_added <= 1e-9 and warp_events > 0:
        conflict["warp_only_resolved"] = 1
    return adjusted, {"warp_events": warp_events, "delay_added": round(delay_added, 6)}


def _conflict_lateral_shift(
    plan: dict[str, Any],
    other_plan: dict[str, Any],
    conflict: dict[str, Any],
    responsibility: float,
) -> float:
    deficit = max(0.0, float(conflict.get("buffer_gap", 0.0)) - float(conflict.get("path_distance", 0.0)))
    shared_overlap = min(
        float(plan.get("shared_volume_exposure", 1.0)),
        float(other_plan.get("shared_volume_exposure", 1.0)),
    )
    stiffness_penalty = min(1.0, float(plan.get("manifold_stiffness", 1.0)) / max(1e-6, float(other_plan.get("manifold_stiffness", 1.0)) + float(plan.get("manifold_stiffness", 1.0))))
    return max(0.0, deficit * (0.5 + 0.35 * shared_overlap) * responsibility * (1.0 - 0.5 * stiffness_penalty))


def _shift_transfer_polyline(
    plan: dict[str, Any],
    other_plan: dict[str, Any],
    lateral_shift: float,
) -> dict[str, Any]:
    current = tuple(plan.get("transfer_polyline", (plan["pick_point"], plan["place_point"])))
    other = tuple(other_plan.get("transfer_polyline", (other_plan["pick_point"], other_plan["place_point"])))
    shift_vec = _avoidance_shift_vector(current, other, lateral_shift)
    shifted = []
    for idx, point in enumerate(current):
        if idx == 0 or idx == len(current) - 1:
            shifted.append(tuple(point))
            continue
        shifted.append((point[0] + shift_vec[0], point[1] + shift_vec[1], point[2] + shift_vec[2]))
    updated = dict(plan)
    updated["transfer_polyline"] = tuple(shifted)
    updated["transfer_mid"] = shifted[min(len(shifted) - 1, len(shifted) // 2)]
    return updated


def _delay_plan(plan: dict[str, Any], delay: float) -> dict[str, Any]:
    updated = dict(plan)
    for key in ("pick_start", "pick_end", "transfer_start", "transfer_end", "place_start", "place_end", "release_time"):
        updated[key] = float(updated[key]) + float(delay)
    return updated


def _plans_still_conflict(plan: dict[str, Any], other_plan: dict[str, Any], task_model: dict[str, Any]) -> bool:
    candidate_meta = {
        "family": plan.get("candidate_family", ""),
        "parameters": plan.get("candidate_params", {}),
    }
    direct_conflict = _reservation_conflict(candidate_meta, {"mover_idx": -1}, {"mover_idx": -2}, plan, other_plan, task_model)
    if not direct_conflict["conflict"]:
        return False
    path_distance = _polyline_distance_3d(
        tuple(plan.get("transfer_polyline", (plan["pick_point"], plan["place_point"]))),
        tuple(other_plan.get("transfer_polyline", (other_plan["pick_point"], other_plan["place_point"]))),
    )
    buffer_gap = float(plan.get("buffer_radius_m", 0.08)) + float(other_plan.get("buffer_radius_m", 0.08))
    return path_distance < buffer_gap


def _reservation_conflict(
    candidate: dict[str, Any],
    worker: dict[str, Any],
    other: dict[str, Any],
    plan: dict[str, Any],
    other_plan: dict[str, Any],
    task_model: dict[str, Any],
) -> dict[str, float | bool]:
    shared_delay = 0.0
    corridor_delay = 0.0
    pick_zone_delay = 0.0
    place_zone_delay = 0.0
    buffer = _reservation_buffer(candidate, worker, other)
    plan_radius = float(plan.get("buffer_radius_m", 0.08))
    other_radius = float(other_plan.get("buffer_radius_m", 0.08))

    pick_overlap = _time_overlap(plan["pick_start"], plan["pick_end"], other_plan["pick_start"], other_plan["pick_end"])
    if pick_overlap and _shared_zone_conflict(candidate, plan["pick_point"], other_plan["pick_point"], task_model, plan_radius + other_radius):
        pick_zone_delay = max(pick_zone_delay, other_plan["pick_end"] - plan["pick_start"] + buffer)
        shared_delay = max(shared_delay, pick_zone_delay)

    place_overlap = _time_overlap(
        plan["place_start"],
        plan["place_end"],
        other_plan["place_start"],
        other_plan["place_end"],
    )
    if place_overlap and _shared_zone_conflict(candidate, plan["place_point"], other_plan["place_point"], task_model, plan_radius + other_radius):
        place_zone_delay = max(place_zone_delay, other_plan["place_end"] - plan["place_start"] + buffer)
        shared_delay = max(shared_delay, place_zone_delay)

    transfer_overlap = _time_overlap(
        plan["transfer_start"],
        plan["transfer_end"],
        other_plan["transfer_start"],
        other_plan["transfer_end"],
    )
    if transfer_overlap:
        transfer_conflict = _corridor_conflict(candidate, plan, other_plan, task_model)
        if transfer_conflict["conflict"]:
            corridor_delay = max(
                corridor_delay,
                (
                    other_plan["transfer_end"] - plan["transfer_start"] + buffer
                )
                * float(transfer_conflict["delay_scale"]),
            )

    delay = max(0.0, shared_delay, corridor_delay)
    return {
        "conflict": delay > 0.0,
        "delay_to_release": max(0.0, delay),
        "shared_zone_delay": max(0.0, shared_delay),
        "corridor_delay": max(0.0, corridor_delay),
        "pick_zone_delay": max(0.0, pick_zone_delay),
        "place_zone_delay": max(0.0, place_zone_delay),
        "blocked_release": (
            delay > 0.0
            and float(other_plan["release_time"]) > float(plan["pick_start"])
            and max(float(plan.get("blocked_release_risk", 0.0)), float(other_plan.get("blocked_release_risk", 0.0))) >= 0.2
        ),
    }


def _service_time(
    candidate: dict[str, Any],
    worker: dict[str, Any],
    task: dict[str, Any],
    trajectory_time_s: float,
    task_model: dict[str, Any],
) -> tuple[float, Any | None]:
    pick_x, pick_y = task["pick"]
    place_x, place_y = task["place"]
    anchor_x = float(worker["anchor_x"])
    anchor_y = float(worker["anchor_y"])
    x_offset = abs(pick_x - anchor_x) + abs(place_x - anchor_x)
    y_offset = abs(pick_y - anchor_y) + abs(place_y - anchor_y)
    z_offset = float(task.get("pick_height_m", 0.0)) + float(task.get("place_height_m", 0.0))
    family = str(candidate["family"])
    params = candidate.get("parameters", {})
    handling = task_model.get("handling_variability", {})
    if not isinstance(handling, dict):
        handling = {}
    if family == "cartesian_multi_arm":
        lateral_scale = 0.045
        y_scale = 0.07 * max(0.0, 0.25 - float(params.get("arm_spacing_m", 0.25)))
        z_scale = 0.08
        mover_sync = 0.008 * max(0, int(params.get("grippers_per_arm", 1)) - 1)
    elif family == "rod_link_grabber_array":
        stroke = float(params.get("stroke_angle_deg", 90.0))
        stroke_ratio = max(0.0, min(1.0, (stroke - 45.0) / 135.0))
        lateral_scale = 0.06 + 0.03 * (1.0 - stroke_ratio)
        y_scale = 0.06 * max(0.0, 0.45 - float(params.get("pivot_spacing_m", 0.45)))
        z_scale = 0.05
        mover_sync = 0.01 * max(0, int(params.get("grippers_per_rod", 1)) - 1)
    else:
        lateral_scale = 0.035 + 0.05 * max(0.0, 0.18 - float(params.get("head_spacing_m", 0.18)))
        y_scale = 0.03 * max(0, int(candidate.get("mover_count", 1)) - 1)
        z_scale = 0.07
        mover_sync = 0.006 * max(0, int(params.get("head_count", 1)) - 1)
        mover_sync += 0.12 * max(0.0, 0.18 - float(params.get("head_spacing_m", 0.18)))
    diameter_shift = _normalized_range_position(task.get("diameter_mm", 0.0), task_model.get("diameter_mm"))
    mass_shift = _normalized_range_position(task.get("mass_g", 0.0), task_model.get("mass_g"))
    diameter_sensitivity = float(handling.get("diameter_velocity_sensitivity", 0.0))
    mass_sensitivity = float(handling.get("mass_acceleration_sensitivity", 0.0))
    bruising_speed_scale = float(handling.get("bruising_speed_scale", 1.0))
    settle_adjustment = float(task.get("settle_time_s", 0.0)) - _range_mean(handling.get("settle_time_s", 0.0))
    handling_multiplier = 1.0
    handling_multiplier += 0.18 * diameter_sensitivity * (diameter_shift - 0.5)
    handling_multiplier += 0.14 * mass_sensitivity * (mass_shift - 0.5)
    if task_model.get("bruising_sensitive", False):
        handling_multiplier += 0.05 * max(0.0, diameter_shift - 0.35) * max(0.0, 1.0 - bruising_speed_scale)
    handling_multiplier = max(0.8, min(1.35, handling_multiplier))
    jitter_multiplier = max(0.75, 1.0 + float(task.get("service_jitter", 0.0)))
    if direct_corridor_only(task_model):
        return (
            max(
                0.05,
                (
                    trajectory_time_s
                    + lateral_scale * x_offset
                    + y_scale * y_offset
                    + z_scale * z_offset
                    + mover_sync
                    + settle_adjustment
                )
                * handling_multiplier
                * jitter_multiplier,
            ),
            None,
        )

    bundle = evaluate_transfer_motion(candidate=candidate, task_model=task_model, task=task, worker=worker)
    motion_plan = bundle.selected
    if motion_plan is None:
        return (float("inf"), None)
    service_time = (
        motion_plan.travel_time_est
        + 0.22 * motion_plan.reentry_cost
        + 0.08 * motion_plan.blocked_release_risk
        + mover_sync
        + settle_adjustment
    ) * handling_multiplier * jitter_multiplier
    return (max(0.05, service_time), motion_plan)


def _phase_profile(candidate: dict[str, Any]) -> tuple[float, float, float]:
    family = str(candidate.get("family", ""))
    if family == "cartesian_multi_arm":
        return (0.28, 0.42, 0.30)
    if family == "rod_link_grabber_array":
        return (0.24, 0.52, 0.24)
    return (0.25, 0.44, 0.31)


def _vertical_relief(candidate: dict[str, Any], task_model: dict[str, Any]) -> float:
    params = candidate.get("parameters", {})
    family = str(candidate.get("family", ""))
    if family == "cartesian_multi_arm":
        return 0.7 * float(params.get("travel_z_m", 0.0))
    if family == "rod_link_grabber_array":
        return 0.6 * float(params.get("z_clearance_m", 0.0))
    return 0.75 * float(params.get("z_lift_m", 0.0))


def _reservation_buffer(candidate: dict[str, Any], worker: dict[str, Any], other: dict[str, Any]) -> float:
    base = 0.02
    params = candidate.get("parameters", {})
    family = str(candidate.get("family", ""))
    if worker["mover_idx"] == other["mover_idx"]:
        base += 0.025
    if family == "rod_link_grabber_array":
        base += 0.01
        base += 0.04 * max(0.0, 0.5 - float(params.get("pivot_spacing_m", 0.5)))
    elif family == "gantry_multi_head":
        base += 0.15 * max(0.0, 0.18 - float(params.get("head_spacing_m", 0.18)))
    elif family == "cartesian_multi_arm":
        base += 0.05 * max(0.0, 0.24 - float(params.get("arm_spacing_m", 0.24)))
    return base


def _coordination_conflict_gain(candidate: dict[str, Any]) -> int:
    params = candidate.get("parameters", {})
    family = str(candidate.get("family", ""))
    if family == "gantry_multi_head":
        return max(1, int(round(1.0 + 8.0 * max(0.0, 0.18 - float(params.get("head_spacing_m", 0.18))))))
    if family == "cartesian_multi_arm":
        return max(1, int(round(1.0 + 5.0 * max(0.0, 0.24 - float(params.get("arm_spacing_m", 0.24))))))
    if family == "rod_link_grabber_array":
        return max(1, int(round(1.0 + 4.0 * max(0.0, 0.5 - float(params.get("pivot_spacing_m", 0.5))))))
    return 1


def _shared_zone_conflict(
    candidate: dict[str, Any],
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    task_model: dict[str, Any],
    buffer_radius: float = 0.0,
) -> bool:
    object_radius = 0.0006 * _range_mean(task_model.get("diameter_mm", (0.0, 0.0)))
    required_gap = max(0.16 + object_radius, float(buffer_radius))
    family = str(candidate.get("family", ""))
    params = candidate.get("parameters", {})
    if family == "cartesian_multi_arm":
        required_gap += 0.04 * max(0, int(params.get("grippers_per_arm", 1)) - 1)
    elif family == "rod_link_grabber_array":
        required_gap += 0.05 * max(0, int(params.get("grippers_per_rod", 1)) - 1)
    else:
        required_gap += 0.03 * max(0, int(params.get("head_count", 1)) - 2)
    return _distance3(a, b) < required_gap


def _corridor_conflict(
    candidate: dict[str, Any],
    plan: dict[str, Any],
    other_plan: dict[str, Any],
    task_model: dict[str, Any],
) -> dict[str, float | bool]:
    family = str(candidate.get("family", ""))
    params = candidate.get("parameters", {})
    corridor_gap = 0.18
    if family == "cartesian_multi_arm":
        corridor_gap += 0.04 * max(0, int(params.get("grippers_per_arm", 1)) - 1)
        corridor_gap -= 0.06 * min(1.0, float(params.get("travel_z_m", 0.3)) / 0.6)
    elif family == "rod_link_grabber_array":
        corridor_gap += 0.06 * max(0.0, 0.6 - float(params.get("pivot_spacing_m", 0.45)))
        corridor_gap -= 0.04 * min(1.0, float(params.get("z_clearance_m", 0.3)) / 0.7)
    else:
        corridor_gap += 0.05 * max(0.0, 0.16 - float(params.get("head_spacing_m", 0.18)))
        corridor_gap -= 0.05 * min(1.0, float(params.get("z_lift_m", 0.3)) / 0.7)
    corridor_gap += 0.0004 * _range_mean(task_model.get("diameter_mm", (0.0, 0.0)))
    corridor_gap = max(
        corridor_gap,
        float(plan.get("buffer_radius_m", 0.08)) + float(other_plan.get("buffer_radius_m", 0.08)),
    )
    if (
        str(plan.get("archetype", "direct_corridor")) == "direct_corridor"
        and str(other_plan.get("archetype", "direct_corridor")) == "direct_corridor"
    ):
        return {
            "conflict": _segment_distance_3d(
                plan["pick_point"],
                plan["place_point"],
                other_plan["pick_point"],
                other_plan["place_point"],
            ) < max(0.08, corridor_gap),
            "delay_scale": 1.0,
        }
    path_distance = _polyline_distance_3d(
        tuple(plan.get("transfer_polyline", (plan["pick_point"], plan["place_point"]))),
        tuple(other_plan.get("transfer_polyline", (other_plan["pick_point"], other_plan["place_point"]))),
    )
    shared_overlap = min(
        float(plan.get("shared_volume_exposure", 1.0)),
        float(other_plan.get("shared_volume_exposure", 1.0)),
    )
    zone_overlap = _zone_overlap(plan.get("zone_exposure_map", {}), other_plan.get("zone_exposure_map", {}))
    clearance_bonus = max(
        0.0,
        float(plan.get("clearance_margin", 0.0)) + float(other_plan.get("clearance_margin", 0.0)),
    )
    effective_gap = max(
        0.06,
        corridor_gap * (0.72 + 0.38 * shared_overlap + 0.18 * zone_overlap)
        - 0.04 * clearance_bonus
        - 0.12 * min(float(plan.get("warp_compression", 0.0)), float(other_plan.get("warp_compression", 0.0))),
    )
    delay_scale = 0.6 + 0.3 * shared_overlap + 0.15 * zone_overlap
    return {
        "conflict": path_distance < effective_gap,
        "delay_scale": max(0.35, delay_scale),
    }


def _build_workers(candidate: dict[str, Any], task_model: dict[str, Any]) -> list[dict[str, Any]]:
    params = candidate.get("parameters", {})
    mover_count = max(1, int(candidate.get("mover_count", 1)))
    family = str(candidate["family"])
    pick_x = float(task_model["pick_region_m"][0])
    pick_y = float(task_model["pick_region_m"][1])

    workers: list[dict[str, Any]] = []
    if family == "cartesian_multi_arm":
        grippers = max(1, int(params.get("grippers_per_arm", 1)))
        spacing = max(0.08, float(params.get("arm_spacing_m", 0.25)))
        mover_centers = _lane_centers(mover_count, pick_y, spacing)
        x_stride = max(0.08, float(params.get("travel_x_m", pick_x)) / max(1, grippers + 1))
        for mover_idx, center_y in enumerate(mover_centers):
            for effector_idx in range(grippers):
                anchor_x = min(pick_x, x_stride * (effector_idx + 1))
                workers.append(_worker_record(mover_idx, effector_idx, anchor_x, center_y))
        return workers

    if family == "rod_link_grabber_array":
        grippers = max(1, int(params.get("grippers_per_rod", 1)))
        spacing = max(0.08, float(params.get("pivot_spacing_m", 0.45)))
        mover_centers = _lane_centers(mover_count, pick_y, spacing)
        reach_x = min(
            pick_x,
            float(params.get("carriage_travel_x_m", pick_x)) + 0.5 * float(params.get("rod_length_m", 0.5)),
        )
        x_stride = max(0.08, reach_x / max(1, grippers + 1))
        for mover_idx, center_y in enumerate(mover_centers):
            for effector_idx in range(grippers):
                anchor_x = min(pick_x, x_stride * (effector_idx + 1))
                workers.append(_worker_record(mover_idx, effector_idx, anchor_x, center_y))
        return workers

    heads = max(1, int(params.get("head_count", 1)))
    head_spacing = max(0.05, float(params.get("head_spacing_m", 0.18)))
    mover_centers = _lane_centers(mover_count, pick_y, pick_y / max(1, mover_count))
    head_centers = _lane_centers(heads, pick_x, head_spacing)
    for mover_idx, center_y in enumerate(mover_centers):
        for effector_idx, anchor_x in enumerate(head_centers):
            workers.append(_worker_record(mover_idx, effector_idx, anchor_x, center_y))
    return workers


def _lane_centers(count: int, span: float, preferred_spacing: float) -> list[float]:
    if count == 1:
        return [0.5 * span]
    spacing = min(max(0.05, preferred_spacing), span / max(1, count - 1))
    occupied = spacing * (count - 1)
    start = max(0.0, 0.5 * (span - occupied))
    return [start + spacing * idx for idx in range(count)]


def _sample_task(rng: random.Random, task_model: dict[str, Any]) -> dict[str, Any]:
    pick_span = task_model["pick_region_m"]
    place_span = task_model["place_region_m"]
    handling = task_model.get("handling_variability", {})
    if not isinstance(handling, dict):
        handling = {}
    service_jitter_fraction = max(0.0, float(handling.get("service_time_jitter_fraction", 0.0)))
    return {
        "pick": (rng.uniform(0.0, float(pick_span[0])), rng.uniform(0.0, float(pick_span[1]))),
        "place": (rng.uniform(0.0, float(place_span[0])), rng.uniform(0.0, float(place_span[1]))),
        "pick_height_m": rng.uniform(0.0, float(pick_span[2])),
        "place_height_m": rng.uniform(0.0, float(place_span[2])),
        "diameter_mm": _sample_range(rng, task_model.get("diameter_mm", (0.0, 0.0))),
        "mass_g": _sample_range(rng, task_model.get("mass_g", (0.0, 0.0))),
        "settle_time_s": _sample_range(rng, handling.get("settle_time_s", (0.0, 0.0))),
        "service_jitter": rng.uniform(-service_jitter_fraction, service_jitter_fraction)
        if service_jitter_fraction > 0.0
        else 0.0,
    }


def _worker_record(mover_idx: int, effector_idx: int, anchor_x: float, anchor_y: float) -> dict[str, Any]:
    return {
        "mover_idx": mover_idx,
        "effector_idx": effector_idx,
        "anchor_x": anchor_x,
        "anchor_y": anchor_y,
        "available_at": 0.0,
        "task_start": 0.0,
        "task_end": 0.0,
        "task": None,
        "reservation": None,
    }


def _init_place_state(task_model: dict[str, Any]) -> dict[str, Any]:
    congestion = task_model.get("place_congestion", {})
    if not isinstance(congestion, dict) or not bool(congestion.get("enabled", False)):
        return {"enabled": False, "lanes": []}
    lane_count = max(1, int(congestion.get("lane_count", 1)))
    return {"enabled": True, "lanes": [0.0] * lane_count}


def _arrival_schedule(
    target_arrival_rate: float,
    rng: random.Random,
    task_model: dict[str, Any],
    horizon_s: float,
) -> tuple[list[float], int]:
    if target_arrival_rate <= 0.0:
        return ([0.0], 0)
    handling = task_model.get("handling_variability", {})
    if not isinstance(handling, dict):
        handling = {}
    source_flow = task_model.get("source_flow", {})
    if not isinstance(source_flow, dict):
        source_flow = {}
    jitter_fraction = max(0.0, float(handling.get("arrival_jitter_fraction", 0.0)))
    base_interval = 1.0 / target_arrival_rate
    schedule = [0.0]
    current = 0.0
    burst_probability = max(0.0, min(1.0, float(source_flow.get("burst_probability", 0.0))))
    burst_remaining = 0
    recovery_remaining = 0
    burst_arrivals = 0
    while True:
        interval = base_interval
        if jitter_fraction > 0.0:
            interval *= max(0.1, 1.0 + rng.uniform(-jitter_fraction, jitter_fraction))
        if burst_remaining > 0:
            interval *= max(0.1, _sample_range(rng, source_flow.get("burst_interval_scale", (1.0, 1.0))))
            burst_remaining -= 1
            burst_arrivals += 1
            if burst_remaining == 0:
                recovery_remaining = max(
                    1,
                    int(_sample_range(rng, source_flow.get("burst_length_tasks", (1.0, 1.0)))),
                )
        elif recovery_remaining > 0:
            interval *= max(
                1.0,
                _sample_range(rng, source_flow.get("recovery_interval_scale", (1.0, 1.0))),
            )
            recovery_remaining -= 1
        elif burst_probability > 0.0 and rng.random() < burst_probability:
            burst_remaining = max(
                1,
                int(_sample_range(rng, source_flow.get("burst_length_tasks", (1.0, 1.0)))),
            )
            continue
        current += interval
        if current > horizon_s:
            break
        schedule.append(current)
    return (schedule, burst_arrivals)


def _place_congestion_delay(
    task: dict[str, Any],
    task_model: dict[str, Any],
    start_time: float,
    service_time: float,
    place_state: dict[str, Any],
    rng: random.Random,
) -> float:
    if not place_state.get("enabled", False):
        return 0.0
    congestion = task_model.get("place_congestion", {})
    if not isinstance(congestion, dict):
        return 0.0
    lanes = place_state.get("lanes", [])
    if not lanes:
        return 0.0
    lane_idx = _place_lane_index(task, task_model, len(lanes))
    occupancy_window = max(0.0, float(congestion.get("occupancy_window_s", 0.0)))
    local_delay = _sample_range(rng, congestion.get("local_delay_s", (0.0, 0.0)))
    same_lane_penalty = _sample_range(rng, congestion.get("same_lane_penalty_s", (0.0, 0.0)))
    place_arrival = start_time + max(0.0, 0.78 * service_time)
    lane_ready = float(lanes[lane_idx])
    delay = 0.0
    if lane_ready > place_arrival - occupancy_window:
        delay = max(0.0, lane_ready - place_arrival) + same_lane_penalty
    cross_lane_prob = max(0.0, min(1.0, float(congestion.get("cross_lane_spill_probability", 0.0))))
    if cross_lane_prob > 0.0 and len(lanes) > 1 and rng.random() < cross_lane_prob:
        adjacent_ready = max(
            (
                float(ready)
                for idx, ready in enumerate(lanes)
                if idx != lane_idx and abs(idx - lane_idx) <= 1
            ),
            default=0.0,
        )
        if adjacent_ready > place_arrival:
            delay = max(delay, 0.5 * max(0.0, adjacent_ready - place_arrival) + 0.5 * local_delay)
    reserve_until = place_arrival + delay + local_delay
    lanes[lane_idx] = max(lane_ready, reserve_until)
    return max(0.0, delay)


def _place_lane_index(task: dict[str, Any], task_model: dict[str, Any], lane_count: int) -> int:
    place_span = task_model.get("place_region_m", [1.0, 1.0, 0.0])
    span_y = max(1e-9, float(place_span[1]))
    lane_pos = max(0.0, min(0.999999, float(task["place"][1]) / span_y))
    return min(lane_count - 1, int(lane_pos * lane_count))


def _failure_adjustment(
    task: dict[str, Any],
    task_model: dict[str, Any],
    base_service_time: float,
    rng: random.Random,
) -> tuple[int, float, bool]:
    failure = task_model.get("failure_handling", {})
    if not isinstance(failure, dict):
        return (0, 0.0, False)
    max_retries = max(0, int(failure.get("max_retries", 0)))
    base_probability = max(0.0, min(0.95, float(failure.get("grasp_failure_probability", 0.0))))
    diameter_shift = _normalized_range_position(task.get("diameter_mm", 0.0), task_model.get("diameter_mm"))
    mass_shift = _normalized_range_position(task.get("mass_g", 0.0), task_model.get("mass_g"))
    fail_probability = base_probability
    fail_probability += float(failure.get("diameter_failure_sensitivity", 0.0)) * max(0.0, diameter_shift - 0.5)
    fail_probability += float(failure.get("mass_failure_sensitivity", 0.0)) * max(0.0, mass_shift - 0.5)
    fail_probability = max(0.0, min(0.95, fail_probability))
    retry_fraction = max(0.0, float(failure.get("retry_service_fraction", 0.0)))
    skip_probability = max(0.0, min(1.0, float(failure.get("skip_after_failure_probability", 1.0))))
    retry_delay = 0.0
    retries = 0
    skipped = False
    while rng.random() < fail_probability:
        if retries >= max_retries:
            skipped = True
            break
        retries += 1
        retry_delay += retry_fraction * base_service_time
        retry_delay += _sample_range(rng, failure.get("regrasp_settle_time_s", (0.0, 0.0)))
        if rng.random() < skip_probability:
            skipped = True
            break
        fail_probability *= 0.7
    return (retries, max(0.0, retry_delay), skipped)


def _busy_time_within_horizon(start_time: float, end_time: float, horizon: float) -> float:
    busy_end = min(horizon, end_time)
    if busy_end <= start_time:
        return 0.0
    return busy_end - start_time


def _time_overlap(a_start: float, a_end: float, b_start: float, b_end: float) -> bool:
    return min(a_end, b_end) > max(a_start, b_start)


def _distance3(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    dz = a[2] - b[2]
    return (dx * dx + dy * dy + dz * dz) ** 0.5


def _add3(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (float(a[0]) + float(b[0]), float(a[1]) + float(b[1]), float(a[2]) + float(b[2]))


def _clamp_point(point: tuple[float, float, float], workspace: Any) -> tuple[float, float, float]:
    return (
        min(max(float(point[0]), float(workspace.bounds_min[0])), float(workspace.bounds_max[0])),
        min(max(float(point[1]), float(workspace.bounds_min[1])), float(workspace.bounds_max[1])),
        min(max(float(point[2]), float(workspace.bounds_min[2])), float(workspace.bounds_max[2])),
    )


def _sample_vector(
    rng: random.Random,
    bounds: tuple[float, float, float],
) -> tuple[float, float, float]:
    return tuple(rng.uniform(-abs(float(value)), abs(float(value))) for value in bounds)


def _segment_distance_3d(
    a0: tuple[float, float, float],
    a1: tuple[float, float, float],
    b0: tuple[float, float, float],
    b1: tuple[float, float, float],
) -> float:
    planar_gap = _segment_distance_2d((a0[0], a0[1]), (a1[0], a1[1]), (b0[0], b0[1]), (b1[0], b1[1]))
    z_gap = abs((a0[2] + a1[2]) * 0.5 - (b0[2] + b1[2]) * 0.5)
    return math.sqrt(planar_gap * planar_gap + z_gap * z_gap)


def _polyline_distance_3d(
    a_points: tuple[tuple[float, float, float], ...],
    b_points: tuple[tuple[float, float, float], ...],
) -> float:
    if len(a_points) < 2 or len(b_points) < 2:
        return float("inf")
    best = float("inf")
    for a_idx in range(1, len(a_points)):
        for b_idx in range(1, len(b_points)):
            best = min(
                best,
                _segment_distance_3d(
                    a_points[a_idx - 1],
                    a_points[a_idx],
                    b_points[b_idx - 1],
                    b_points[b_idx],
                ),
            )
    return best


def _polyline_length_3d(points: tuple[tuple[float, float, float], ...]) -> float:
    if len(points) < 2:
        return 0.0
    return sum(_distance3(points[idx - 1], points[idx]) for idx in range(1, len(points)))


def _polyline_direction_3d(points: tuple[tuple[float, float, float], ...]) -> tuple[float, float, float]:
    if len(points) < 2:
        return (1.0, 0.0, 0.0)
    start = points[0]
    end = points[-1]
    dx = float(end[0]) - float(start[0])
    dy = float(end[1]) - float(start[1])
    dz = float(end[2]) - float(start[2])
    norm = math.sqrt(dx * dx + dy * dy + dz * dz)
    if norm <= 1e-12:
        return (1.0, 0.0, 0.0)
    return (dx / norm, dy / norm, dz / norm)


def _avoidance_shift_vector(
    current: tuple[tuple[float, float, float], ...],
    other: tuple[tuple[float, float, float], ...],
    lateral_shift: float,
) -> tuple[float, float, float]:
    current_dir = _polyline_direction_3d(current)
    ref = (
        float(current[min(len(current) - 1, len(current) // 2)][0] - other[min(len(other) - 1, len(other) // 2)][0]),
        float(current[min(len(current) - 1, len(current) // 2)][1] - other[min(len(other) - 1, len(other) // 2)][1]),
        0.0,
    )
    if abs(ref[0]) + abs(ref[1]) <= 1e-12:
        ref = (-current_dir[1], current_dir[0], 0.0)
    shift = _cross3(current_dir, (0.0, 0.0, 1.0))
    if math.sqrt(shift[0] * shift[0] + shift[1] * shift[1] + shift[2] * shift[2]) <= 1e-12:
        shift = (-ref[1], ref[0], 0.0)
    if shift[0] * ref[0] + shift[1] * ref[1] + shift[2] * ref[2] < 0.0:
        shift = (-shift[0], -shift[1], -shift[2])
    norm = math.sqrt(shift[0] * shift[0] + shift[1] * shift[1] + shift[2] * shift[2])
    if norm <= 1e-12:
        return (0.0, lateral_shift, 0.0)
    scale = lateral_shift / norm
    return (shift[0] * scale, shift[1] * scale, shift[2] * scale)


def _cross3(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _zone_overlap(a_map: dict[str, Any], b_map: dict[str, Any]) -> float:
    zones = set(a_map) | set(b_map)
    if not zones:
        return 0.0
    return sum(min(float(a_map.get(zone, 0.0)), float(b_map.get(zone, 0.0))) for zone in zones)


def _segment_distance_2d(
    a0: tuple[float, float],
    a1: tuple[float, float],
    b0: tuple[float, float],
    b1: tuple[float, float],
) -> float:
    if _segments_intersect(a0, a1, b0, b1):
        return 0.0
    return min(
        _point_to_segment_distance(a0, b0, b1),
        _point_to_segment_distance(a1, b0, b1),
        _point_to_segment_distance(b0, a0, a1),
        _point_to_segment_distance(b1, a0, a1),
    )


def _segments_intersect(
    a0: tuple[float, float],
    a1: tuple[float, float],
    b0: tuple[float, float],
    b1: tuple[float, float],
) -> bool:
    def orient(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    o1 = orient(a0, a1, b0)
    o2 = orient(a0, a1, b1)
    o3 = orient(b0, b1, a0)
    o4 = orient(b0, b1, a1)
    return (o1 == 0.0 and o2 == 0.0) or (
        (o1 <= 0.0 <= o2 or o2 <= 0.0 <= o1) and (o3 <= 0.0 <= o4 or o4 <= 0.0 <= o3)
    )


def _point_to_segment_distance(
    point: tuple[float, float],
    seg0: tuple[float, float],
    seg1: tuple[float, float],
) -> float:
    vx = seg1[0] - seg0[0]
    vy = seg1[1] - seg0[1]
    wx = point[0] - seg0[0]
    wy = point[1] - seg0[1]
    seg_len_sq = vx * vx + vy * vy
    if seg_len_sq <= 1e-12:
        dx = point[0] - seg0[0]
        dy = point[1] - seg0[1]
        return math.sqrt(dx * dx + dy * dy)
    t = max(0.0, min(1.0, (wx * vx + wy * vy) / seg_len_sq))
    proj_x = seg0[0] + t * vx
    proj_y = seg0[1] + t * vy
    dx = point[0] - proj_x
    dy = point[1] - proj_y
    return math.sqrt(dx * dx + dy * dy)


def _sample_range(
    rng: random.Random, value: tuple[float, float] | tuple[int, int] | list[float] | list[int] | Any
) -> float:
    if isinstance(value, (list, tuple)) and len(value) == 2:
        low = float(value[0])
        high = float(value[1])
        if high <= low:
            return low
        return rng.uniform(low, high)
    if isinstance(value, (int, float)):
        return float(value)
    return 0.0


def _range_tuple(value: Any) -> tuple[float, float]:
    if isinstance(value, (list, tuple)) and len(value) >= 2:
        return (float(value[0]), float(value[1]))
    scalar = float(value)
    return (scalar, scalar)


def _vector_tuple(value: Any) -> tuple[float, float, float]:
    if isinstance(value, (list, tuple)) and len(value) >= 3:
        return (float(value[0]), float(value[1]), float(value[2]))
    scalar = float(value)
    return (scalar, scalar, scalar)


def _range_mean(value: tuple[float, float] | tuple[int, int] | list[float] | list[int] | Any) -> float:
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return 0.5 * (float(value[0]) + float(value[1]))
    if isinstance(value, (int, float)):
        return float(value)
    return 0.0


def _normalized_range_position(
    sample: float,
    value: tuple[float, float] | tuple[int, int] | list[float] | list[int] | Any,
) -> float:
    if isinstance(value, (list, tuple)) and len(value) == 2:
        low = float(value[0])
        high = float(value[1])
        if high <= low:
            return 0.5
        return max(0.0, min(1.0, (float(sample) - low) / (high - low)))
    return 0.5


def _trajectory_time_value(value: float | Any) -> float:
    if hasattr(value, "trajectory_time_s"):
        return float(getattr(value, "trajectory_time_s"))
    return float(value)
