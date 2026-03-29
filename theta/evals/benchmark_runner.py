from __future__ import annotations

import json
from pathlib import Path
import sys
from time import perf_counter
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from benchmark.architecture_types import (
    instantiate_candidate_machine_runtime,
    instantiate_machine_candidates,
    load_machine_genotypes,
)
from theta_core.experiment_log import (
    save_json,
    utc_run_id,
    write_leaderboard_csv,
    write_markdown_report,
)
from evals.sensitivity_runner import summarize_sensitivity
from theta_core.coordination_sim import run_coordination_sim
from theta_core.reachability import precheck_reachability
from theta_core.search import evaluate_seed, summarize_reproducibility
from theta_core.task_sampler import sample_feasibility_tasks
from theta_core.trajectory_estimator import estimate_trajectory
from theta_core.trajectory_solver import plan_machine_task_trajectory


def load_and_validate_configs(repo_root: Path) -> dict[str, Any]:
    proof = _load_yaml(repo_root / "benchmark" / "proof_point.yaml", "proof_point.yaml")
    required_proof_fields = [
        "benchmark_name",
        "canonical_inputs",
        "architecture_families",
        "baseline",
        "search",
        "result_policy",
    ]
    _require_fields(proof, required_proof_fields, "proof_point.yaml")

    refs = proof["canonical_inputs"]
    _require_fields(
        refs,
        ["task_model", "cost_model", "scoring", "success_criteria", "families"],
        "proof_point.yaml.canonical_inputs",
    )

    task_model = _load_yaml(repo_root / refs["task_model"], refs["task_model"])
    cost_model = _load_yaml(repo_root / refs["cost_model"], refs["cost_model"])
    scoring = _load_yaml(repo_root / refs["scoring"], refs["scoring"])
    success_criteria = _load_yaml(repo_root / refs["success_criteria"], refs["success_criteria"])
    families = _load_yaml(repo_root / refs["families"], refs["families"])
    architecture_genotypes = load_machine_genotypes(repo_root, task_model, families)

    _validate_task_model(task_model)
    _validate_cost_model(cost_model)
    _validate_scoring(scoring)
    _validate_success_criteria(success_criteria)
    _validate_consistency(proof, task_model, scoring, families, architecture_genotypes)

    return {
        "proof_point": proof,
        "task_model": task_model,
        "cost_model": cost_model,
        "scoring": scoring,
        "success_criteria": success_criteria,
        "families": families,
        "architecture_genotypes": architecture_genotypes,
    }


def run_benchmark(
    repo_root: Path,
    *,
    overrides: dict[str, Any] | None = None,
    run_root_override: Path | None = None,
    write_latest_pointer: bool = True,
) -> dict[str, Any]:
    benchmark_start = perf_counter()
    cfg = load_and_validate_configs(repo_root)
    if overrides:
        _apply_run_overrides(repo_root, cfg, overrides)
    proof = cfg["proof_point"]
    seeds = list(proof["search"]["random_seeds"])
    run_id = utc_run_id()

    run_root = run_root_override or (repo_root / "results" / "runs" / f"run_{run_id}")
    reports_dir = repo_root / "results" / "reports"
    run_root.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    seed_results: list[dict[str, Any]] = []
    run_files: list[str] = []
    for seed in seeds:
        explicit_candidates = instantiate_machine_candidates(
            cfg.get("architecture_genotypes", []),
            cfg["families"],
            seed=int(seed),
            benchmark_version=str(proof["benchmark_name"]),
        )
        result = evaluate_seed(
            proof_point_cfg=cfg["proof_point"],
            task_model_cfg=cfg["task_model"],
            families_cfg=cfg["families"],
            scoring_cfg=cfg["scoring"],
            cost_model_cfg=cfg["cost_model"],
            seed=int(seed),
            explicit_candidates=explicit_candidates,
        )
        seed_results.append(result)

        seed_dir = run_root / f"seed_{seed}"
        seed_json = seed_dir / "run.json"
        save_json(
            seed_json,
            {
                "run_id": run_id,
                "benchmark_name": proof["benchmark_name"],
                "benchmark_version": proof["benchmark_name"],
                "seed": int(seed),
                "config_snapshot": cfg,
                "seed_result": result,
            },
        )
        run_files.append(str(seed_json))
    benchmark_runtime_s = perf_counter() - benchmark_start

    reproducibility = summarize_reproducibility(seed_results)
    global_leaderboard = _global_leaderboard(seed_results)
    top_per_family = _top_per_family(global_leaderboard)
    baseline_family = proof["baseline"]["family"]
    baseline_best = _best_from_family(global_leaderboard, baseline_family)
    baseline_nominal = _nominal_baseline(seed_results, global_leaderboard)
    sensitivity_start = perf_counter()
    sensitivity_summary = summarize_sensitivity([Path(path) for path in run_files])
    sensitivity_runtime_s = perf_counter() - sensitivity_start
    feasibility_summary = _feasibility_summary(seed_results)
    catalog_coverage_summary = _catalog_coverage_summary(
        seed_results=seed_results,
        architecture_genotypes=cfg.get("architecture_genotypes", []),
        task_model=cfg["task_model"],
    )
    regime_summary = _regime_summary(global_leaderboard, cfg["scoring"])
    flow_realism_summary = _flow_realism_summary(global_leaderboard)
    contested_regime_summary = _contested_regime_summary(sensitivity_summary)
    coordination_summary = _coordination_summary(global_leaderboard)
    motion_archetype_summary = _motion_archetype_summary(global_leaderboard)
    evaluation_mode_summary = _evaluation_mode_summary(global_leaderboard)
    scene_coverage_summary = _scene_coverage_summary(global_leaderboard, cfg["task_model"])
    execution_uncertainty_summary = _execution_uncertainty_summary(global_leaderboard, cfg["task_model"])
    production_benchmark_summary = _production_benchmark_summary(
        task_model=cfg["task_model"],
        scoring=cfg["scoring"],
        global_leaderboard=global_leaderboard,
        benchmark_runtime_s=benchmark_runtime_s,
        sensitivity_runtime_s=sensitivity_runtime_s,
    )
    simulation_bridge_summary = _simulation_bridge_summary(
        global_leaderboard=global_leaderboard,
        task_model=cfg["task_model"],
        production_benchmark_summary=production_benchmark_summary,
    )
    architecture_summary = _architecture_summary(global_leaderboard)
    deployment_realism_summary = _deployment_realism_summary(global_leaderboard)
    production_debug_artifacts = _write_production_debug_exports(
        run_root=run_root,
        summary_path=run_root / "summary.json",
        run_files=run_files,
        seed_results=seed_results,
        global_leaderboard=global_leaderboard,
        task_model=cfg["task_model"],
    )
    verdict_summary = _classify_result(
        proof=proof,
        scoring=cfg["scoring"],
        reproducibility=reproducibility,
        sensitivity_summary=sensitivity_summary,
        feasibility_summary=feasibility_summary,
        catalog_coverage_summary=catalog_coverage_summary,
        regime_summary=regime_summary,
    )

    summary = {
        "run_id": run_id,
        "benchmark_name": proof["benchmark_name"],
        "benchmark_mode": cfg["task_model"].get("architecture_genotypes", {}).get("benchmark_mode", "legacy_search"),
        "run_dir": str(run_root),
        "summary_path": str(run_root / "summary.json"),
        "report_path": str(run_root / "report.md"),
        "effective_arrival_rate_fruit_per_s": cfg["task_model"]["arrival_process"]["rate_fruit_per_s"],
        "effective_target_fruit_per_s": cfg["scoring"]["primary_objective"]["throughput_target_fruit_per_s"],
        "seeds": seeds,
        "reproducibility_summary": reproducibility,
        "sensitivity_summary": sensitivity_summary,
        "feasibility_summary": feasibility_summary,
        "catalog_coverage_summary": catalog_coverage_summary,
        "regime_summary": regime_summary,
        "flow_realism_summary": flow_realism_summary,
        "contested_regime_summary": contested_regime_summary,
        "coordination_summary": coordination_summary,
        "motion_archetype_summary": motion_archetype_summary,
        "evaluation_mode_summary": evaluation_mode_summary,
        "scene_coverage_summary": scene_coverage_summary,
        "execution_uncertainty_summary": execution_uncertainty_summary,
        "simulation_bridge_summary": simulation_bridge_summary,
        "architecture_summary": architecture_summary,
        "deployment_realism_summary": deployment_realism_summary,
        "production_benchmark_summary": production_benchmark_summary,
        "production_debug_artifacts": production_debug_artifacts,
        "verdict_summary": verdict_summary,
        "global_leaderboard": global_leaderboard,
        "top_per_family": top_per_family,
        "baseline_family": baseline_family,
        "baseline_best": baseline_best,
        "baseline_nominal": baseline_nominal,
        "coverage_report": _coverage(seed_results),
        "auditor_inputs": {
            "candidate_count_per_family": _search_coverage(seed_results),
            "candidate_count_total_per_family": _coverage(seed_results),
            "best_per_family": top_per_family,
            "baseline_comparison": {
                "baseline_best": baseline_best,
                "baseline_nominal": baseline_nominal,
                "global_best": global_leaderboard[0] if global_leaderboard else None,
                "score_margin_vs_best_baseline": _margin(global_leaderboard[0] if global_leaderboard else None, baseline_best),
                "score_margin_vs_nominal_baseline": _margin(
                    global_leaderboard[0] if global_leaderboard else None, baseline_nominal
                ),
            },
            "seed_level_variability": reproducibility,
            "seed_reports": [
                {
                    "seed": r["seed"],
                    "candidate_count_per_family": r["auditor_inputs"]["search_count_per_family"],
                    "candidate_count_total_per_family": r["auditor_inputs"]["candidate_count_per_family"],
                    "score_margin_vs_baseline": r["auditor_inputs"]["score_margin_vs_baseline"],
                    "score_margin_vs_nominal_baseline": r["auditor_inputs"].get(
                        "score_margin_vs_nominal_baseline"
                    ),
                    "best_per_family": r["auditor_inputs"]["best_per_family"],
                    "baseline_nominal": r["auditor_inputs"].get("baseline_nominal_4_cartesian"),
                    "parameter_diversity_per_family": r["auditor_inputs"]["parameter_diversity_per_family"],
                }
                for r in seed_results
            ],
        },
        "run_files": run_files,
    }

    save_json(run_root / "summary.json", summary)
    save_json(run_root / "sensitivity_summary.json", sensitivity_summary)
    if write_latest_pointer:
        save_json(reports_dir / "latest_run.json", {
            "authoritative_run_id": run_id,
            "authoritative_run_dir": str(run_root),
            "run_files": run_files,
            "summary_path": str(run_root / "summary.json"),
        })

    write_leaderboard_csv(run_root / "global_leaderboard.csv", global_leaderboard)
    _write_top_per_family_csv(run_root / "top_per_family.csv", top_per_family)
    write_markdown_report(
        path=run_root / "report.md",
        benchmark_name=proof["benchmark_name"],
        benchmark_mode=cfg["task_model"].get("architecture_genotypes", {}).get("benchmark_mode", "legacy_search"),
        run_id=run_id,
        seed_results=seed_results,
        reproducibility=reproducibility,
        baseline_family=baseline_family,
        baseline_best=baseline_best,
        baseline_nominal=baseline_nominal,
        sensitivity_summary=sensitivity_summary,
        feasibility_summary=feasibility_summary,
        catalog_coverage_summary=catalog_coverage_summary,
        regime_summary=regime_summary,
        flow_realism_summary=flow_realism_summary,
        contested_regime_summary=contested_regime_summary,
        coordination_summary=coordination_summary,
        motion_archetype_summary=motion_archetype_summary,
        evaluation_mode_summary=evaluation_mode_summary,
        scene_coverage_summary=scene_coverage_summary,
        execution_uncertainty_summary=execution_uncertainty_summary,
        simulation_bridge_summary=simulation_bridge_summary,
        architecture_summary=architecture_summary,
        deployment_realism_summary=deployment_realism_summary,
        production_benchmark_summary=production_benchmark_summary,
        production_debug_artifacts=production_debug_artifacts,
        verdict_summary=verdict_summary,
    )
    return summary


def _apply_run_overrides(repo_root: Path, cfg: dict[str, Any], overrides: dict[str, Any]) -> None:
    allow_partial_catalog_validation = bool(overrides.get("allow_partial_catalog_validation", False))
    arrival_rate = overrides.get("arrival_rate_fruit_per_s")
    if arrival_rate is not None:
        rate = float(arrival_rate)
        cfg["task_model"]["arrival_process"]["rate_fruit_per_s"] = rate
        cfg["task_model"]["throughput_target_fruit_per_s"] = rate
        cfg["scoring"]["primary_objective"]["throughput_target_fruit_per_s"] = rate
    target_rate = overrides.get("throughput_target_fruit_per_s")
    if target_rate is not None:
        cfg["task_model"]["throughput_target_fruit_per_s"] = float(target_rate)
        cfg["scoring"]["primary_objective"]["throughput_target_fruit_per_s"] = float(target_rate)
    total_candidates = overrides.get("total_candidates")
    if total_candidates is not None:
        cfg["proof_point"]["search"]["total_candidates"] = int(total_candidates)
    random_seeds = overrides.get("random_seeds")
    if random_seeds is not None:
        cfg["proof_point"]["search"]["random_seeds"] = [int(seed) for seed in random_seeds]
    benchmark_name = overrides.get("benchmark_name")
    if benchmark_name is not None:
        cfg["proof_point"]["benchmark_name"] = str(benchmark_name)
    task_model_overrides = overrides.get("task_model_overrides")
    if isinstance(task_model_overrides, dict):
        _deep_update(cfg["task_model"], task_model_overrides)
    scoring_overrides = overrides.get("scoring_overrides")
    if isinstance(scoring_overrides, dict):
        _deep_update(cfg["scoring"], scoring_overrides)
    enabled_archetypes = overrides.get("enabled_motion_archetypes")
    if enabled_archetypes is not None:
        motion_cfg = cfg["task_model"].setdefault("reachable_volume_motion", {})
        motion_cfg["enabled_archetypes"] = [str(item) for item in enabled_archetypes]
    enabled_genotype_ids = overrides.get("enabled_genotype_ids")
    if enabled_genotype_ids is not None:
        genotype_cfg = cfg["task_model"].setdefault("architecture_genotypes", {})
        genotype_cfg["enabled_ids"] = [str(item) for item in enabled_genotype_ids]
    if isinstance(task_model_overrides, dict) or enabled_genotype_ids is not None:
        cfg["architecture_genotypes"] = load_machine_genotypes(repo_root, cfg["task_model"], cfg["families"])
    _validate_task_model(cfg["task_model"])
    _validate_scoring(cfg["scoring"])
    _validate_consistency(
        cfg["proof_point"],
        cfg["task_model"],
        cfg["scoring"],
        cfg["families"],
        cfg.get("architecture_genotypes", []),
        allow_partial_catalog_validation=allow_partial_catalog_validation,
    )


def _deep_update(target: dict[str, Any], overrides: dict[str, Any]) -> None:
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            _deep_update(target[key], value)
            continue
        target[key] = value


def _load_yaml(path: Path, label: str) -> dict[str, Any]:
    if not path.exists():
        raise ValueError(f"Missing config file referenced by manifest: {label} ({path})")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{label} must contain a YAML mapping")
    return data


def _require_fields(obj: dict[str, Any], fields: list[str], label: str) -> None:
    missing = [field for field in fields if field not in obj]
    if missing:
        raise ValueError(f"{label} missing required fields: {missing}")


def _validate_task_model(task_model: dict[str, Any]) -> None:
    required = [
        "pick_region_m",
        "place_region_m",
        "footprint_limit_m",
        "height_limit_m",
        "throughput_target_fruit_per_s",
        "evaluation_horizon_s",
        "arrival_process",
        "max_effector_velocity_m_per_s",
        "max_effector_acceleration_m_per_s2",
    ]
    _require_fields(task_model, required, "task_model")
    handling = task_model.get("handling_variability")
    if handling is not None:
        _require_fields(
            handling,
            [
                "settle_time_s",
                "arrival_jitter_fraction",
                "service_time_jitter_fraction",
                "diameter_velocity_sensitivity",
                "mass_acceleration_sensitivity",
                "bruising_speed_scale",
            ],
            "task_model.handling_variability",
        )
    source_flow = task_model.get("source_flow")
    if source_flow is not None:
        _require_fields(
            source_flow,
            [
                "burst_probability",
                "burst_length_tasks",
                "burst_interval_scale",
                "recovery_interval_scale",
            ],
            "task_model.source_flow",
        )
    place_congestion = task_model.get("place_congestion")
    if place_congestion is not None:
        _require_fields(
            place_congestion,
            [
                "enabled",
                "lane_count",
                "local_delay_s",
                "occupancy_window_s",
                "same_lane_penalty_s",
                "cross_lane_spill_probability",
            ],
            "task_model.place_congestion",
        )
    failure_handling = task_model.get("failure_handling")
    if failure_handling is not None:
        _require_fields(
            failure_handling,
            [
                "grasp_failure_probability",
                "diameter_failure_sensitivity",
                "mass_failure_sensitivity",
                "retry_service_fraction",
                "max_retries",
                "skip_after_failure_probability",
                "regrasp_settle_time_s",
            ],
            "task_model.failure_handling",
        )
    reachable_volume_motion = task_model.get("reachable_volume_motion")
    if reachable_volume_motion is not None:
        _require_fields(
            reachable_volume_motion,
            ["enabled_archetypes", "zonal_workspace"],
            "task_model.reachable_volume_motion",
        )
        zonal_workspace = reachable_volume_motion.get("zonal_workspace", {})
        _require_fields(
            zonal_workspace,
            [
                "source_local",
                "destination_local",
                "shared_corridor",
                "high_clearance",
                "safe_shell",
                "congested_release_band",
            ],
            "task_model.reachable_volume_motion.zonal_workspace",
        )
    architecture_genotypes = task_model.get("architecture_genotypes")
    if architecture_genotypes is not None:
        _require_fields(
            architecture_genotypes,
            ["directory", "enabled_ids", "outer_loop_objective"],
            "task_model.architecture_genotypes",
        )
        if str(architecture_genotypes.get("benchmark_mode", "")) != "genotype_catalog":
            raise ValueError("task_model.architecture_genotypes.benchmark_mode must be 'genotype_catalog'")
        _require_fields(
            architecture_genotypes,
            ["benchmark_mode", "min_enabled_per_family", "min_feasible_unique_per_family"],
            "task_model.architecture_genotypes",
        )
        weights = architecture_genotypes.get("outer_loop_objective", {})
        _require_fields(
            weights,
            [
                "throughput_weight",
                "collision_risk_weight",
                "complexity_weight",
                "footprint_weight",
                "robustness_weight",
            ],
            "task_model.architecture_genotypes.outer_loop_objective",
        )
    native_feasibility = task_model.get("native_feasibility")
    if native_feasibility is not None:
        _require_fields(
            native_feasibility,
            [
                "samples_per_axis",
                "max_tasks",
                "min_task_feasible_fraction",
                "min_source_access_fraction",
                "min_destination_access_fraction",
                "clearance_margin_m",
                "corridor_margin_m",
            ],
            "task_model.native_feasibility",
        )
    native_motion_planner = task_model.get("native_motion_planner")
    if native_motion_planner is not None:
        _require_fields(
            native_motion_planner,
            [
                "speed_scales",
                "horizon_s",
                "iteration_cap",
                "brake_yield_pause_s",
            ],
            "task_model.native_motion_planner",
        )
    replanning_optimization = task_model.get("replanning_optimization")
    if replanning_optimization is not None:
        _require_fields(
            replanning_optimization,
            [
                "enabled",
                "occupancy_aware_active",
                "iteration_cap",
                "lateral_shift_scales",
                "vertical_lift_step_m",
                "min_clearance_gain_m",
                "min_waypoint_shift_m",
                "max_objective_cost_scale",
            ],
            "task_model.replanning_optimization",
        )
    execution_uncertainty = task_model.get("execution_uncertainty")
    if execution_uncertainty is not None:
        _require_fields(
            execution_uncertainty,
            [
                "enabled",
                "arrival_perturbation_s",
                "latency_spread_s",
                "response_time_scale",
                "state_estimation_error_m",
                "grasp_execution_error_m",
                "place_execution_error_m",
                "recovery_state_error_trigger_m",
                "recovery_clearance_margin_trigger_m",
                "recovery_delay_s",
                "replan_delay_s",
                "replan_on_scene_blocking",
                "max_recovery_attempts",
            ],
            "task_model.execution_uncertainty",
        )
    production_benchmark = task_model.get("production_benchmark")
    if production_benchmark is not None:
        _require_fields(
            production_benchmark,
            [
                "candidate_runtime_budget_s",
                "benchmark_runtime_budget_s",
                "sensitivity_runtime_budget_s",
                "debug_max_serialized_tasks",
                "debug_max_conflicts",
                "export_trajectory_debug",
                "export_occupancy_conflict_trace",
                "export_failure_case_replay",
            ],
            "task_model.production_benchmark",
        )
    scene_realism = task_model.get("scene_realism")
    if scene_realism is not None:
        _require_fields(
            scene_realism,
            [
                "enabled",
                "scene_variant_count",
                "benchmark_scene_presets",
                "max_tasks_per_scene",
                "generalized_geometry_active",
                "supported_geometry_types",
                "synthetic_obstacle_radius_scale",
                "synthetic_obstacle_lateral_offset_scale",
                "obstacle_clearance_margin_m",
                "obstacle_height_fraction",
                "source_state_offsets_m",
                "destination_state_offsets_m",
            ],
            "task_model.scene_realism",
        )
    simulation_bridge = task_model.get("simulation_bridge")
    if simulation_bridge is not None:
        _require_fields(
            simulation_bridge,
            [
                "mode_label",
                "scene_fidelity_level",
                "occupancy_precision_mode",
                "obstacle_aware_planning_active",
                "full_simulation_ready",
                "not_full_simulation_reasons",
            ],
            "task_model.simulation_bridge",
        )


def _validate_cost_model(cost_model: dict[str, Any]) -> None:
    _require_fields(
        cost_model,
        [
            "component_costs",
            "controls_integration_costs",
            "sensing_instrumentation_costs",
            "deployment_labor",
            "deployment_complexity_weights",
        ],
        "cost_model",
    )
    _require_fields(
        cost_model["component_costs"],
        ["linear_axis", "rotary_joint", "gripper", "controller_channel"],
        "cost_model.component_costs",
    )
    _require_fields(
        cost_model["controls_integration_costs"],
        ["base", "per_motion_axis", "per_actuator", "per_mover", "per_shared_zone_link", "shared_zone_supervisor"],
        "cost_model.controls_integration_costs",
    )
    _require_fields(
        cost_model["sensing_instrumentation_costs"],
        ["base", "per_actuator", "per_effector", "per_shared_zone_link", "dense_array_monitoring"],
        "cost_model.sensing_instrumentation_costs",
    )
    _require_fields(
        cost_model["deployment_labor"],
        [
            "engineering_rate_per_hour",
            "commissioning_base_hours",
            "per_motion_axis_hours",
            "per_effector_hours",
            "shared_zone_coordination_hours",
            "per_m2_hours",
            "family_calibration_hours",
        ],
        "cost_model.deployment_labor",
    )
    _require_fields(
        cost_model["deployment_complexity_weights"],
        ["controls_architecture", "sensing_instrumentation", "commissioning", "maintenance", "integration"],
        "cost_model.deployment_complexity_weights",
    )


def _validate_scoring(scoring: dict[str, Any]) -> None:
    _require_fields(scoring, ["scoring_mode", "primary_objective", "classification_rules"], "scoring")
    _require_fields(
        scoring["primary_objective"], ["throughput_target_fruit_per_s"], "scoring.primary_objective"
    )
    if scoring["scoring_mode"] not in ("constrained_cost_minimisation", "utility_score", "ranking_tradeoff"):
        raise ValueError(
            "scoring.scoring_mode must be 'constrained_cost_minimisation', 'utility_score', or 'ranking_tradeoff'"
        )
    regime_cfg = scoring.get("regime_analysis")
    if regime_cfg is not None:
        _require_fields(
            regime_cfg,
            [
                "arrival_rate_sweep_fruit_per_s",
                "contested_attainment_fraction",
                "near_target_attainment_fraction",
                "sensitivity_target_fractions",
                "weight_perturbation_fraction",
                "calibrated_target_source",
                "calibrated_target_multiplier",
                "contested_deficit_weight_scale",
                "contested_throughput_weight_scale",
                "classification",
                "primary_selection",
            ],
            "scoring.regime_analysis",
        )
        _require_fields(
            regime_cfg["classification"],
            [
                "contested_min_attainment_ratio",
                "contested_max_attainment_ratio",
                "edge_min_attainment_ratio",
            ],
            "scoring.regime_analysis.classification",
        )
        _require_fields(
            regime_cfg["primary_selection"],
            [
                "minimum_nontrivial_family_count",
                "minimum_feasible_candidates_per_family",
                "dominance_threshold",
            ],
            "scoring.regime_analysis.primary_selection",
        )


def _validate_success_criteria(success_criteria: dict[str, Any]) -> None:
    _require_fields(
        success_criteria,
        ["success_criteria"],
        "success_criteria",
    )
    rules = success_criteria["success_criteria"]
    _require_fields(
        rules,
        ["robust_winner", "conditional_winner", "no_clear_winner", "benchmark_inconclusive"],
        "success_criteria.success_criteria",
    )


def _validate_consistency(
    proof: dict[str, Any],
    task_model: dict[str, Any],
    scoring: dict[str, Any],
    families: dict[str, Any],
    architecture_genotypes: list[dict[str, Any]],
    *,
    allow_partial_catalog_validation: bool = False,
) -> None:
    if not isinstance(proof["architecture_families"], list) or not proof["architecture_families"]:
        raise ValueError("proof_point.yaml architecture_families must be a non-empty list")

    family_pool = families.get("families", {})
    for family in proof["architecture_families"]:
        if family not in family_pool:
            raise ValueError(f"Family '{family}' from proof_point.yaml missing in families.yaml")
    baseline_family = proof["baseline"].get("family")
    if baseline_family not in proof["architecture_families"]:
        raise ValueError("Baseline family must also appear in proof_point.yaml architecture_families")
    nominal_params = proof.get("baseline", {}).get("nominal_configuration", {}).get("parameters", {})
    if nominal_params:
        family_cfg = family_pool.get(baseline_family, {})
        family_params = family_cfg.get("parameters", {})
        unknown_nominal = sorted(set(nominal_params.keys()) - set(family_params.keys()))
        if unknown_nominal:
            raise ValueError(
                f"Baseline nominal_configuration.parameters reference undefined parameters: {unknown_nominal}"
            )
    if int(proof["search"]["total_candidates"]) <= 0:
        raise ValueError("search.total_candidates must be > 0")
    seeds = proof["search"].get("random_seeds", [])
    if not isinstance(seeds, list) or not seeds:
        raise ValueError("search.random_seeds must be a non-empty list")
    if len(set(seeds)) != len(seeds):
        raise ValueError("search.random_seeds must not contain duplicates")

    throughput_a = float(task_model["throughput_target_fruit_per_s"])
    throughput_b = float(scoring["primary_objective"]["throughput_target_fruit_per_s"])
    arrival_rate = float(task_model.get("arrival_process", {}).get("rate_fruit_per_s", throughput_a))
    if abs(throughput_a - throughput_b) > 1e-9:
        raise ValueError(
            "Inconsistent throughput target: task_model.throughput_target_fruit_per_s "
            "must equal scoring.primary_objective.throughput_target_fruit_per_s"
        )
    if abs(arrival_rate - throughput_a) > 1e-9:
        raise ValueError(
            "Inconsistent benchmark regime: task_model.arrival_process.rate_fruit_per_s "
            "must equal task_model.throughput_target_fruit_per_s"
        )
    if architecture_genotypes:
        genotype_families = {str(item["family"]) for item in architecture_genotypes}
        unknown = sorted(genotype_families - set(proof["architecture_families"]))
        if unknown:
            raise ValueError(f"Enabled genotypes reference families outside proof_point.yaml: {unknown}")
        if not any(str(item.get("source", "")) == "baseline_nominal" for item in architecture_genotypes):
            raise ValueError("architecture_genotypes must include one baseline_nominal entry")
        genotype_cfg = task_model.get("architecture_genotypes", {})
        min_enabled = int(genotype_cfg.get("min_enabled_per_family", 0))
        counts: dict[str, int] = {}
        for item in architecture_genotypes:
            family = str(item["family"])
            counts[family] = counts.get(family, 0) + 1
        if not allow_partial_catalog_validation and set(counts) != set(proof["architecture_families"]):
            raise ValueError("architecture_genotypes must cover every family in proof_point.yaml")
        if not allow_partial_catalog_validation and any(count != min_enabled for count in counts.values()):
            raise ValueError(
                "architecture_genotypes.enabled_ids must be balanced at exactly "
                f"{min_enabled} entries per family"
            )


def _global_leaderboard(seed_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for result in seed_results:
        rows.extend(result["ranked_results"])
    return sorted(rows, key=lambda r: r["metrics"]["score"], reverse=True)


def _top_per_family(global_leaderboard: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for row in global_leaderboard:
        family = row["candidate"]["family"]
        if family not in out:
            out[family] = row
    return out


def _best_from_family(global_leaderboard: list[dict[str, Any]], family: str) -> dict[str, Any] | None:
    for row in global_leaderboard:
        if row["candidate"]["family"] == family:
            return row
    return None


def _nominal_baseline(seed_results: list[dict[str, Any]], global_leaderboard: list[dict[str, Any]]) -> dict[str, Any] | None:
    for row in global_leaderboard:
        if row["candidate"].get("source") == "baseline_nominal":
            return {"candidate": row["candidate"], "feasible": True, "metrics": row["metrics"]}
    for result in seed_results:
        record = result["auditor_inputs"].get("baseline_nominal_4_cartesian")
        if record:
            return record
    return None


def _feasibility_summary(seed_results: list[dict[str, Any]]) -> dict[str, Any]:
    totals: dict[str, int] = {}
    feasible: dict[str, int] = {}
    rejection_reasons: dict[str, dict[str, int]] = {}
    reachability_stages: dict[str, dict[str, int]] = {}
    source_access: dict[str, list[float]] = {}
    destination_access: dict[str, list[float]] = {}
    corridor_overlap: dict[str, list[float]] = {}
    packaging_loss: dict[str, list[float]] = {}
    for result in seed_results:
        seed_audit = result["auditor_inputs"]
        for family, count in result["family_coverage"].items():
            totals[family] = totals.get(family, 0) + int(count)
        for family, count in seed_audit.get("feasible_count_per_family", {}).items():
            feasible[family] = feasible.get(family, 0) + int(count)
        for family, reason_counts in seed_audit.get("rejection_reason_counts_per_family", {}).items():
            family_counts = rejection_reasons.setdefault(family, {})
            for reason, count in reason_counts.items():
                family_counts[reason] = family_counts.get(reason, 0) + int(count)
        for family, stage_counts in seed_audit.get("reachability_stage_counts_per_family", {}).items():
            family_stage_counts = reachability_stages.setdefault(family, {})
            for stage, count in stage_counts.items():
                family_stage_counts[stage] = family_stage_counts.get(stage, 0) + int(count)
        for row in result.get("ranked_results", []):
            family = row["candidate"]["family"]
            metrics = row["metrics"]
            _append_metric(source_access, family, metrics.get("reachability_source_access_ratio"))
            _append_metric(destination_access, family, metrics.get("reachability_destination_access_ratio"))
            _append_metric(corridor_overlap, family, metrics.get("reachability_corridor_overlap_ratio"))
            _append_metric(packaging_loss, family, metrics.get("reachability_packaging_loss_ratio"))
    feasible_fraction = {
        family: round(feasible.get(family, 0) / max(1, totals.get(family, 0)), 6)
        for family in totals
    }
    max_gap = 0.0
    if feasible_fraction:
        max_gap = max(feasible_fraction.values()) - min(feasible_fraction.values())
    return {
        "generated_count_per_family": totals,
        "feasible_count_per_family": feasible,
        "feasible_fraction_per_family": feasible_fraction,
        "max_feasible_fraction_gap": round(max_gap, 6),
        "rejection_reason_counts_per_family": rejection_reasons,
        "reachability_stage_counts_per_family": reachability_stages,
        "second_stage_pass_count_per_family": {
            family: counts.get("second_stage_pass", 0) for family, counts in reachability_stages.items()
        },
        "second_stage_reject_count_per_family": {
            family: counts.get("second_stage_reject", 0) for family, counts in reachability_stages.items()
        },
        "source_access_ratio_mean_per_family": _mean_map(source_access),
        "destination_access_ratio_mean_per_family": _mean_map(destination_access),
        "corridor_overlap_ratio_mean_per_family": _mean_map(corridor_overlap),
        "packaging_loss_ratio_mean_per_family": _mean_map(packaging_loss),
    }


def _catalog_coverage_summary(
    *,
    seed_results: list[dict[str, Any]],
    architecture_genotypes: list[dict[str, Any]],
    task_model: dict[str, Any],
) -> dict[str, Any]:
    enabled_count_per_family: dict[str, int] = {}
    for genotype in architecture_genotypes:
        family = str(genotype["family"])
        enabled_count_per_family[family] = enabled_count_per_family.get(family, 0) + 1

    unique_feasible_ids: dict[str, set[str]] = {}
    geometry_backed_feasible_ids: dict[str, set[str]] = {}
    task_native_feasible_ids: dict[str, set[str]] = {}
    for result in seed_results:
        for row in result.get("ranked_results", []):
            family = str(row["candidate"]["family"])
            genotype_id = str(row["candidate"].get("genotype_id", row["candidate"]["candidate_id"]))
            unique_feasible_ids.setdefault(family, set()).add(genotype_id)
            model_kind = str(row["metrics"].get("reachability_model_kind", ""))
            if model_kind == "geometry_backed":
                geometry_backed_feasible_ids.setdefault(family, set()).add(genotype_id)
            if model_kind == "task_native":
                task_native_feasible_ids.setdefault(family, set()).add(genotype_id)

    unique_feasible_count_per_family = {
        family: len(ids) for family, ids in unique_feasible_ids.items()
    }
    geometry_backed_feasible_count_per_family = {
        family: len(ids) for family, ids in geometry_backed_feasible_ids.items()
    }
    task_native_feasible_count_per_family = {
        family: len(ids) for family, ids in task_native_feasible_ids.items()
    }
    genotype_cfg = task_model.get("architecture_genotypes", {})
    min_enabled = int(genotype_cfg.get("min_enabled_per_family", 0))
    min_feasible_unique = int(genotype_cfg.get("min_feasible_unique_per_family", 0))
    families = sorted(enabled_count_per_family)
    balance_pass = bool(families) and all(count == min_enabled for count in enabled_count_per_family.values())
    feasible_representation_pass = bool(families) and all(
        unique_feasible_count_per_family.get(family, 0) >= min_feasible_unique for family in families
    )
    return {
        "benchmark_mode": str(genotype_cfg.get("benchmark_mode", "legacy_search")),
        "enabled_genotype_count_per_family": enabled_count_per_family,
        "unique_feasible_genotype_count_per_family": unique_feasible_count_per_family,
        "task_native_feasible_count_per_family": task_native_feasible_count_per_family,
        "geometry_backed_feasible_count_per_family": geometry_backed_feasible_count_per_family,
        "catalog_balance_pass": balance_pass,
        "feasible_representation_pass": feasible_representation_pass,
        "minimum_enabled_per_family": min_enabled,
        "minimum_feasible_unique_per_family": min_feasible_unique,
    }


def _classify_result(
    proof: dict[str, Any],
    scoring: dict[str, Any],
    reproducibility: dict[str, Any],
    sensitivity_summary: dict[str, Any],
    feasibility_summary: dict[str, Any],
    catalog_coverage_summary: dict[str, Any],
    regime_summary: dict[str, Any],
) -> dict[str, Any]:
    min_seed_agreement = float(scoring["classification_rules"].get("minimum_seed_agreement_fraction", 0.6))
    robust_margin_fraction = float(scoring["classification_rules"].get("robust_margin_fraction", 0.05))
    winner_agreement = float(reproducibility.get("winner_family_agreement_fraction", 0.0) or 0.0)
    nominal_margin = sensitivity_summary.get("scenarios", [{}])[0].get("score_margin_vs_nominal_baseline_mean")
    changed_scenarios = list(sensitivity_summary.get("winner_changed_scenarios", []))
    feasible_gap = float(feasibility_summary.get("max_feasible_fraction_gap", 0.0) or 0.0)
    sensitivity_available = int(sensitivity_summary.get("scenario_count", 0)) > 1
    regime_label = str(regime_summary.get("regime_label", "unknown"))
    benchmark_mode = str(catalog_coverage_summary.get("benchmark_mode", "legacy_search"))

    reasons: list[str] = []
    label = "robust winner"

    if not sensitivity_available and proof.get("result_policy", {}).get("require_sensitivity_checks", False):
        label = "benchmark inconclusive"
        reasons.append("required sensitivity checks were not executed")
    if winner_agreement < min_seed_agreement:
        label = "benchmark inconclusive"
        reasons.append("winner family is unstable across seeds")
    if not bool(catalog_coverage_summary.get("catalog_balance_pass")):
        label = "benchmark inconclusive"
        reasons.append("enabled catalog is not balanced across families")
    if not bool(catalog_coverage_summary.get("feasible_representation_pass")):
        label = "benchmark inconclusive"
        reasons.append("a family has fewer than the required feasible catalog genotypes")
    if benchmark_mode != "genotype_catalog" and feasible_gap > 0.15:
        label = "benchmark inconclusive"
        reasons.append("effective feasible coverage differs materially across families")
    if regime_label == "infeasible_regime_ranking":
        reasons.append("ranking is being evaluated in a strongly subtarget throughput regime")

    if label != "benchmark inconclusive":
        if changed_scenarios:
            label = "conditional winner"
            reasons.append("winner family changes under mild perturbations")
        elif nominal_margin is None or nominal_margin <= 0.0:
            label = "no clear winner"
            reasons.append("winner does not maintain a positive margin over the nominal baseline")
        else:
            base_row = next((x for x in sensitivity_summary.get("scenarios", []) if x.get("name") == "base"), None)
            nominal_margins = [
                float(seed_row["score_margin_vs_nominal_baseline"])
                for seed_row in (base_row or {}).get("per_seed", [])
                if seed_row.get("score_margin_vs_nominal_baseline") is not None
            ]
            if nominal_margins:
                min_margin = min(nominal_margins)
                mean_margin = sum(nominal_margins) / len(nominal_margins)
                margin_fraction = min_margin / max(1.0, abs(mean_margin))
                if margin_fraction < robust_margin_fraction:
                    label = "conditional winner"
                    reasons.append("margin over nominal baseline is reproducible but not robust")
            if label == "robust winner":
                reasons.append("winner is stable across seeds and mild perturbations")

    return {
        "label": label,
        "reasons": reasons,
        "winner_family_agreement_fraction": round(winner_agreement, 6),
        "max_feasible_fraction_gap": round(feasible_gap, 6),
        "winner_changed_scenarios": changed_scenarios,
        "sensitivity_available": sensitivity_available,
        "catalog_balance_pass": bool(catalog_coverage_summary.get("catalog_balance_pass")),
        "feasible_representation_pass": bool(catalog_coverage_summary.get("feasible_representation_pass")),
        "regime_label": regime_label,
    }


def _regime_summary(global_leaderboard: list[dict[str, Any]], scoring: dict[str, Any]) -> dict[str, Any]:
    target = float(scoring["primary_objective"]["throughput_target_fruit_per_s"])
    regime_cfg = scoring.get("regime_analysis", {})
    contested_fraction = float(regime_cfg.get("contested_attainment_fraction", 0.75))
    near_target_fraction = float(regime_cfg.get("near_target_attainment_fraction", 0.9))
    if not global_leaderboard or target <= 0.0:
        return {
            "target_fruit_per_s": target,
            "winner_attainment_fraction": None,
            "best_attainment_fraction": None,
            "top10_attainment_fraction_mean": None,
            "regime_label": "unknown",
        }
    winner_attainment = float(global_leaderboard[0]["metrics"]["throughput"]) / target
    top_attainments = [
        float(row["metrics"]["throughput"]) / target
        for row in global_leaderboard[:10]
    ]
    best_attainment = max(top_attainments)
    mean_attainment = sum(top_attainments) / len(top_attainments)
    if mean_attainment >= near_target_fraction:
        regime_label = "near_target_ranking"
    elif mean_attainment >= contested_fraction:
        regime_label = "contested_but_subtarget"
    else:
        regime_label = "infeasible_regime_ranking"
    return {
        "target_fruit_per_s": round(target, 6),
        "winner_attainment_fraction": round(winner_attainment, 6),
        "best_attainment_fraction": round(best_attainment, 6),
        "top10_attainment_fraction_mean": round(mean_attainment, 6),
        "regime_label": regime_label,
    }


def _flow_realism_summary(global_leaderboard: list[dict[str, Any]]) -> dict[str, Any]:
    if not global_leaderboard:
        return {
            "winner_burst_arrival_fraction": None,
            "winner_place_congestion_delay_s": None,
            "winner_retry_event_fraction": None,
            "winner_skipped_task_fraction": None,
            "top10_place_congestion_delay_s_mean": None,
            "top10_retry_event_fraction_mean": None,
            "top10_skipped_task_fraction_mean": None,
        }
    winner_metrics = global_leaderboard[0]["metrics"]
    top_rows = global_leaderboard[:10]
    return {
        "winner_burst_arrival_fraction": round(float(winner_metrics.get("burst_arrival_fraction", 0.0)), 6),
        "winner_place_congestion_delay_s": round(float(winner_metrics.get("place_congestion_delay_s", 0.0)), 6),
        "winner_retry_event_fraction": round(float(winner_metrics.get("retry_event_fraction", 0.0)), 6),
        "winner_skipped_task_fraction": round(float(winner_metrics.get("skipped_task_fraction", 0.0)), 6),
        "top10_place_congestion_delay_s_mean": round(
            sum(float(row["metrics"].get("place_congestion_delay_s", 0.0)) for row in top_rows) / len(top_rows),
            6,
        ),
        "top10_retry_event_fraction_mean": round(
            sum(float(row["metrics"].get("retry_event_fraction", 0.0)) for row in top_rows) / len(top_rows),
            6,
        ),
        "top10_skipped_task_fraction_mean": round(
            sum(float(row["metrics"].get("skipped_task_fraction", 0.0)) for row in top_rows) / len(top_rows),
            6,
        ),
    }


def _contested_regime_summary(sensitivity_summary: dict[str, Any]) -> dict[str, Any]:
    scenario = next(
        (item for item in sensitivity_summary.get("scenarios", []) if item.get("name") == "observed_contested_regime"),
        None,
    )
    if not scenario:
        return {
            "available": False,
            "dominant_winner_family": None,
            "derived_target_fruit_per_s": None,
            "regime_label": None,
            "score_margin_vs_nominal_baseline_mean": None,
        }
    return {
        "available": True,
        "dominant_winner_family": scenario.get("dominant_winner_family"),
        "derived_target_fruit_per_s": scenario.get("derived_target_fruit_per_s"),
        "regime_label": scenario.get("regime_label"),
        "score_margin_vs_nominal_baseline_mean": scenario.get("score_margin_vs_nominal_baseline_mean"),
    }


def _coordination_summary(global_leaderboard: list[dict[str, Any]]) -> dict[str, Any]:
    if not global_leaderboard:
        return {
            "winner_reservation_delay_s": None,
            "winner_shared_zone_delay_s": None,
            "winner_corridor_delay_s": None,
            "winner_shared_zone_conflicts": None,
            "winner_corridor_conflicts": None,
            "winner_pick_zone_conflicts": None,
            "winner_place_zone_conflicts": None,
            "winner_blocked_release_events": None,
            "winner_shared_zone_occupied_fraction": None,
            "winner_corridor_occupied_fraction": None,
            "winner_scene_conditioned_conflicts": None,
            "winner_scene_detour_reservations": None,
            "top10_reservation_delay_s_mean": None,
            "top10_corridor_conflicts_mean": None,
            "top10_scene_conditioned_conflicts_mean": None,
        }
    winner = global_leaderboard[0]["metrics"]
    top_rows = global_leaderboard[:10]
    return {
        "winner_reservation_delay_s": round(float(winner.get("reservation_delay_s", 0.0)), 6),
        "winner_shared_zone_delay_s": round(float(winner.get("shared_zone_delay_s", 0.0)), 6),
        "winner_corridor_delay_s": round(float(winner.get("corridor_delay_s", 0.0)), 6),
        "winner_shared_zone_conflicts": int(winner.get("shared_zone_conflicts", 0)),
        "winner_corridor_conflicts": int(winner.get("corridor_conflicts", 0)),
        "winner_pick_zone_conflicts": int(winner.get("pick_zone_conflicts", 0)),
        "winner_place_zone_conflicts": int(winner.get("place_zone_conflicts", 0)),
        "winner_blocked_release_events": int(winner.get("blocked_release_events", 0)),
        "winner_shared_zone_occupied_fraction": round(float(winner.get("shared_zone_occupied_fraction", 0.0)), 6),
        "winner_corridor_occupied_fraction": round(float(winner.get("corridor_occupied_fraction", 0.0)), 6),
        "winner_scene_conditioned_conflicts": int(winner.get("coordination_scene_conditioned_conflicts", 0)),
        "winner_scene_detour_reservations": int(winner.get("coordination_scene_detour_reservations", 0)),
        "top10_reservation_delay_s_mean": round(
            sum(float(row["metrics"].get("reservation_delay_s", 0.0)) for row in top_rows) / len(top_rows),
            6,
        ),
        "top10_corridor_conflicts_mean": round(
            sum(float(row["metrics"].get("corridor_conflicts", 0.0)) for row in top_rows) / len(top_rows),
            6,
        ),
        "top10_scene_conditioned_conflicts_mean": round(
            sum(float(row["metrics"].get("coordination_scene_conditioned_conflicts", 0.0)) for row in top_rows)
            / len(top_rows),
            6,
        ),
    }


def _motion_archetype_summary(global_leaderboard: list[dict[str, Any]]) -> dict[str, Any]:
    if not global_leaderboard:
        return {
            "selected_frequency_by_family": {},
            "non_direct_selection_rate_mean_per_family": {},
            "winner_selected_archetype": None,
        }
    counts_by_family: dict[str, dict[str, int]] = {}
    non_direct_rates: dict[str, list[float]] = {}
    for row in global_leaderboard:
        family = row["candidate"]["family"]
        metrics = row["metrics"]
        family_counts = counts_by_family.setdefault(family, {})
        for archetype, count in metrics.get("motion_archetype_selection_counts", {}).items():
            family_counts[archetype] = family_counts.get(archetype, 0) + int(count)
        non_direct_rates.setdefault(family, []).append(float(metrics.get("motion_non_direct_selection_rate", 0.0)))
    selected_frequency_by_family: dict[str, dict[str, float]] = {}
    for family, counts in counts_by_family.items():
        total = sum(counts.values())
        selected_frequency_by_family[family] = {
            archetype: round(count / max(1, total), 6)
            for archetype, count in sorted(counts.items())
        }
    return {
        "selected_frequency_by_family": selected_frequency_by_family,
        "non_direct_selection_rate_mean_per_family": _mean_map(non_direct_rates),
        "winner_selected_archetype": str(global_leaderboard[0]["metrics"].get("motion_selected_archetype", "direct_corridor")),
    }


def _evaluation_mode_summary(global_leaderboard: list[dict[str, Any]]) -> dict[str, Any]:
    if not global_leaderboard:
        return {
            "winner_evaluation_mode": None,
            "native_mode_fraction_top10": None,
            "native_mode_count_top10": 0,
        }
    top_rows = global_leaderboard[:10]
    native_count = sum(1 for row in top_rows if str(row["metrics"].get("evaluation_mode", "")) == "native_mode")
    return {
        "winner_evaluation_mode": str(global_leaderboard[0]["metrics"].get("evaluation_mode", "proxy_mode")),
        "native_mode_fraction_top10": round(native_count / len(top_rows), 6),
        "native_mode_count_top10": native_count,
    }


def _scene_coverage_summary(global_leaderboard: list[dict[str, Any]], task_model: dict[str, Any]) -> dict[str, Any]:
    scene_cfg = task_model.get("scene_realism", {})
    if not global_leaderboard:
        return {
            "scene_realism_enabled": bool(scene_cfg.get("enabled", False)),
            "configured_scene_variant_count": int(scene_cfg.get("scene_variant_count", 0)),
            "configured_scene_presets": list(scene_cfg.get("benchmark_scene_presets", [])),
            "max_tasks_per_scene": int(scene_cfg.get("max_tasks_per_scene", 0)),
            "generalized_geometry_configured": bool(scene_cfg.get("generalized_geometry_active", False)),
            "winner_scene_count": 0,
            "winner_coordination_scene_count": 0,
            "winner_generalized_scene_task_fraction": 0.0,
            "winner_scene_detour_task_fraction": 0.0,
            "winner_scene_obstacle_pressure_mean": 0.0,
            "winner_refinement_task_fraction": 0.0,
            "winner_refinement_selected_tier": "topology_only",
            "top10_scene_count_mean": 0.0,
            "top10_coordination_scene_count_mean": 0.0,
            "top10_generalized_scene_task_fraction_mean": 0.0,
            "top10_scene_detour_task_fraction_mean": 0.0,
            "top10_scene_obstacle_pressure_mean": 0.0,
            "top10_refinement_task_fraction_mean": 0.0,
        }
    top_rows = global_leaderboard[:10]
    scene_counts = [int(row["metrics"].get("trajectory_planned_scene_count", 0)) for row in top_rows]
    coordination_scene_counts = [int(row["metrics"].get("coordination_evaluated_scene_count", 0)) for row in top_rows]
    detour_task_fractions = [
        float(row["metrics"].get("trajectory_scene_detour_task_count", 0))
        / max(1, int(row["metrics"].get("trajectory_planned_task_count", 0)))
        for row in top_rows
    ]
    refinement_task_fractions = [
        float(row["metrics"].get("trajectory_refinement_task_count", 0))
        / max(1, int(row["metrics"].get("trajectory_planned_task_count", 0)))
        for row in top_rows
    ]
    generalized_task_fractions = [
        float(row["metrics"].get("trajectory_scene_generalized_geometry_task_count", 0))
        / max(1, int(row["metrics"].get("trajectory_planned_task_count", 0)))
        for row in top_rows
    ]
    obstacle_pressures = [float(row["metrics"].get("trajectory_scene_obstacle_pressure_mean", 0.0)) for row in top_rows]
    winner_metrics = global_leaderboard[0]["metrics"]
    return {
        "scene_realism_enabled": bool(scene_cfg.get("enabled", False)),
        "configured_scene_variant_count": int(scene_cfg.get("scene_variant_count", 0)),
        "configured_scene_presets": [str(item) for item in scene_cfg.get("benchmark_scene_presets", [])],
        "max_tasks_per_scene": int(scene_cfg.get("max_tasks_per_scene", 0)),
        "generalized_geometry_configured": bool(scene_cfg.get("generalized_geometry_active", False)),
        "winner_scene_count": int(winner_metrics.get("trajectory_planned_scene_count", 0)),
        "winner_coordination_scene_count": int(winner_metrics.get("coordination_evaluated_scene_count", 0)),
        "winner_generalized_scene_task_fraction": round(
            float(winner_metrics.get("trajectory_scene_generalized_geometry_task_count", 0))
            / max(1, int(winner_metrics.get("trajectory_planned_task_count", 0))),
            6,
        ),
        "winner_scene_detour_task_fraction": round(
            float(winner_metrics.get("trajectory_scene_detour_task_count", 0))
            / max(1, int(winner_metrics.get("trajectory_planned_task_count", 0))),
            6,
        ),
        "winner_scene_obstacle_pressure_mean": round(
            float(winner_metrics.get("trajectory_scene_obstacle_pressure_mean", 0.0)),
            6,
        ),
        "winner_refinement_task_fraction": round(
            float(winner_metrics.get("trajectory_refinement_task_count", 0))
            / max(1, int(winner_metrics.get("trajectory_planned_task_count", 0))),
            6,
        ),
        "winner_refinement_selected_tier": str(
            winner_metrics.get("trajectory_refinement_selected_tier", "topology_only")
        ),
        "top10_scene_count_mean": round(sum(scene_counts) / len(scene_counts), 6),
        "top10_coordination_scene_count_mean": round(sum(coordination_scene_counts) / len(coordination_scene_counts), 6),
        "top10_generalized_scene_task_fraction_mean": round(sum(generalized_task_fractions) / len(generalized_task_fractions), 6),
        "top10_scene_detour_task_fraction_mean": round(sum(detour_task_fractions) / len(detour_task_fractions), 6),
        "top10_scene_obstacle_pressure_mean": round(sum(obstacle_pressures) / len(obstacle_pressures), 6),
        "top10_refinement_task_fraction_mean": round(sum(refinement_task_fractions) / len(refinement_task_fractions), 6),
    }


def _execution_uncertainty_summary(
    global_leaderboard: list[dict[str, Any]],
    task_model: dict[str, Any],
) -> dict[str, Any]:
    uncertainty_cfg = task_model.get("execution_uncertainty", {})
    if not global_leaderboard:
        return {
            "execution_uncertainty_enabled": bool(uncertainty_cfg.get("enabled", False)),
            "winner_execution_perturbed_task_fraction": 0.0,
            "winner_execution_recovery_event_fraction": 0.0,
            "winner_execution_replan_event_fraction": 0.0,
            "winner_execution_failure_event_fraction": 0.0,
            "winner_replanning_optimization_event_fraction": 0.0,
            "winner_replanning_optimization_selected_tier": "none",
            "winner_execution_state_error_mean_m": 0.0,
            "winner_execution_latency_mean_s": 0.0,
            "top10_execution_perturbed_task_fraction_mean": 0.0,
            "top10_execution_recovery_event_fraction_mean": 0.0,
            "top10_execution_replan_event_fraction_mean": 0.0,
            "top10_execution_failure_event_fraction_mean": 0.0,
            "top10_replanning_optimization_event_fraction_mean": 0.0,
        }
    top_rows = global_leaderboard[:10]
    winner_metrics = global_leaderboard[0]["metrics"]
    return {
        "execution_uncertainty_enabled": bool(uncertainty_cfg.get("enabled", False)),
        "winner_execution_perturbed_task_fraction": round(
            float(winner_metrics.get("coordination_execution_perturbed_task_fraction", 0.0)),
            6,
        ),
        "winner_execution_recovery_event_fraction": round(
            float(winner_metrics.get("coordination_execution_recovery_event_fraction", 0.0)),
            6,
        ),
        "winner_execution_replan_event_fraction": round(
            float(winner_metrics.get("coordination_execution_replan_event_fraction", 0.0)),
            6,
        ),
        "winner_execution_failure_event_fraction": round(
            float(winner_metrics.get("coordination_execution_failure_event_fraction", 0.0)),
            6,
        ),
        "winner_replanning_optimization_event_fraction": round(
            float(winner_metrics.get("coordination_replanning_optimization_event_fraction", 0.0)),
            6,
        ),
        "winner_replanning_optimization_selected_tier": str(
            winner_metrics.get("coordination_replanning_optimization_selected_tier", "none")
        ),
        "winner_execution_state_error_mean_m": round(
            float(winner_metrics.get("coordination_execution_state_error_mean_m", 0.0)),
            6,
        ),
        "winner_execution_latency_mean_s": round(
            float(winner_metrics.get("coordination_execution_latency_mean_s", 0.0)),
            6,
        ),
        "top10_execution_perturbed_task_fraction_mean": round(
            sum(float(row["metrics"].get("coordination_execution_perturbed_task_fraction", 0.0)) for row in top_rows)
            / len(top_rows),
            6,
        ),
        "top10_execution_recovery_event_fraction_mean": round(
            sum(float(row["metrics"].get("coordination_execution_recovery_event_fraction", 0.0)) for row in top_rows)
            / len(top_rows),
            6,
        ),
        "top10_execution_replan_event_fraction_mean": round(
            sum(float(row["metrics"].get("coordination_execution_replan_event_fraction", 0.0)) for row in top_rows)
            / len(top_rows),
            6,
        ),
        "top10_execution_failure_event_fraction_mean": round(
            sum(float(row["metrics"].get("coordination_execution_failure_event_fraction", 0.0)) for row in top_rows)
            / len(top_rows),
            6,
        ),
        "top10_replanning_optimization_event_fraction_mean": round(
            sum(float(row["metrics"].get("coordination_replanning_optimization_event_fraction", 0.0)) for row in top_rows)
            / len(top_rows),
            6,
        ),
    }


def _simulation_bridge_summary(
    *,
    global_leaderboard: list[dict[str, Any]],
    task_model: dict[str, Any],
    production_benchmark_summary: dict[str, Any],
) -> dict[str, Any]:
    bridge_cfg = task_model.get("simulation_bridge", {})
    native_feasibility_cfg = task_model.get("native_feasibility", {})
    planner_cfg = task_model.get("native_motion_planner", {})
    replanning_cfg = task_model.get("replanning_optimization", {})
    scene_cfg = task_model.get("scene_realism", {})
    top_rows = global_leaderboard[:10]
    generalized_scene_geometry_observed = any(
        int(row["metrics"].get("trajectory_scene_generalized_geometry_task_count", 0)) > 0
        for row in top_rows
    )
    replanning_optimization_observed = any(
        int(row["metrics"].get("coordination_replanning_optimization_events", 0)) > 0
        for row in top_rows
    )
    effective_reasons = _effective_bridge_blockers(
        task_model=task_model,
        observed_generalized_scene_geometry=generalized_scene_geometry_observed,
        observed_replanning_optimization=replanning_optimization_observed,
    )
    if not top_rows:
        return {
            "mode_label": str(bridge_cfg.get("mode_label", "benchmark_native")),
            "scene_fidelity_level": str(bridge_cfg.get("scene_fidelity_level", "unknown")),
            "task_batch_size": int(native_feasibility_cfg.get("max_tasks", 0)),
            "occupancy_precision_mode": str(bridge_cfg.get("occupancy_precision_mode", "unknown")),
            "planner_iteration_cap": int(planner_cfg.get("iteration_cap", 0)),
            "obstacle_aware_planning_active": bool(bridge_cfg.get("obstacle_aware_planning_active", False)),
            "execution_uncertainty_active": bool(task_model.get("execution_uncertainty", {}).get("enabled", False)),
            "generalized_scene_geometry_active": bool(scene_cfg.get("generalized_geometry_active", False)),
            "replanning_optimization_active": bool(replanning_cfg.get("enabled", False)),
            "full_simulation_ready": False,
            "not_full_simulation_reasons": effective_reasons,
            "candidate_runtime_per_task_s_top10_mean": 0.0,
            "candidate_runtime_per_scene_s_top10_mean": 0.0,
            "native_mode_fraction_top10": 0.0,
            "benchmark_runtime_s": round(float(production_benchmark_summary.get("benchmark_runtime_s", 0.0)), 6),
        }
    per_task = [float(row["metrics"].get("candidate_runtime_per_task_s", 0.0)) for row in top_rows]
    per_scene = [
        float(row["metrics"].get("candidate_runtime_s", 0.0))
        / max(1, int(row["metrics"].get("coordination_evaluated_scene_count", 0)))
        for row in top_rows
    ]
    native_mode_fraction = sum(
        1 for row in top_rows if str(row["metrics"].get("evaluation_mode", "")) == "native_mode"
    ) / len(top_rows)
    return {
        "mode_label": str(bridge_cfg.get("mode_label", "benchmark_native")),
        "scene_fidelity_level": str(bridge_cfg.get("scene_fidelity_level", "unknown")),
        "task_batch_size": int(native_feasibility_cfg.get("max_tasks", 0)),
        "occupancy_precision_mode": str(bridge_cfg.get("occupancy_precision_mode", "unknown")),
        "planner_iteration_cap": int(planner_cfg.get("iteration_cap", 0)),
        "obstacle_aware_planning_active": bool(bridge_cfg.get("obstacle_aware_planning_active", False)),
        "execution_uncertainty_active": bool(task_model.get("execution_uncertainty", {}).get("enabled", False)),
        "generalized_scene_geometry_active": bool(scene_cfg.get("generalized_geometry_active", False))
        and generalized_scene_geometry_observed,
        "replanning_optimization_active": bool(replanning_cfg.get("enabled", False))
        and replanning_optimization_observed,
        "full_simulation_ready": bool(
            bool(scene_cfg.get("generalized_geometry_active", False))
            and generalized_scene_geometry_observed
            and bool(replanning_cfg.get("enabled", False))
            and replanning_optimization_observed
            and bool(bridge_cfg.get("obstacle_aware_planning_active", False))
            and bool(task_model.get("execution_uncertainty", {}).get("enabled", False))
            and not effective_reasons
        ),
        "not_full_simulation_reasons": effective_reasons,
        "candidate_runtime_per_task_s_top10_mean": round(sum(per_task) / len(per_task), 6),
        "candidate_runtime_per_scene_s_top10_mean": round(sum(per_scene) / len(per_scene), 6),
        "native_mode_fraction_top10": round(native_mode_fraction, 6),
        "benchmark_runtime_s": round(float(production_benchmark_summary.get("benchmark_runtime_s", 0.0)), 6),
    }


def _effective_bridge_blockers(
    *,
    task_model: dict[str, Any],
    observed_generalized_scene_geometry: bool,
    observed_replanning_optimization: bool,
) -> list[str]:
    bridge_cfg = task_model.get("simulation_bridge", {})
    reasons = [str(item) for item in bridge_cfg.get("not_full_simulation_reasons", [])]
    if bool(task_model.get("scene_realism", {}).get("generalized_geometry_active", False)) and observed_generalized_scene_geometry:
        reasons = [
            reason
            for reason in reasons
            if "scene-mesh collision geometry" not in reason and "scene geometry" not in reason
        ]
    if bool(task_model.get("replanning_optimization", {}).get("enabled", False)) and observed_replanning_optimization:
        reasons = [
            reason
            for reason in reasons
            if "replanning-grade trajectory optimization" not in reason and "replanning" not in reason
        ]
    return reasons


def _production_benchmark_summary(
    *,
    task_model: dict[str, Any],
    scoring: dict[str, Any],
    global_leaderboard: list[dict[str, Any]],
    benchmark_runtime_s: float,
    sensitivity_runtime_s: float,
) -> dict[str, Any]:
    config = task_model.get("production_benchmark", {})
    candidate_budget = float(config.get("candidate_runtime_budget_s", 0.0))
    benchmark_budget = float(config.get("benchmark_runtime_budget_s", 0.0))
    sensitivity_budget = float(config.get("sensitivity_runtime_budget_s", 0.0))
    candidate_runtimes = [
        float(row["metrics"].get("candidate_runtime_s", 0.0))
        for row in global_leaderboard
    ]
    runtime_per_task = [
        float(row["metrics"].get("candidate_runtime_per_task_s", 0.0))
        for row in global_leaderboard
    ]
    planner_iterations = [
        int(row["metrics"].get("trajectory_planner_iteration_count", 0))
        for row in global_leaderboard
    ]
    occupancy_queries = [
        int(row["metrics"].get("coordination_occupancy_query_count", 0))
        for row in global_leaderboard
    ]
    conflict_resolutions = [
        int(row["metrics"].get("coordination_conflict_resolution_count", 0))
        for row in global_leaderboard
    ]
    native_count = sum(1 for row in global_leaderboard if str(row["metrics"].get("evaluation_mode", "")) == "native_mode")
    surrogate_fraction = _surrogate_fraction_summary(scoring)
    omitted_realism_terms: list[str] = []
    if not any(
        int(row["metrics"].get("trajectory_scene_generalized_geometry_task_count", 0)) > 0
        for row in global_leaderboard
    ):
        omitted_realism_terms.append("generalized multi-primitive scene geometry in the authoritative path")
    if not any(
        int(row["metrics"].get("coordination_replanning_optimization_events", 0)) > 0
        for row in global_leaderboard
    ):
        omitted_realism_terms.append("bounded replanning-grade optimization in the authoritative coordination path")
    return {
        "candidate_runtime_budget_s": round(candidate_budget, 6),
        "benchmark_runtime_budget_s": round(benchmark_budget, 6),
        "sensitivity_runtime_budget_s": round(sensitivity_budget, 6),
        "max_candidate_runtime_s": round(max(candidate_runtimes), 6) if candidate_runtimes else 0.0,
        "mean_candidate_runtime_s": round(sum(candidate_runtimes) / len(candidate_runtimes), 6)
        if candidate_runtimes
        else 0.0,
        "mean_candidate_runtime_per_task_s": round(sum(runtime_per_task) / len(runtime_per_task), 6)
        if runtime_per_task
        else 0.0,
        "benchmark_runtime_s": round(benchmark_runtime_s, 6),
        "sensitivity_runtime_s": round(sensitivity_runtime_s, 6),
        "candidate_runtime_budget_pass": bool(candidate_runtimes) and max(candidate_runtimes) <= candidate_budget,
        "benchmark_runtime_budget_pass": benchmark_runtime_s <= benchmark_budget,
        "sensitivity_runtime_budget_pass": sensitivity_runtime_s <= sensitivity_budget,
        "planner_iteration_count_mean": round(sum(planner_iterations) / len(planner_iterations), 6)
        if planner_iterations
        else 0.0,
        "planner_iteration_count_max": max(planner_iterations) if planner_iterations else 0,
        "occupancy_query_count_mean": round(sum(occupancy_queries) / len(occupancy_queries), 6)
        if occupancy_queries
        else 0.0,
        "occupancy_query_count_max": max(occupancy_queries) if occupancy_queries else 0,
        "conflict_resolution_count_mean": round(sum(conflict_resolutions) / len(conflict_resolutions), 6)
        if conflict_resolutions
        else 0.0,
        "conflict_resolution_count_max": max(conflict_resolutions) if conflict_resolutions else 0,
        "native_mode_fraction_all": round(native_count / len(global_leaderboard), 6) if global_leaderboard else 0.0,
        "simplified_surrogate_term_fraction": surrogate_fraction["term_fraction"],
        "simplified_surrogate_weight_fraction": surrogate_fraction["weight_fraction"],
        "remaining_surrogate_terms": surrogate_fraction["remaining_surrogate_terms"],
        "omitted_realism_terms": omitted_realism_terms,
        "runtime_budget_downgrade_applied": False,
        "runtime_budget_downgrade_reason": None,
        "debug_exports_enabled": {
            "trajectory_debug": bool(config.get("export_trajectory_debug", False)),
            "occupancy_conflict_trace": bool(config.get("export_occupancy_conflict_trace", False)),
            "failure_case_replay": bool(config.get("export_failure_case_replay", False)),
        },
    }


def _surrogate_fraction_summary(scoring: dict[str, Any]) -> dict[str, Any]:
    primary = scoring.get("primary_objective", {})
    explicit_terms = {
        "throughput_weight": float(primary.get("throughput_weight", 0.0)),
        "throughput_deficit_weight": float(primary.get("throughput_deficit_weight", 0.0)),
        "capex_weight": float(primary.get("capex_weight", 0.0)),
        "complexity_weight": float(primary.get("complexity_weight", 0.0)),
        "conflict_weight": float(primary.get("conflict_weight", 0.0)),
        "waiting_time_weight": float(primary.get("waiting_time_weight", 0.0)),
        "utilisation_balance_weight": float(primary.get("utilisation_balance_weight", 0.0)),
    }
    surrogate_terms: dict[str, float] = {}
    total_weight = sum(explicit_terms.values())
    total_term_count = len(explicit_terms)
    return {
        "term_fraction": round(len(surrogate_terms) / max(1, total_term_count), 6),
        "weight_fraction": round(sum(surrogate_terms.values()) / max(1e-9, total_weight), 6),
        "remaining_surrogate_terms": sorted(surrogate_terms),
    }


def _write_production_debug_exports(
    *,
    run_root: Path,
    summary_path: Path,
    run_files: list[str],
    seed_results: list[dict[str, Any]],
    global_leaderboard: list[dict[str, Any]],
    task_model: dict[str, Any],
) -> dict[str, str]:
    config = task_model.get("production_benchmark", {})
    debug_dir = run_root / "debug"
    debug_dir.mkdir(parents=True, exist_ok=True)
    artifacts: dict[str, str] = {}
    winner = global_leaderboard[0] if global_leaderboard else None

    if winner is not None:
        manifest = {
            "candidate_id": winner["candidate"]["candidate_id"],
            "genotype_id": winner["candidate"].get("genotype_id"),
            "seed": int(winner["candidate"]["seed"]),
            "evaluation_mode": winner["metrics"].get("evaluation_mode"),
            "summary_path": str(summary_path),
            "seed_run_path": next(
                (path for path in run_files if f"seed_{int(winner['candidate']['seed'])}" in str(path)),
                None,
            ),
        }
        manifest_path = debug_dir / "winner_replay_manifest.json"
        save_json(manifest_path, manifest)
        artifacts["winner_replay_manifest"] = str(manifest_path)

        if bool(config.get("export_trajectory_debug", False)):
            trajectory_payload = _winner_trajectory_debug_payload(
                winner["candidate"],
                task_model,
                max_tasks=int(config.get("debug_max_serialized_tasks", 4)),
            )
            trajectory_path = debug_dir / "winner_trajectory_replay.json"
            save_json(trajectory_path, trajectory_payload)
            artifacts["winner_trajectory_replay"] = str(trajectory_path)
            execution_payload = _winner_execution_replay_payload(
                winner["candidate"],
                task_model,
                seed=int(winner["candidate"]["seed"]),
                max_tasks=int(config.get("debug_max_serialized_tasks", 4)),
            )
            execution_path = debug_dir / "winner_execution_replay.json"
            save_json(execution_path, execution_payload)
            artifacts["winner_execution_replay"] = str(execution_path)
            refinement_payload = _refinement_case_replay_payload(
                global_leaderboard=global_leaderboard,
                task_model=task_model,
                max_tasks=int(config.get("debug_max_serialized_tasks", 4)),
            )
            if refinement_payload is not None:
                refinement_path = debug_dir / "refinement_case_replay.json"
                save_json(refinement_path, refinement_payload)
                artifacts["refinement_case_replay"] = str(refinement_path)
            execution_failure_payload = _execution_failure_replay_payload(
                global_leaderboard=global_leaderboard,
                task_model=task_model,
                max_tasks=int(config.get("debug_max_serialized_tasks", 4)),
            )
            execution_failure_path = debug_dir / "execution_failure_replay.json"
            save_json(
                execution_failure_path,
                execution_failure_payload or {"available": False, "task_count": 0, "tasks": []},
            )
            artifacts["execution_failure_replay"] = str(execution_failure_path)
            optimization_replay_payload = _optimization_replan_replay_payload(
                global_leaderboard=global_leaderboard,
                task_model=task_model,
                seed=int(winner["candidate"]["seed"]),
                max_tasks=int(config.get("debug_max_serialized_tasks", 4)),
            )
            if optimization_replay_payload is not None:
                optimization_replay_path = debug_dir / "optimization_replan_replay.json"
                save_json(optimization_replay_path, optimization_replay_payload)
                artifacts["optimization_replan_replay"] = str(optimization_replay_path)

        if bool(config.get("export_occupancy_conflict_trace", False)):
            trace_payload = _winner_occupancy_trace_payload(
                winner["candidate"],
                task_model,
                seed=int(winner["candidate"]["seed"]),
                max_conflicts=int(config.get("debug_max_conflicts", 24)),
            )
            trace_path = debug_dir / "winner_occupancy_conflict_trace.json"
            save_json(trace_path, trace_payload)
            artifacts["winner_occupancy_conflict_trace"] = str(trace_path)

    if bool(config.get("export_failure_case_replay", False)):
        failure_payload = _failure_case_replay_payload(
            seed_results=seed_results,
            task_model=task_model,
            max_tasks=int(config.get("debug_max_serialized_tasks", 4)),
        )
        if failure_payload is not None:
            failure_path = debug_dir / "failure_case_replay.json"
            save_json(failure_path, failure_payload)
            artifacts["failure_case_replay"] = str(failure_path)

    return artifacts


def _winner_trajectory_debug_payload(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    *,
    max_tasks: int,
) -> dict[str, Any]:
    payload = {
        "candidate_id": candidate["candidate_id"],
        "genotype_id": candidate.get("genotype_id"),
        "family": candidate["family"],
        "planner_mode": "unavailable",
        "task_count": 0,
        "tasks": [],
    }
    if not isinstance(candidate.get("machine_genotype"), dict):
        return payload
    try:
        runtime = instantiate_candidate_machine_runtime(candidate)
    except ValueError:
        return payload
    tasks = list(sample_feasibility_tasks(task_model, runtime.workspace))[:max_tasks]
    payload["task_count"] = len(tasks)
    serialized_tasks: list[dict[str, Any]] = []
    for task in tasks:
        bundle = plan_machine_task_trajectory(runtime, task, task_model)
        serialized_tasks.append(
            {
                "task": _serialize_task_instance(task),
                "planner_mode": bundle.planner_mode,
                "candidate_count": len(bundle.candidates),
                "selected_plan": _serialize_selected_plan(bundle.selected),
            }
        )
        payload["planner_mode"] = bundle.planner_mode
    payload["tasks"] = serialized_tasks
    return payload


def _winner_execution_replay_payload(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    *,
    seed: int,
    max_tasks: int,
) -> dict[str, Any]:
    reach = precheck_reachability(candidate, task_model)
    traj = estimate_trajectory(candidate, task_model, reach)
    coord = run_coordination_sim(candidate, task_model, traj, seed)
    return {
        "candidate_id": candidate["candidate_id"],
        "genotype_id": candidate.get("genotype_id"),
        "family": candidate["family"],
        "seed": int(seed),
        "evaluation_mode": coord.evaluation_mode,
        "task_count": min(max_tasks, len(coord.execution_trace)),
        "tasks": list(coord.execution_trace[:max_tasks]),
    }


def _refinement_case_replay_payload(
    *,
    global_leaderboard: list[dict[str, Any]],
    task_model: dict[str, Any],
    max_tasks: int,
) -> dict[str, Any] | None:
    for row in global_leaderboard:
        candidate = row["candidate"]
        if int(row["metrics"].get("trajectory_refinement_task_count", 0)) <= 0:
            continue
        if not isinstance(candidate.get("machine_genotype"), dict):
            continue
        try:
            runtime = instantiate_candidate_machine_runtime(candidate)
        except ValueError:
            continue
        tasks = list(sample_feasibility_tasks(task_model, runtime.workspace))
        refined_tasks: list[dict[str, Any]] = []
        for task in tasks:
            bundle = plan_machine_task_trajectory(runtime, task, task_model)
            selected_plan = bundle.selected
            if selected_plan is None or int(getattr(selected_plan, "refinement_iteration", 0)) <= 0:
                continue
            refined_tasks.append(
                {
                    "task": _serialize_task_instance(task),
                    "planner_mode": bundle.planner_mode,
                    "candidate_count": len(bundle.candidates),
                    "selected_plan": _serialize_selected_plan(selected_plan),
                }
            )
            if len(refined_tasks) >= max_tasks:
                break
        if refined_tasks:
            return {
                "candidate_id": candidate["candidate_id"],
                "genotype_id": candidate.get("genotype_id"),
                "family": candidate["family"],
                "task_count": len(refined_tasks),
                "tasks": refined_tasks,
            }
    return None


def _optimization_replan_replay_payload(
    *,
    global_leaderboard: list[dict[str, Any]],
    task_model: dict[str, Any],
    seed: int,
    max_tasks: int,
) -> dict[str, Any] | None:
    for row in global_leaderboard:
        if int(row["metrics"].get("coordination_replanning_optimization_events", 0)) <= 0:
            continue
        candidate = row["candidate"]
        reach = precheck_reachability(candidate, task_model)
        traj = estimate_trajectory(candidate, task_model, reach)
        coord = run_coordination_sim(candidate, task_model, traj, seed)
        tasks = [
            trace
            for trace in coord.execution_trace
            if str(trace.get("executed_plan", {}).get("optimization_tier", "none")) != "none"
        ]
        if tasks:
            return {
                "candidate_id": candidate["candidate_id"],
                "genotype_id": candidate.get("genotype_id"),
                "family": candidate["family"],
                "seed": int(seed),
                "task_count": min(max_tasks, len(tasks)),
                "tasks": list(tasks[:max_tasks]),
            }
    return None


def _winner_occupancy_trace_payload(
    candidate: dict[str, Any],
    task_model: dict[str, Any],
    *,
    seed: int,
    max_conflicts: int,
) -> dict[str, Any]:
    reach = precheck_reachability(candidate, task_model)
    traj = estimate_trajectory(candidate, task_model, reach)
    coord = run_coordination_sim(candidate, task_model, traj, seed)
    return {
        "candidate_id": candidate["candidate_id"],
        "genotype_id": candidate.get("genotype_id"),
        "seed": seed,
        "evaluation_mode": coord.evaluation_mode,
        "evaluated_task_count": coord.evaluated_task_count,
        "occupancy_query_count": coord.occupancy_query_count,
        "conflict_resolution_count": coord.conflict_resolution_count,
        "conflict_trace_event_count": len(coord.occupancy_conflict_trace),
        "conflicts": list(coord.occupancy_conflict_trace[:max_conflicts]),
    }


def _failure_case_replay_payload(
    *,
    seed_results: list[dict[str, Any]],
    task_model: dict[str, Any],
    max_tasks: int,
) -> dict[str, Any] | None:
    for result in seed_results:
        candidates_by_id = {
            str(candidate["candidate_id"]): candidate
            for candidate in result.get("generated_candidates", [])
        }
        for rejected in result.get("rejected_candidates", []):
            candidate = candidates_by_id.get(str(rejected["candidate_id"]))
            if candidate is None:
                continue
            payload = {
                "seed": int(result["seed"]),
                "candidate_id": candidate["candidate_id"],
                "genotype_id": candidate.get("genotype_id"),
                "family": candidate["family"],
                "rejection_reason": rejected.get("rejection_reason"),
                "reachability_stage": rejected.get("reachability_stage"),
                "dynamic_infeasible_reason": rejected.get("dynamic_infeasible_reason"),
            }
            if not isinstance(candidate.get("machine_genotype"), dict):
                return payload
            try:
                runtime = instantiate_candidate_machine_runtime(candidate)
            except ValueError:
                return payload
            tasks = list(sample_feasibility_tasks(task_model, runtime.workspace))[:max_tasks]
            payload["tasks"] = [_serialize_task_instance(task) for task in tasks]
            payload["reachability"] = _serialize_reachability(precheck_reachability(candidate, task_model))
            trajectory_debug: list[dict[str, Any]] = []
            for task in tasks:
                bundle = plan_machine_task_trajectory(runtime, task, task_model)
                trajectory_debug.append(
                    {
                        "task_id": task.task_id,
                        "candidate_count": len(bundle.candidates),
                        "selected_plan": _serialize_selected_plan(bundle.selected),
                    }
                )
            payload["trajectory_debug"] = trajectory_debug
            return payload
    return None


def _execution_failure_replay_payload(
    *,
    global_leaderboard: list[dict[str, Any]],
    task_model: dict[str, Any],
    max_tasks: int,
) -> dict[str, Any] | None:
    for row in global_leaderboard:
        if int(row["metrics"].get("coordination_execution_failure_events", 0)) <= 0:
            continue
        candidate = row["candidate"]
        seed = int(candidate["seed"])
        reach = precheck_reachability(candidate, task_model)
        traj = estimate_trajectory(candidate, task_model, reach)
        coord = run_coordination_sim(candidate, task_model, traj, seed)
        failed = [event for event in coord.execution_trace if bool(event.get("execution", {}).get("failure_event", False))]
        if not failed:
            continue
        return {
            "candidate_id": candidate["candidate_id"],
            "genotype_id": candidate.get("genotype_id"),
            "family": candidate["family"],
            "seed": seed,
            "task_count": min(max_tasks, len(failed)),
            "tasks": failed[:max_tasks],
        }
    return None


def _serialize_task_instance(task: Any) -> dict[str, Any]:
    return {
        "task_id": str(task.task_id),
        "scene_id": str(getattr(task, "scene_id", "scene_base")),
        "pick_point": [round(float(value), 6) for value in task.pick_point],
        "place_point": [round(float(value), 6) for value in task.place_point],
        "object_diameter_m": round(float(task.object_diameter_m), 6),
        "object_mass_kg": round(float(task.object_mass_kg), 6),
        "scene_obstacles": list(getattr(task, "scene_obstacles", ())),
    }


def _serialize_selected_plan(plan: Any | None) -> dict[str, Any] | None:
    if plan is None:
        return None
    return {
        "feasible": bool(plan.feasible),
        "task_id": str(plan.task_id),
        "archetype": str(plan.archetype),
        "planner_mode": str(plan.planner_mode),
        "total_time_s": round(float(plan.total_time_s), 6),
        "path_length_m": round(float(plan.path_length_m), 6),
        "energy_proxy": round(float(plan.energy_proxy), 6),
        "clearance_margin": round(float(plan.clearance_margin), 6),
        "scene_obstacle_count": int(getattr(plan, "scene_obstacle_count", 0)),
        "scene_direct_path_blocked": bool(getattr(plan, "scene_direct_path_blocked", False)),
        "scene_detour_required": bool(getattr(plan, "scene_detour_required", False)),
        "scene_obstacle_pressure": round(float(getattr(plan, "scene_obstacle_pressure", 0.0)), 6),
        "constraining_geometry_id": str(getattr(plan, "constraining_geometry_id", "")),
        "constraining_geometry_type": str(getattr(plan, "constraining_geometry_type", "")),
        "refinement_tier": str(getattr(plan, "refinement_tier", "topology_only")),
        "refined_from_archetype": str(getattr(plan, "refined_from_archetype", getattr(plan, "archetype", ""))),
        "refinement_iteration": int(getattr(plan, "refinement_iteration", 0)),
        "optimization_tier": str(getattr(plan, "optimization_tier", "none")),
        "optimized_from_archetype": str(getattr(plan, "optimized_from_archetype", getattr(plan, "archetype", ""))),
        "optimization_iteration": int(getattr(plan, "optimization_iteration", 0)),
        "optimization_trigger": str(getattr(plan, "optimization_trigger", "none")),
        "shared_volume_exposure": round(float(plan.shared_volume_exposure), 6),
        "local_zone_exposure": round(float(plan.local_zone_exposure), 6),
        "segments": [
            {
                "segment_id": str(segment.segment_id),
                "archetype": str(segment.archetype),
                "start_time_s": round(float(segment.start_time_s), 6),
                "end_time_s": round(float(segment.end_time_s), 6),
                "waypoints": [
                    [round(float(value), 6) for value in waypoint]
                    for waypoint in segment.waypoints
                ],
            }
            for segment in getattr(plan, "segments", ())
        ],
    }


def _serialize_reachability(reachability: Any) -> dict[str, Any]:
    return {
        "feasible": bool(reachability.feasible),
        "reason": str(reachability.reason),
        "evaluation_stage": str(reachability.evaluation_stage),
        "model_kind": str(reachability.model_kind),
        "envelope_score": round(float(reachability.envelope_score), 6),
        "source_access_ratio": round(float(reachability.source_access_ratio), 6),
        "destination_access_ratio": round(float(reachability.destination_access_ratio), 6),
        "corridor_overlap_ratio": round(float(reachability.corridor_overlap_ratio), 6),
        "packaging_loss_ratio": round(float(reachability.packaging_loss_ratio), 6),
    }


def _architecture_summary(global_leaderboard: list[dict[str, Any]]) -> dict[str, Any]:
    if not global_leaderboard:
        return {
            "winner_genotype_id": None,
            "winner_architecture_complexity_score": None,
            "winner_architecture_footprint_m3": None,
            "winner_architecture_robustness_margin_min": None,
            "winner_architecture_pareto_score": None,
            "top10_architecture_complexity_score_mean": None,
            "top10_architecture_footprint_m3_mean": None,
            "top10_architecture_robustness_margin_min_mean": None,
        }
    winner = global_leaderboard[0]
    winner_metrics = winner["metrics"]
    top_rows = global_leaderboard[:10]
    return {
        "winner_genotype_id": winner["candidate"].get("genotype_id"),
        "winner_architecture_complexity_score": winner_metrics.get("architecture_complexity_score"),
        "winner_architecture_footprint_m3": winner_metrics.get("architecture_footprint_m3"),
        "winner_architecture_robustness_margin_min": winner_metrics.get("architecture_robustness_margin_min"),
        "winner_architecture_pareto_score": winner_metrics.get("architecture_pareto_score"),
        "top10_architecture_complexity_score_mean": round(
            sum(float(row["metrics"].get("architecture_complexity_score", 0.0)) for row in top_rows) / len(top_rows),
            6,
        ),
        "top10_architecture_footprint_m3_mean": round(
            sum(float(row["metrics"].get("architecture_footprint_m3", 0.0)) for row in top_rows) / len(top_rows),
            6,
        ),
        "top10_architecture_robustness_margin_min_mean": round(
            sum(float(row["metrics"].get("architecture_robustness_margin_min", 0.0)) for row in top_rows) / len(top_rows),
            6,
        ),
    }


def _deployment_realism_summary(global_leaderboard: list[dict[str, Any]]) -> dict[str, Any]:
    if not global_leaderboard:
        return {
            "winner_dominant_capex_driver": None,
            "winner_dominant_complexity_driver": None,
            "winner_controls_capex_cost": None,
            "winner_sensing_capex_cost": None,
            "winner_commissioning_capex_cost": None,
            "winner_controls_architecture_burden": None,
            "winner_sensing_instrumentation_burden": None,
            "winner_commissioning_burden": None,
            "winner_maintenance_burden": None,
            "winner_integration_burden": None,
            "top10_maintenance_burden_mean": None,
            "top10_integration_burden_mean": None,
        }
    winner_metrics = global_leaderboard[0]["metrics"]
    top_rows = global_leaderboard[:10]
    return {
        "winner_dominant_capex_driver": str(winner_metrics.get("deployment_dominant_capex_driver")),
        "winner_dominant_complexity_driver": str(winner_metrics.get("deployment_dominant_complexity_driver")),
        "winner_controls_capex_cost": round(float(winner_metrics.get("deployment_controls_capex_cost", 0.0)), 6),
        "winner_sensing_capex_cost": round(float(winner_metrics.get("deployment_sensing_capex_cost", 0.0)), 6),
        "winner_commissioning_capex_cost": round(float(winner_metrics.get("deployment_commissioning_capex_cost", 0.0)), 6),
        "winner_controls_architecture_burden": round(
            float(winner_metrics.get("deployment_controls_architecture_burden", 0.0)),
            6,
        ),
        "winner_sensing_instrumentation_burden": round(
            float(winner_metrics.get("deployment_sensing_instrumentation_burden", 0.0)),
            6,
        ),
        "winner_commissioning_burden": round(float(winner_metrics.get("deployment_commissioning_burden", 0.0)), 6),
        "winner_maintenance_burden": round(float(winner_metrics.get("deployment_maintenance_burden", 0.0)), 6),
        "winner_integration_burden": round(float(winner_metrics.get("deployment_integration_burden", 0.0)), 6),
        "top10_maintenance_burden_mean": round(
            sum(float(row["metrics"].get("deployment_maintenance_burden", 0.0)) for row in top_rows) / len(top_rows),
            6,
        ),
        "top10_integration_burden_mean": round(
            sum(float(row["metrics"].get("deployment_integration_burden", 0.0)) for row in top_rows) / len(top_rows),
            6,
        ),
    }


def _append_metric(bucket: dict[str, list[float]], family: str, value: Any) -> None:
    if value is None:
        return
    bucket.setdefault(family, []).append(float(value))


def _mean_map(bucket: dict[str, list[float]]) -> dict[str, float]:
    return {
        family: round(sum(values) / len(values), 6)
        for family, values in bucket.items()
        if values
    }


def _coverage(seed_results: list[dict[str, Any]]) -> dict[str, int]:
    coverage: dict[str, int] = {}
    for result in seed_results:
        for family, count in result["family_coverage"].items():
            coverage[family] = coverage.get(family, 0) + int(count)
    return coverage


def _search_coverage(seed_results: list[dict[str, Any]]) -> dict[str, int]:
    coverage: dict[str, int] = {}
    for result in seed_results:
        for family, count in result["family_search_coverage"].items():
            coverage[family] = coverage.get(family, 0) + int(count)
    return coverage


def _margin(winner: dict[str, Any] | None, baseline: dict[str, Any] | None) -> float | None:
    if not winner or not baseline or "metrics" not in winner or "metrics" not in baseline:
        return None
    return round(float(winner["metrics"]["score"]) - float(baseline["metrics"]["score"]), 6)


def _write_top_per_family_csv(path: Path, top_per_family: dict[str, dict[str, Any]]) -> None:
    import csv

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["family", "candidate_id", "seed", "throughput", "capex", "complexity", "score"],
        )
        writer.writeheader()
        for family, row in sorted(top_per_family.items()):
            c = row["candidate"]
            m = row["metrics"]
            writer.writerow(
                {
                    "family": family,
                    "candidate_id": c["candidate_id"],
                    "seed": c["seed"],
                    "throughput": m["throughput"],
                    "capex": m["capex"],
                    "complexity": m["complexity"],
                    "score": m["score"],
                }
            )


if __name__ == "__main__":
    summary = run_benchmark(ROOT)
    print(json.dumps(
        {
            "run_id": summary["run_id"],
            "benchmark_name": summary["benchmark_name"],
            "baseline_family": summary["baseline_family"],
            "leaderboard_rows": len(summary["global_leaderboard"]),
        },
        indent=2,
    ))
