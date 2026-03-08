from dataclasses import dataclass
import math
import random
from typing import Any


@dataclass(frozen=True)
class CoordinationResult:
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


def run_coordination_sim(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    trajectory_time_s: float,
    seed: int,
) -> CoordinationResult:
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
    total_place_congestion_delay = 0.0
    total_retry_delay = 0.0
    queue_events = 0
    blocking_events = 0
    interference_events = 0
    retry_events = 0
    shared_zone_conflicts = 0
    corridor_conflicts = 0
    place_state = _init_place_state(task_model)

    for arrival_time in arrival_times:
        task = _sample_task(rng, task_model)
        worker_idx, service_time = _select_worker(
            candidate=candidate,
            workers=workers,
            task=task,
            trajectory_time_s=trajectory_time_s,
            arrival_time=arrival_time,
            task_model=task_model,
        )
        queued_start = max(arrival_time, float(workers[worker_idx]["available_at"]))
        queue_delay = max(0.0, queued_start - arrival_time)
        start_time = queued_start
        if queue_delay > 0.0:
            queue_events += 1
            total_queue_delay += queue_delay
        start_time, reservation = _resolve_reservations(
            candidate=candidate,
            workers=workers,
            worker_idx=worker_idx,
            task=task,
            proposed_start=start_time,
            service_time=service_time,
            task_model=task_model,
        )
        if reservation["reservation_delay"] > 0.0:
            blocking_events += 1
        total_reservation_delay += float(reservation["reservation_delay"])
        total_shared_zone_delay += float(reservation["shared_zone_delay"])
        total_corridor_delay += float(reservation["corridor_delay"])
        interference_events += int(reservation["interference_events"])
        shared_zone_conflicts += int(reservation["shared_zone_conflicts"])
        corridor_conflicts += int(reservation["corridor_conflicts"])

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

        reservation_plan = _reservation_plan(
            candidate=candidate,
            worker=workers[worker_idx],
            task=task,
            start_time=start_time,
            service_time=actual_service_time,
            task_model=task_model,
        )
        workers[worker_idx]["available_at"] = end_time
        workers[worker_idx]["task_start"] = start_time
        workers[worker_idx]["task_end"] = end_time
        workers[worker_idx]["task"] = task
        workers[worker_idx]["reservation"] = reservation_plan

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
    conflict_penalty = min(
        1.0,
        0.4 * (shared_zone_pressure / (1.0 + shared_zone_pressure))
        + 0.4 * (corridor_pressure / (1.0 + corridor_pressure))
        + 0.2 * interference_pressure,
    )

    return CoordinationResult(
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
    )


def _select_worker(
    candidate: dict[str, Any],
    workers: list[dict[str, Any]],
    task: dict[str, Any],
    trajectory_time_s: float,
    arrival_time: float,
    task_model: dict[str, Any],
) -> tuple[int, float]:
    best_idx = 0
    best_finish = float("inf")
    best_service = max(0.05, trajectory_time_s)
    for idx, worker in enumerate(workers):
        service_time = _service_time(candidate, worker, task, trajectory_time_s, task_model)
        predicted_start = max(arrival_time, float(worker["available_at"]))
        predicted_finish = predicted_start + service_time
        if predicted_finish < best_finish:
            best_idx = idx
            best_finish = predicted_finish
            best_service = service_time
    return (best_idx, best_service)


def _resolve_reservations(
    candidate: dict[str, Any],
    workers: list[dict[str, Any]],
    worker_idx: int,
    task: dict[str, Any],
    proposed_start: float,
    service_time: float,
    task_model: dict[str, Any],
) -> tuple[float, dict[str, float | int]]:
    worker = workers[worker_idx]
    start_time = proposed_start
    total_shared_zone_delay = 0.0
    total_corridor_delay = 0.0
    shared_zone_conflicts = 0
    corridor_conflicts = 0
    interference_events = 0
    for _ in range(len(workers) + 6):
        plan = _reservation_plan(candidate, worker, task, start_time, service_time, task_model)
        next_start = start_time
        best_shared_delay = 0.0
        best_corridor_delay = 0.0
        shared_hit = False
        corridor_hit = False
        local_interference = 0
        for idx, other in enumerate(workers):
            if idx == worker_idx or other["reservation"] is None:
                continue
            other_plan = other["reservation"]
            if float(other["task_end"]) <= start_time:
                continue
            conflict = _reservation_conflict(candidate, worker, other, plan, other_plan, task_model)
            if not conflict["conflict"]:
                continue
            local_interference += 1
            next_start = max(next_start, start_time + float(conflict["delay_to_release"]))
            if float(conflict["shared_zone_delay"]) > 0.0:
                best_shared_delay = max(best_shared_delay, float(conflict["shared_zone_delay"]))
                shared_hit = True
            if float(conflict["corridor_delay"]) > 0.0:
                best_corridor_delay = max(best_corridor_delay, float(conflict["corridor_delay"]))
                corridor_hit = True
        if next_start <= start_time + 1e-9:
            return (
                start_time,
                {
                    "reservation_delay": round((start_time - proposed_start), 6),
                    "shared_zone_delay": round(total_shared_zone_delay, 6),
                    "corridor_delay": round(total_corridor_delay, 6),
                    "shared_zone_conflicts": shared_zone_conflicts,
                    "corridor_conflicts": corridor_conflicts,
                    "interference_events": interference_events,
                },
            )
        start_time = next_start
        total_shared_zone_delay += best_shared_delay
        total_corridor_delay += best_corridor_delay
        interference_events += local_interference
        if shared_hit:
            shared_zone_conflicts += 1
        if corridor_hit:
            corridor_conflicts += 1
    return (
        start_time,
        {
            "reservation_delay": round((start_time - proposed_start), 6),
            "shared_zone_delay": round(total_shared_zone_delay, 6),
            "corridor_delay": round(total_corridor_delay, 6),
            "shared_zone_conflicts": shared_zone_conflicts,
            "corridor_conflicts": corridor_conflicts,
            "interference_events": interference_events,
        },
    )


def _reservation_plan(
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
        "worker_anchor": (float(worker["anchor_x"]), float(worker["anchor_y"])),
        "worker_point": (float(worker["anchor_x"]), float(worker["anchor_y"]), _vertical_relief(candidate, task_model)),
    }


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
    buffer = _reservation_buffer(candidate, worker, other)

    pick_overlap = _time_overlap(plan["pick_start"], plan["pick_end"], other_plan["pick_start"], other_plan["pick_end"])
    if pick_overlap and _shared_zone_conflict(candidate, plan["pick_point"], other_plan["pick_point"], task_model):
        shared_delay = max(shared_delay, other_plan["pick_end"] - plan["pick_start"] + buffer)

    place_overlap = _time_overlap(
        plan["place_start"],
        plan["place_end"],
        other_plan["place_start"],
        other_plan["place_end"],
    )
    if place_overlap and _shared_zone_conflict(candidate, plan["place_point"], other_plan["place_point"], task_model):
        shared_delay = max(shared_delay, other_plan["place_end"] - plan["place_start"] + buffer)

    transfer_overlap = _time_overlap(
        plan["transfer_start"],
        plan["transfer_end"],
        other_plan["transfer_start"],
        other_plan["transfer_end"],
    )
    if transfer_overlap and _corridor_conflict(candidate, plan, other_plan, task_model):
        corridor_delay = max(corridor_delay, other_plan["transfer_end"] - plan["transfer_start"] + buffer)

    delay = max(0.0, shared_delay, corridor_delay)
    return {
        "conflict": delay > 0.0,
        "delay_to_release": max(0.0, delay),
        "shared_zone_delay": max(0.0, shared_delay),
        "corridor_delay": max(0.0, corridor_delay),
    }


def _service_time(
    candidate: dict[str, Any],
    worker: dict[str, Any],
    task: dict[str, Any],
    trajectory_time_s: float,
    task_model: dict[str, Any],
) -> float:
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
    return max(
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
    )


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
    if worker["mover_idx"] == other["mover_idx"]:
        base += 0.025
    if str(candidate.get("family", "")) == "rod_link_grabber_array":
        base += 0.01
    return base


def _shared_zone_conflict(
    candidate: dict[str, Any],
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    task_model: dict[str, Any],
) -> bool:
    object_radius = 0.0006 * _range_mean(task_model.get("diameter_mm", (0.0, 0.0)))
    required_gap = 0.16 + object_radius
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
) -> bool:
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
    return _segment_distance_3d(
        plan["pick_point"],
        plan["place_point"],
        other_plan["pick_point"],
        other_plan["place_point"],
    ) < max(0.08, corridor_gap)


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


def _segment_distance_3d(
    a0: tuple[float, float, float],
    a1: tuple[float, float, float],
    b0: tuple[float, float, float],
    b1: tuple[float, float, float],
) -> float:
    planar_gap = _segment_distance_2d((a0[0], a0[1]), (a1[0], a1[1]), (b0[0], b0[1]), (b1[0], b1[1]))
    z_gap = abs((a0[2] + a1[2]) * 0.5 - (b0[2] + b1[2]) * 0.5)
    return math.sqrt(planar_gap * planar_gap + z_gap * z_gap)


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
