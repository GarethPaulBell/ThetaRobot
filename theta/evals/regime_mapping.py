from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.benchmark_runner import load_and_validate_configs, run_benchmark
from theta_core.experiment_log import save_json, utc_run_id


BenchmarkRunner = Callable[..., dict[str, Any]]

_DEGRADATION_SCORE_RATIO = 0.9
_DEGRADATION_ATTAINMENT_DROP = 0.1
_DEGRADATION_WAITING_FACTOR = 1.5
_DEGRADATION_WAITING_ABS_S = 0.03
_DEGRADATION_CONFLICT_DELTA = 0.08
_DEGRADATION_EXECUTION_FAILURE_DELTA = 0.05


def run_regime_mapping(
    repo_root: Path,
    *,
    total_candidates: int | None = None,
    random_seeds: list[int] | None = None,
    output_root: Path | None = None,
    include_burstiness: bool = False,
    axis_specs: list[dict[str, Any]] | None = None,
    benchmark_runner_fn: BenchmarkRunner = run_benchmark,
) -> dict[str, Any]:
    cfg = load_and_validate_configs(repo_root)
    mapping_id = utc_run_id()
    mapping_root = output_root or (repo_root / "results" / "sweeps" / f"regime_mapping_{mapping_id}")
    mapping_root.mkdir(parents=True, exist_ok=True)

    base_overrides = {
        **({"total_candidates": int(total_candidates)} if total_candidates is not None else {}),
        **({"random_seeds": list(random_seeds)} if random_seeds is not None else {}),
    }
    baseline_run_root = mapping_root / "baseline"
    baseline_summary = benchmark_runner_fn(
        repo_root,
        overrides=base_overrides or None,
        run_root_override=baseline_run_root,
        write_latest_pointer=False,
    )
    baseline_point = _point_record(
        axis_id="baseline",
        axis_label="Baseline",
        level_spec={"id": "current", "label": "Current", "order": 0},
        summary=baseline_summary,
        baseline_identity=None,
    )
    baseline_identity = dict(baseline_point["winner"])
    baseline_candidate = _candidate_status_from_summary(baseline_summary, baseline_identity)
    baseline_point["baseline_candidate"] = baseline_candidate
    baseline_point["comparison"] = {
        "stable": True,
        "degraded": False,
        "failed": False,
        "inverted": False,
        "failure_mode": None,
        "degradation_signals": [],
    }

    axes = axis_specs or default_regime_axes(cfg, include_burstiness=include_burstiness)
    axis_results: list[dict[str, Any]] = []
    for axis_spec in axes:
        level_points: list[dict[str, Any]] = []
        for level_spec in axis_spec.get("levels", []):
            level_overrides = {
                **base_overrides,
                **(level_spec.get("benchmark_overrides") or {}),
            }
            if bool(level_spec.get("is_baseline", False)):
                point = _copy_point_for_axis(baseline_point, axis_spec, level_spec)
            else:
                run_root = mapping_root / str(axis_spec["id"]) / str(level_spec["id"])
                summary = benchmark_runner_fn(
                    repo_root,
                    overrides=level_overrides or None,
                    run_root_override=run_root,
                    write_latest_pointer=False,
                )
                point = _point_record(
                    axis_id=str(axis_spec["id"]),
                    axis_label=str(axis_spec["label"]),
                    level_spec=level_spec,
                    summary=summary,
                    baseline_identity=baseline_identity,
                )
                point["baseline_candidate"] = _candidate_status_from_summary(summary, baseline_identity)
            point["comparison"] = classify_regime_point(
                point=point,
                baseline_point=baseline_point,
                baseline_identity=baseline_identity,
            )
            level_points.append(point)
        axis_results.append(
            {
                "axis_id": str(axis_spec["id"]),
                "axis_label": str(axis_spec["label"]),
                "levels": level_points,
            }
        )

    regime_mapping_summary = build_regime_mapping_summary(
        baseline_point=baseline_point,
        axis_results=axis_results,
    )
    regime_boundary_artifacts = build_regime_boundary_artifacts(
        baseline_point=baseline_point,
        axis_results=axis_results,
        regime_mapping_summary=regime_mapping_summary,
    )
    payload = {
        "regime_mapping_id": mapping_id,
        "benchmark_name": cfg["proof_point"]["benchmark_name"],
        "baseline_run": {
            "run_dir": baseline_summary.get("run_dir"),
            "summary_path": baseline_summary.get("summary_path"),
            "report_path": baseline_summary.get("report_path"),
        },
        "regime_mapping_summary": regime_mapping_summary,
        "regime_boundary_artifacts": regime_boundary_artifacts,
        "axis_results": axis_results,
    }
    save_json(mapping_root / "summary.json", payload)
    _write_regime_mapping_report(
        mapping_root / "report.md",
        benchmark_name=cfg["proof_point"]["benchmark_name"],
        mapping_id=mapping_id,
        baseline_point=baseline_point,
        regime_mapping_summary=regime_mapping_summary,
        regime_boundary_artifacts=regime_boundary_artifacts,
        axis_results=axis_results,
    )
    save_json(
        repo_root / "results" / "reports" / "latest_regime_mapping.json",
        {
            "authoritative_regime_mapping_id": mapping_id,
            "authoritative_regime_mapping_dir": str(mapping_root),
            "summary_path": str(mapping_root / "summary.json"),
            "report_path": str(mapping_root / "report.md"),
        },
    )
    return payload


def default_regime_axes(
    cfg: dict[str, Any],
    *,
    include_burstiness: bool = False,
) -> list[dict[str, Any]]:
    task_model = cfg["task_model"]
    scoring = cfg["scoring"]
    base_rate = float(task_model["arrival_process"]["rate_fruit_per_s"])
    rate_sweep = [float(rate) for rate in scoring.get("regime_analysis", {}).get("arrival_rate_sweep_fruit_per_s", [])]
    above_rates = [rate for rate in rate_sweep if rate > base_rate + 1e-9]
    below_rates = [rate for rate in rate_sweep if rate < base_rate - 1e-9]
    stress_rate = float(
        scoring.get("regime_analysis", {}).get("benchmark_targets", {}).get("stress_target_fruit_per_s", 0.0)
        or (max(rate_sweep) if rate_sweep else max(base_rate * 2.0, base_rate + 1.0))
    )
    throughput_axis = {
        "id": "throughput_pressure",
        "label": "Throughput Pressure",
        "levels": [
            {
                "id": "below_target",
                "label": "Below target",
                "order": 0,
                "benchmark_overrides": {
                    "arrival_rate_fruit_per_s": below_rates[-1] if below_rates else max(0.25, 0.5 * base_rate),
                },
            },
            {"id": "current", "label": "At target", "order": 1, "is_baseline": True},
            {
                "id": "above_target",
                "label": "Above target",
                "order": 2,
                "benchmark_overrides": {
                    "arrival_rate_fruit_per_s": above_rates[0] if above_rates else round(1.33 * base_rate, 6),
                },
            },
            {
                "id": "stressed",
                "label": "Clearly stressed",
                "order": 3,
                "benchmark_overrides": {
                    "arrival_rate_fruit_per_s": max(stress_rate, above_rates[-1] if above_rates else base_rate),
                },
            },
        ],
    }
    scene_cfg = task_model.get("scene_realism", {})
    scene_presets = [str(item) for item in scene_cfg.get("benchmark_scene_presets", ["scene_base"])]
    geometry_axis = {
        "id": "geometry_complexity",
        "label": "Geometry Complexity",
        "levels": [
            {
                "id": "lane_like",
                "label": "Lane-like",
                "order": 0,
                "benchmark_overrides": {
                    "task_model_overrides": {
                        "scene_realism": {
                            "scene_variant_count": 1,
                            "benchmark_scene_presets": ["scene_base"],
                            "generalized_geometry_active": True,
                        }
                    }
                },
            },
            {
                "id": "moderate",
                "label": "Moderately richer",
                "order": 1,
                "benchmark_overrides": {
                    "task_model_overrides": {
                        "scene_realism": {
                            "scene_variant_count": min(3, max(1, len(scene_presets))),
                            "benchmark_scene_presets": scene_presets[:3] if len(scene_presets) >= 3 else scene_presets,
                            "generalized_geometry_active": True,
                        }
                    }
                },
            },
            {
                "id": "constrained",
                "label": "Strongly constrained",
                "order": 2,
                "benchmark_overrides": {
                    "task_model_overrides": {
                        "scene_realism": {
                            "scene_variant_count": max(1, int(scene_cfg.get("scene_variant_count", 4))),
                            "benchmark_scene_presets": scene_presets,
                            "generalized_geometry_active": True,
                        }
                    }
                },
            },
        ],
    }
    congestion = task_model.get("place_congestion", {})
    coordination_axis = {
        "id": "coordination_density",
        "label": "Coordination Density",
        "levels": [
            {
                "id": "low_conflict",
                "label": "Low conflict",
                "order": 0,
                "benchmark_overrides": {
                    "task_model_overrides": {
                        "place_congestion": {
                            "enabled": True,
                            "lane_count": max(2, int(congestion.get("lane_count", 3)) + 1),
                            "occupancy_window_s": round(0.7 * float(congestion.get("occupancy_window_s", 0.25)), 6),
                            "cross_lane_spill_probability": round(
                                0.5 * float(congestion.get("cross_lane_spill_probability", 0.06)),
                                6,
                            ),
                        }
                    }
                },
            },
            {"id": "current", "label": "Current level", "order": 1, "is_baseline": True},
            {
                "id": "elevated",
                "label": "Elevated conflict",
                "order": 2,
                "benchmark_overrides": {
                    "task_model_overrides": {
                        "place_congestion": {
                            "enabled": True,
                            "lane_count": max(1, int(congestion.get("lane_count", 3)) - 1),
                            "occupancy_window_s": round(1.35 * float(congestion.get("occupancy_window_s", 0.25)), 6),
                            "cross_lane_spill_probability": round(
                                min(0.95, 1.5 * float(congestion.get("cross_lane_spill_probability", 0.06))),
                                6,
                            ),
                        }
                    }
                },
            },
            {
                "id": "stressed",
                "label": "Stressed congestion",
                "order": 3,
                "benchmark_overrides": {
                    "task_model_overrides": {
                        "place_congestion": {
                            "enabled": True,
                            "lane_count": 1,
                            "occupancy_window_s": round(1.7 * float(congestion.get("occupancy_window_s", 0.25)), 6),
                            "cross_lane_spill_probability": round(
                                min(0.99, 2.0 * float(congestion.get("cross_lane_spill_probability", 0.06))),
                                6,
                            ),
                        }
                    }
                },
            },
        ],
    }
    axes = [throughput_axis, geometry_axis, coordination_axis]
    if include_burstiness:
        source_flow = task_model.get("source_flow", {})
        axes.append(
            {
                "id": "arrival_burstiness",
                "label": "Arrival Burstiness",
                "levels": [
                    {
                        "id": "smooth",
                        "label": "Smooth arrivals",
                        "order": 0,
                        "benchmark_overrides": {
                            "task_model_overrides": {
                                "source_flow": {
                                    "burst_probability": 0.0,
                                }
                            }
                        },
                    },
                    {"id": "current", "label": "Current level", "order": 1, "is_baseline": True},
                    {
                        "id": "bursty",
                        "label": "Bursty arrivals",
                        "order": 2,
                        "benchmark_overrides": {
                            "task_model_overrides": {
                                "source_flow": {
                                    "burst_probability": round(
                                        min(0.95, 2.0 * float(source_flow.get("burst_probability", 0.08))),
                                        6,
                                    ),
                                    "burst_interval_scale": [0.35, 0.55],
                                    "recovery_interval_scale": [1.25, 1.55],
                                }
                            }
                        },
                    },
                ],
            }
        )
    return axes


def build_regime_mapping_summary(
    *,
    baseline_point: dict[str, Any],
    axis_results: list[dict[str, Any]],
) -> dict[str, Any]:
    varied_points = [
        point
        for axis in axis_results
        for point in axis.get("levels", [])
        if not bool(point.get("is_baseline_level", False))
    ]
    stable_points = [point for point in varied_points if bool(point["comparison"]["stable"])]
    winner_by_regime_point = [
        {
            "axis_id": axis["axis_id"],
            "axis_label": axis["axis_label"],
            "level_id": point["level_id"],
            "level_label": point["level_label"],
            "winner_genotype_id": point["winner"].get("genotype_id"),
            "winner_family": point["winner"].get("family"),
            "stable_relative_to_baseline": point["comparison"]["stable"],
            "degraded_relative_to_baseline": point["comparison"]["degraded"],
            "failed_relative_to_baseline": point["comparison"]["failed"],
            "inverted_relative_to_baseline": point["comparison"]["inverted"],
            "failure_mode": point["comparison"]["failure_mode"],
        }
        for axis in axis_results
        for point in axis.get("levels", [])
    ]
    axis_boundary_summaries = [_axis_boundary_summary(axis) for axis in axis_results]
    first_degradation = {
        axis["axis_id"]: axis["first_degradation_point"]
        for axis in axis_boundary_summaries
    }
    first_failure = {
        axis["axis_id"]: axis["first_failure_point"]
        for axis in axis_boundary_summaries
    }
    first_inversion = {
        axis["axis_id"]: axis["first_inversion_point"]
        for axis in axis_boundary_summaries
    }
    failure_modes: dict[str, int] = {}
    for axis in axis_boundary_summaries:
        for key in ("first_degradation_point", "first_failure_point", "first_inversion_point"):
            point = axis.get(key)
            if point is None:
                continue
            mode = point.get("failure_mode")
            if mode:
                failure_modes[mode] = failure_modes.get(mode, 0) + 1
    winner_stability_fraction = round(len(stable_points) / max(1, len(varied_points)), 6)
    basin_class = classify_winner_basin(axis_boundary_summaries, winner_stability_fraction)
    return {
        "axes_swept": [
            {
                "axis_id": axis["axis_id"],
                "axis_label": axis["axis_label"],
                "levels": [
                    {
                        "level_id": point["level_id"],
                        "level_label": point["level_label"],
                    }
                    for point in axis.get("levels", [])
                ],
            }
            for axis in axis_results
        ],
        "baseline_winner": {
            "candidate_id": baseline_point["winner"].get("candidate_id"),
            "genotype_id": baseline_point["winner"].get("genotype_id"),
            "family": baseline_point["winner"].get("family"),
        },
        "winner_by_regime_point": winner_by_regime_point,
        "winner_stability_fraction": winner_stability_fraction,
        "winner_first_degradation_point": first_degradation,
        "winner_first_failure_point": first_failure,
        "winner_first_inversion_point": first_inversion,
        "winner_basin_class": basin_class,
        "dominant_failure_modes": [
            {
                "failure_mode": mode,
                "count": count,
            }
            for mode, count in sorted(failure_modes.items(), key=lambda item: (-item[1], item[0]))
        ],
        "axis_boundary_summaries": axis_boundary_summaries,
        "plant_fit_interpretation": interpret_plant_fit(axis_boundary_summaries, basin_class),
        "control_vs_architecture_interpretation": interpret_control_vs_architecture(axis_boundary_summaries),
        "recommended_decision": recommend_regime_action(axis_boundary_summaries, basin_class),
    }


def build_regime_boundary_artifacts(
    *,
    baseline_point: dict[str, Any],
    axis_results: list[dict[str, Any]],
    regime_mapping_summary: dict[str, Any],
) -> dict[str, Any]:
    varied_points = [
        point
        for axis in axis_results
        for point in axis.get("levels", [])
        if not bool(point.get("is_baseline_level", False))
    ]
    stable_point = next(
        (
            point
            for point in varied_points
            if point["comparison"]["stable"] and not point["comparison"]["degraded"]
        ),
        baseline_point,
    )
    degraded_point = next((point for point in varied_points if point["comparison"]["degraded"]), None)
    failure_point = next((point for point in varied_points if point["comparison"]["failed"]), None)
    inversion_point = next((point for point in varied_points if point["comparison"]["inverted"]), None)
    return {
        "stable_case": _artifact_entry(
            stable_point,
            "stable_case",
            "Winner remains inside its basin at this regime point.",
        ),
        "degraded_case": _artifact_entry(
            degraded_point,
            "degraded_case",
            "Winner remains viable but performance has materially degraded.",
        ),
        "failed_case": _artifact_entry(
            failure_point,
            "failed_case",
            "Winner has crossed its feasible or stable operating boundary.",
        ),
        "inversion_case": _artifact_entry(
            inversion_point,
            "inversion_case",
            "Another candidate becomes preferable at this regime point.",
        ),
        "summary_explanation": {
            "winner_basin_class": regime_mapping_summary.get("winner_basin_class"),
            "recommended_decision": regime_mapping_summary.get("recommended_decision"),
        },
    }


def classify_regime_point(
    *,
    point: dict[str, Any],
    baseline_point: dict[str, Any],
    baseline_identity: dict[str, Any],
) -> dict[str, Any]:
    base_candidate = baseline_point.get("baseline_candidate", {})
    candidate_status = point.get("baseline_candidate", {})
    stable = _winner_key(point.get("winner", {})) == _winner_key(baseline_identity)
    inverted = not stable
    degraded_signals: list[str] = []
    failed = float(candidate_status.get("feasible_seed_fraction", 0.0) or 0.0) < 1.0
    base_score = float(base_candidate.get("score_mean", 0.0) or 0.0)
    point_score = float(candidate_status.get("score_mean", 0.0) or 0.0)
    if not failed and base_score > 0.0 and point_score / base_score < _DEGRADATION_SCORE_RATIO:
        degraded_signals.append("score_drop")
    base_attainment = float(base_candidate.get("attainment_ratio_mean", 0.0) or 0.0)
    point_attainment = float(candidate_status.get("attainment_ratio_mean", 0.0) or 0.0)
    if not failed and base_attainment - point_attainment > _DEGRADATION_ATTAINMENT_DROP:
        degraded_signals.append("attainment_drop")
    base_wait = float(base_candidate.get("waiting_time_s_mean", 0.0) or 0.0)
    point_wait = float(candidate_status.get("waiting_time_s_mean", 0.0) or 0.0)
    if not failed and point_wait - base_wait > _DEGRADATION_WAITING_ABS_S and point_wait > max(
        _DEGRADATION_WAITING_ABS_S,
        _DEGRADATION_WAITING_FACTOR * max(1e-9, base_wait),
    ):
        degraded_signals.append("waiting_growth")
    base_conflict = float(base_candidate.get("conflict_penalty_mean", 0.0) or 0.0)
    point_conflict = float(candidate_status.get("conflict_penalty_mean", 0.0) or 0.0)
    if not failed and point_conflict - base_conflict > _DEGRADATION_CONFLICT_DELTA:
        degraded_signals.append("conflict_growth")
    base_exec = float(base_candidate.get("execution_failure_event_fraction_mean", 0.0) or 0.0)
    point_exec = float(candidate_status.get("execution_failure_event_fraction_mean", 0.0) or 0.0)
    if not failed and point_exec - base_exec > _DEGRADATION_EXECUTION_FAILURE_DELTA:
        degraded_signals.append("execution_failure_growth")
    degraded = failed or inverted or bool(degraded_signals)
    return {
        "stable": stable,
        "degraded": degraded,
        "failed": failed,
        "inverted": inverted,
        "failure_mode": classify_failure_mode(
            point=point,
            baseline_point=baseline_point,
            degraded=degraded,
            failed=failed,
            inverted=inverted,
        ),
        "degradation_signals": degraded_signals,
    }


def classify_winner_basin(
    axis_boundary_summaries: list[dict[str, Any]],
    winner_stability_fraction: float,
) -> str:
    first_failure_count = sum(1 for axis in axis_boundary_summaries if axis.get("first_failure_point") is not None)
    early_degradation_count = sum(
        1
        for axis in axis_boundary_summaries
        if axis.get("first_degradation_point") is not None
        and int(axis["first_degradation_point"].get("order", 99)) <= 1
    )
    if winner_stability_fraction >= 0.75 and first_failure_count == 0 and early_degradation_count == 0:
        return "broad_plateau"
    if winner_stability_fraction <= 0.4 or first_failure_count >= 2 or early_degradation_count >= 2:
        return "sharp_peak"
    return "mixed_basin"


def interpret_plant_fit(axis_boundary_summaries: list[dict[str, Any]], basin_class: str) -> str:
    geometry_boundary = next(
        (axis for axis in axis_boundary_summaries if axis["axis_id"] == "geometry_complexity"),
        None,
    )
    if geometry_boundary and geometry_boundary.get("first_inversion_point") is not None:
        return "Retrofit-style or irregular geometry environments may prefer a broader-basin alternative."
    if basin_class == "broad_plateau":
        return "The current winner appears naturally robust across the bounded sweep envelope."
    if basin_class == "sharp_peak":
        return "The current winner needs tight operating constraints to stay inside its validated basin."
    return "The current winner has a usable core basin, but plant fit depends on how close operations run to the mapped edges."


def interpret_control_vs_architecture(axis_boundary_summaries: list[dict[str, Any]]) -> str:
    coordination_boundary = next(
        (axis for axis in axis_boundary_summaries if axis["axis_id"] == "coordination_density"),
        None,
    )
    if coordination_boundary and coordination_boundary.get("first_degradation_point") is not None:
        return "Control policy and congestion management materially affect performance near the mapped coordination boundary."
    if any(axis.get("first_inversion_point") is not None for axis in axis_boundary_summaries):
        return "Architecture robustness changes across regimes, so system selection matters as much as control tuning."
    return "Observed behaviour is driven more by intrinsic architecture robustness than by aggressive control-policy dependence."


def recommend_regime_action(axis_boundary_summaries: list[dict[str, Any]], basin_class: str) -> str:
    if any(axis.get("first_inversion_point") is not None for axis in axis_boundary_summaries):
        return "choose a broader-basin architecture"
    if basin_class == "sharp_peak":
        return "constrain operations to stay inside the current winner basin"
    if any(axis.get("first_degradation_point") is not None for axis in axis_boundary_summaries):
        return "operate as a system-plus-control bundle"
    return "design around the current winner"


def _point_record(
    *,
    axis_id: str,
    axis_label: str,
    level_spec: dict[str, Any],
    summary: dict[str, Any],
    baseline_identity: dict[str, Any] | None,
) -> dict[str, Any]:
    winner = _winner_identity(summary)
    baseline_candidate = _candidate_status_from_summary(summary, baseline_identity) if baseline_identity else None
    return {
        "point_id": f"{axis_id}:{level_spec['id']}",
        "axis_id": axis_id,
        "axis_label": axis_label,
        "level_id": str(level_spec["id"]),
        "level_label": str(level_spec["label"]),
        "order": int(level_spec.get("order", 0)),
        "is_baseline_level": bool(level_spec.get("is_baseline", False)),
        "run_dir": summary.get("run_dir"),
        "summary_path": summary.get("summary_path"),
        "report_path": summary.get("report_path"),
        "winner": winner,
        "winner_metrics": _winner_metrics(summary),
        "baseline_candidate": baseline_candidate,
        "production_debug_artifacts": dict(summary.get("production_debug_artifacts", {})),
        "production_benchmark_summary": dict(summary.get("production_benchmark_summary", {})),
    }


def _copy_point_for_axis(
    baseline_point: dict[str, Any],
    axis_spec: dict[str, Any],
    level_spec: dict[str, Any],
) -> dict[str, Any]:
    copied = json.loads(json.dumps(baseline_point))
    copied["point_id"] = f"{axis_spec['id']}:{level_spec['id']}"
    copied["axis_id"] = str(axis_spec["id"])
    copied["axis_label"] = str(axis_spec["label"])
    copied["level_id"] = str(level_spec["id"])
    copied["level_label"] = str(level_spec["label"])
    copied["order"] = int(level_spec.get("order", 0))
    copied["is_baseline_level"] = True
    return copied


def _winner_identity(summary: dict[str, Any]) -> dict[str, Any]:
    top = (summary.get("global_leaderboard") or [None])[0]
    candidate = (top or {}).get("candidate", {})
    return {
        "candidate_id": candidate.get("candidate_id"),
        "genotype_id": candidate.get("genotype_id") or candidate.get("candidate_id"),
        "family": candidate.get("family"),
    }


def _winner_metrics(summary: dict[str, Any]) -> dict[str, Any]:
    top = (summary.get("global_leaderboard") or [None])[0]
    metrics = (top or {}).get("metrics", {})
    target = float(summary.get("effective_target_fruit_per_s", 0.0) or 0.0)
    throughput = float(metrics.get("throughput", 0.0) or 0.0)
    return {
        "score": metrics.get("score"),
        "throughput": metrics.get("throughput"),
        "attainment_ratio": round(throughput / max(1e-9, target), 6) if target > 0.0 else None,
        "waiting_time_s": metrics.get("waiting_time_s"),
        "conflict_penalty": metrics.get("conflict_penalty"),
        "scene_obstacle_pressure_mean": metrics.get("trajectory_scene_obstacle_pressure_mean"),
        "execution_failure_event_fraction": metrics.get("coordination_execution_failure_event_fraction"),
    }


def _candidate_status_from_summary(
    summary: dict[str, Any],
    baseline_identity: dict[str, Any] | None,
) -> dict[str, Any]:
    if not baseline_identity:
        return {}
    seed_results = _seed_results_from_summary(summary)
    if not seed_results:
        return {
            "candidate_id": baseline_identity.get("candidate_id"),
            "genotype_id": baseline_identity.get("genotype_id"),
            "family": baseline_identity.get("family"),
            "seed_count": 0,
            "feasible_seed_fraction": 0.0,
            "rejection_reason_counts": {},
            "dynamic_infeasible_reason_counts": {},
        }
    target = float(summary.get("effective_target_fruit_per_s", 0.0) or 0.0)
    score_values: list[float] = []
    throughput_values: list[float] = []
    wait_values: list[float] = []
    conflict_values: list[float] = []
    scene_values: list[float] = []
    execution_failure_values: list[float] = []
    ranks: list[int] = []
    rejection_reasons: dict[str, int] = {}
    dynamic_reasons: dict[str, int] = {}
    feasible_seed_count = 0
    for seed_result in seed_results:
        ranked = seed_result.get("ranked_results", [])
        matched_rank = _find_ranked_candidate(ranked, baseline_identity)
        if matched_rank is not None:
            feasible_seed_count += 1
            metrics = matched_rank["metrics"]
            ranks.append(int(ranked.index(matched_rank) + 1))
            score_values.append(float(metrics.get("score", 0.0) or 0.0))
            throughput_values.append(float(metrics.get("throughput", 0.0) or 0.0))
            wait_values.append(float(metrics.get("waiting_time_s", 0.0) or 0.0))
            conflict_values.append(float(metrics.get("conflict_penalty", 0.0) or 0.0))
            scene_values.append(float(metrics.get("trajectory_scene_obstacle_pressure_mean", 0.0) or 0.0))
            execution_failure_values.append(
                float(metrics.get("coordination_execution_failure_event_fraction", 0.0) or 0.0)
            )
            continue
        rejected = _find_rejected_candidate(seed_result, baseline_identity)
        if rejected is not None:
            reason = str(rejected.get("rejection_reason", "unknown"))
            rejection_reasons[reason] = rejection_reasons.get(reason, 0) + 1
            dynamic_reason = rejected.get("dynamic_infeasible_reason")
            if dynamic_reason:
                dynamic_key = str(dynamic_reason)
                dynamic_reasons[dynamic_key] = dynamic_reasons.get(dynamic_key, 0) + 1
    return {
        "candidate_id": baseline_identity.get("candidate_id"),
        "genotype_id": baseline_identity.get("genotype_id"),
        "family": baseline_identity.get("family"),
        "seed_count": len(seed_results),
        "feasible_seed_count": feasible_seed_count,
        "feasible_seed_fraction": round(feasible_seed_count / max(1, len(seed_results)), 6),
        "rank_mean": round(sum(ranks) / len(ranks), 6) if ranks else None,
        "score_mean": round(sum(score_values) / len(score_values), 6) if score_values else None,
        "throughput_mean": round(sum(throughput_values) / len(throughput_values), 6) if throughput_values else None,
        "attainment_ratio_mean": round(
            sum(value / max(1e-9, target) for value in throughput_values) / len(throughput_values),
            6,
        )
        if throughput_values and target > 0.0
        else None,
        "waiting_time_s_mean": round(sum(wait_values) / len(wait_values), 6) if wait_values else None,
        "conflict_penalty_mean": round(sum(conflict_values) / len(conflict_values), 6) if conflict_values else None,
        "scene_obstacle_pressure_mean": round(sum(scene_values) / len(scene_values), 6) if scene_values else None,
        "execution_failure_event_fraction_mean": round(
            sum(execution_failure_values) / len(execution_failure_values),
            6,
        )
        if execution_failure_values
        else None,
        "rejection_reason_counts": rejection_reasons,
        "dynamic_infeasible_reason_counts": dynamic_reasons,
    }


def _seed_results_from_summary(summary: dict[str, Any]) -> list[dict[str, Any]]:
    inline = summary.get("seed_results")
    if isinstance(inline, list):
        return [dict(item) for item in inline]
    run_files = [Path(path) for path in summary.get("run_files", []) if Path(path).exists()]
    seed_results: list[dict[str, Any]] = []
    for path in run_files:
        payload = json.loads(path.read_text(encoding="utf-8"))
        seed_result = payload.get("seed_result")
        if isinstance(seed_result, dict):
            seed_results.append(seed_result)
    return seed_results


def _find_ranked_candidate(
    ranked_results: list[dict[str, Any]],
    baseline_identity: dict[str, Any],
) -> dict[str, Any] | None:
    baseline_key = _winner_key(baseline_identity)
    for row in ranked_results:
        if _winner_key(row.get("candidate", {})) == baseline_key:
            return row
    return None


def _find_rejected_candidate(
    seed_result: dict[str, Any],
    baseline_identity: dict[str, Any],
) -> dict[str, Any] | None:
    candidates_by_id = {
        str(candidate["candidate_id"]): candidate
        for candidate in seed_result.get("generated_candidates", [])
        if isinstance(candidate, dict)
    }
    baseline_key = _winner_key(baseline_identity)
    for rejected in seed_result.get("rejected_candidates", []):
        candidate = candidates_by_id.get(str(rejected.get("candidate_id")))
        if candidate is not None and _winner_key(candidate) == baseline_key:
            return rejected
    return None


def _winner_key(candidate: dict[str, Any]) -> str | None:
    return str(candidate.get("genotype_id") or candidate.get("candidate_id") or "") or None


def classify_failure_mode(
    *,
    point: dict[str, Any],
    baseline_point: dict[str, Any],
    degraded: bool,
    failed: bool,
    inverted: bool,
) -> str | None:
    if not degraded and not failed and not inverted:
        return None
    candidate_status = point.get("baseline_candidate", {})
    rejection_reasons = set(candidate_status.get("rejection_reason_counts", {}))
    dynamic_reasons = set(candidate_status.get("dynamic_infeasible_reason_counts", {}))
    if any("access" in reason or "corridor" in reason for reason in rejection_reasons):
        return "reachability / access failure"
    if any(
        token in reason
        for reason in rejection_reasons | dynamic_reasons
        for token in ("infeasible", "traction", "clearance", "path", "warp")
    ):
        return "trajectory / pathing limitation"
    base_candidate = baseline_point.get("baseline_candidate", {})
    point_candidate = point.get("baseline_candidate", {})
    point_conflict = float(point_candidate.get("conflict_penalty_mean", 0.0) or 0.0)
    base_conflict = float(base_candidate.get("conflict_penalty_mean", 0.0) or 0.0)
    point_wait = float(point_candidate.get("waiting_time_s_mean", 0.0) or 0.0)
    base_wait = float(base_candidate.get("waiting_time_s_mean", 0.0) or 0.0)
    if point_conflict - base_conflict > _DEGRADATION_CONFLICT_DELTA or point_wait > max(
        _DEGRADATION_WAITING_ABS_S,
        _DEGRADATION_WAITING_FACTOR * max(1e-9, base_wait),
    ):
        return "coordination / congestion collapse"
    point_exec = float(point_candidate.get("execution_failure_event_fraction_mean", 0.0) or 0.0)
    base_exec = float(base_candidate.get("execution_failure_event_fraction_mean", 0.0) or 0.0)
    if point_exec - base_exec > _DEGRADATION_EXECUTION_FAILURE_DELTA:
        return "execution-uncertainty sensitivity"
    if inverted:
        winner_metrics = point.get("winner_metrics", {})
        baseline_score = float(point_candidate.get("score_mean", 0.0) or 0.0)
        winner_score = float(winner_metrics.get("score", 0.0) or 0.0)
        baseline_throughput = float(point_candidate.get("throughput_mean", 0.0) or 0.0)
        winner_throughput = float(winner_metrics.get("throughput", 0.0) or 0.0)
        if abs(winner_throughput - baseline_throughput) <= 0.05 * max(1.0, winner_throughput) and winner_score > baseline_score:
            return "cost / complexity trade-off"
    return "trajectory / pathing limitation"


def _axis_boundary_summary(axis_result: dict[str, Any]) -> dict[str, Any]:
    ordered = sorted(axis_result.get("levels", []), key=lambda item: int(item.get("order", 0)))
    varied = [point for point in ordered if not bool(point.get("is_baseline_level", False))]
    first_degradation = next((point for point in varied if point["comparison"]["degraded"]), None)
    first_failure = next((point for point in varied if point["comparison"]["failed"]), None)
    first_inversion = next((point for point in varied if point["comparison"]["inverted"]), None)
    return {
        "axis_id": axis_result["axis_id"],
        "axis_label": axis_result["axis_label"],
        "winner_stable_all_varied_points": all(point["comparison"]["stable"] for point in varied),
        "first_degradation_point": _boundary_point(first_degradation),
        "first_failure_point": _boundary_point(first_failure),
        "first_inversion_point": _boundary_point(first_inversion),
    }


def _boundary_point(point: dict[str, Any] | None) -> dict[str, Any] | None:
    if point is None:
        return None
    return {
        "point_id": point["point_id"],
        "level_id": point["level_id"],
        "level_label": point["level_label"],
        "order": point["order"],
        "winner_genotype_id": point["winner"].get("genotype_id"),
        "winner_family": point["winner"].get("family"),
        "failure_mode": point["comparison"].get("failure_mode"),
        "summary_path": point.get("summary_path"),
        "report_path": point.get("report_path"),
    }


def _artifact_entry(
    point: dict[str, Any] | None,
    artifact_kind: str,
    fallback_explanation: str,
) -> dict[str, Any]:
    if point is None:
        return {
            "artifact_kind": artifact_kind,
            "available": False,
            "explanation": "No matching regime point was observed within the bounded sweep.",
        }
    return {
        "artifact_kind": artifact_kind,
        "available": True,
        "axis_id": point["axis_id"],
        "axis_label": point["axis_label"],
        "level_id": point["level_id"],
        "level_label": point["level_label"],
        "run_dir": point.get("run_dir"),
        "summary_path": point.get("summary_path"),
        "report_path": point.get("report_path"),
        "production_debug_artifacts": point.get("production_debug_artifacts", {}),
        "explanation": point["comparison"].get("failure_mode") or fallback_explanation,
    }


def _write_regime_mapping_report(
    path: Path,
    *,
    benchmark_name: str,
    mapping_id: str,
    baseline_point: dict[str, Any],
    regime_mapping_summary: dict[str, Any],
    regime_boundary_artifacts: dict[str, Any],
    axis_results: list[dict[str, Any]],
) -> None:
    lines: list[str] = []
    lines.append(f"# Theta Regime Mapping Report ({benchmark_name})")
    lines.append("")
    lines.append(f"- Regime mapping ID: `{mapping_id}`")
    lines.append(f"- Baseline winner: `{baseline_point['winner'].get('genotype_id')}`")
    lines.append(f"- Baseline family: `{baseline_point['winner'].get('family')}`")
    lines.append(f"- Winner stability fraction: `{regime_mapping_summary.get('winner_stability_fraction')}`")
    lines.append(f"- Winner basin class: `{regime_mapping_summary.get('winner_basin_class')}`")
    lines.append(f"- Recommended decision: `{regime_mapping_summary.get('recommended_decision')}`")
    lines.append("")
    lines.append("## Boundary Summary")
    lines.append("")
    lines.append("| Axis | First Degradation | First Failure | First Inversion |")
    lines.append("|---|---|---|---|")
    for axis in regime_mapping_summary.get("axis_boundary_summaries", []):
        lines.append(
            f"| {axis['axis_label']} | "
            f"{_boundary_label(axis.get('first_degradation_point'))} | "
            f"{_boundary_label(axis.get('first_failure_point'))} | "
            f"{_boundary_label(axis.get('first_inversion_point'))} |"
        )
    lines.append("")
    lines.append("## Regime Points")
    lines.append("")
    lines.append("| Axis | Level | Winner | Stable | Degraded | Failed | Inverted | Failure Mode |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for axis in axis_results:
        for point in axis.get("levels", []):
            comparison = point["comparison"]
            lines.append(
                f"| {axis['axis_label']} | {point['level_label']} | {point['winner'].get('genotype_id')} | "
                f"{comparison.get('stable')} | {comparison.get('degraded')} | {comparison.get('failed')} | "
                f"{comparison.get('inverted')} | {comparison.get('failure_mode') or 'n/a'} |"
            )
    lines.append("")
    lines.append("## Plant-Fit Interpretation")
    lines.append("")
    lines.append(f"- {regime_mapping_summary.get('plant_fit_interpretation')}")
    lines.append("")
    lines.append("## Control vs Architecture")
    lines.append("")
    lines.append(f"- {regime_mapping_summary.get('control_vs_architecture_interpretation')}")
    lines.append("")
    lines.append("## Boundary Artifacts")
    lines.append("")
    for artifact_name in ("stable_case", "degraded_case", "failed_case", "inversion_case"):
        artifact = regime_boundary_artifacts.get(artifact_name, {})
        lines.append(f"- `{artifact_name}` available: `{artifact.get('available')}`")
        if artifact.get("available"):
            lines.append(
                f"- `{artifact_name}` point: `{artifact.get('axis_label')} / {artifact.get('level_label')}`"
            )
            lines.append(f"- `{artifact_name}` summary_path: `{artifact.get('summary_path')}`")
            lines.append(f"- `{artifact_name}` explanation: `{artifact.get('explanation')}`")
        else:
            lines.append(f"- `{artifact_name}` explanation: `{artifact.get('explanation')}`")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _boundary_label(point: dict[str, Any] | None) -> str:
    if point is None:
        return "not reached"
    return f"{point['level_label']} ({point.get('failure_mode') or 'boundary'})"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Theta Phase 13 regime mapping.")
    parser.add_argument("--total-candidates", type=int, default=None)
    parser.add_argument("--random-seeds", nargs="*", type=int, default=None)
    parser.add_argument("--output-root", type=Path, default=None)
    parser.add_argument("--include-burstiness", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    payload = run_regime_mapping(
        ROOT,
        total_candidates=args.total_candidates,
        random_seeds=args.random_seeds,
        output_root=args.output_root,
        include_burstiness=args.include_burstiness,
    )
    print(
        json.dumps(
            {
                "regime_mapping_id": payload["regime_mapping_id"],
                "winner_basin_class": payload["regime_mapping_summary"]["winner_basin_class"],
                "winner_stability_fraction": payload["regime_mapping_summary"]["winner_stability_fraction"],
            },
            indent=2,
        )
    )
