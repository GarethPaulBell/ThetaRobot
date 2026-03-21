from __future__ import annotations

import csv
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def utc_run_id() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def save_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    wrapped = {"saved_at_utc": datetime.now(UTC).isoformat(), **payload}
    path.write_text(json.dumps(wrapped, indent=2), encoding="utf-8")


def write_leaderboard_csv(path: Path, ranked_rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "rank",
        "candidate_id",
        "genotype_id",
        "family",
        "seed",
        "throughput",
        "capex",
        "complexity",
        "conflict_penalty",
        "architecture_pareto_score",
        "score",
        "utility_score",
    ]
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for idx, row in enumerate(ranked_rows, start=1):
            c = row["candidate"]
            m = row["metrics"]
            writer.writerow(
                {
                    "rank": idx,
                    "candidate_id": c["candidate_id"],
                    "genotype_id": c.get("genotype_id"),
                    "family": c["family"],
                    "seed": c["seed"],
                    "throughput": m["throughput"],
                    "capex": m["capex"],
                    "complexity": m["complexity"],
                    "conflict_penalty": m["conflict_penalty"],
                    "architecture_pareto_score": m.get("architecture_pareto_score"),
                    "score": m["score"],
                    "utility_score": m["utility_score"],
                }
            )


def write_markdown_report(
    path: Path,
    benchmark_name: str,
    benchmark_mode: str,
    run_id: str,
    seed_results: list[dict[str, Any]],
    reproducibility: dict[str, Any],
    baseline_family: str,
    baseline_best: dict[str, Any] | None,
    baseline_nominal: dict[str, Any] | None,
    sensitivity_summary: dict[str, Any] | None,
    feasibility_summary: dict[str, Any] | None,
    catalog_coverage_summary: dict[str, Any] | None,
    regime_summary: dict[str, Any] | None,
    flow_realism_summary: dict[str, Any] | None,
    contested_regime_summary: dict[str, Any] | None,
    coordination_summary: dict[str, Any] | None,
    motion_archetype_summary: dict[str, Any] | None,
    evaluation_mode_summary: dict[str, Any] | None,
    scene_coverage_summary: dict[str, Any] | None,
    execution_uncertainty_summary: dict[str, Any] | None,
    simulation_bridge_summary: dict[str, Any] | None,
    architecture_summary: dict[str, Any] | None,
    deployment_realism_summary: dict[str, Any] | None,
    production_benchmark_summary: dict[str, Any] | None,
    production_debug_artifacts: dict[str, Any] | None,
    verdict_summary: dict[str, Any] | None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    global_rows = _global_leaderboard(seed_results)[:15]
    top_per_family = _top_per_family(seed_results)
    coverage = _coverage(seed_results)
    lines: list[str] = []
    lines.append(f"# Theta Genotype Catalog Benchmark Report ({benchmark_name})")
    lines.append("")
    lines.append(f"- Run ID: `{run_id}`")
    lines.append(f"- Benchmark mode: `{benchmark_mode}`")
    lines.append(f"- Seeds: `{[result['seed'] for result in seed_results]}`")
    lines.append("- Scope: `This report reflects the enabled genotype catalog, not a broad family search.`")
    lines.append("")
    lines.append("## Reproducibility")
    lines.append("")
    for key, value in reproducibility.items():
        lines.append(f"- {key}: `{value}`")
    lines.append("")
    if verdict_summary:
        lines.append("## Benchmark Verdict")
        lines.append("")
        lines.append(f"- label: `{verdict_summary.get('label')}`")
        for reason in verdict_summary.get("reasons", []):
            lines.append(f"- reason: `{reason}`")
        lines.append("")
    if catalog_coverage_summary:
        lines.append("## Catalog Coverage")
        lines.append("")
        lines.append(f"- benchmark_mode: `{catalog_coverage_summary.get('benchmark_mode')}`")
        lines.append(f"- catalog_balance_pass: `{catalog_coverage_summary.get('catalog_balance_pass')}`")
        lines.append(
            f"- feasible_representation_pass: `{catalog_coverage_summary.get('feasible_representation_pass')}`"
        )
        for family, count in sorted(catalog_coverage_summary.get("enabled_genotype_count_per_family", {}).items()):
            lines.append(
                f"- `{family}`: enabled `{count}`, unique feasible "
                f"`{catalog_coverage_summary.get('unique_feasible_genotype_count_per_family', {}).get(family, 0)}`, "
                f"task_native feasible "
                f"`{catalog_coverage_summary.get('task_native_feasible_count_per_family', {}).get(family, 0)}`, "
                f"geometry_backed feasible "
                f"`{catalog_coverage_summary.get('geometry_backed_feasible_count_per_family', {}).get(family, 0)}`"
            )
        lines.append("")
    if regime_summary:
        lines.append("## Regime Summary")
        lines.append("")
        lines.append(f"- label: `{regime_summary.get('regime_label')}`")
        lines.append(f"- target_fruit_per_s: `{regime_summary.get('target_fruit_per_s')}`")
        lines.append(
            f"- winner_attainment_fraction: `{regime_summary.get('winner_attainment_fraction')}`"
        )
        lines.append(
            f"- top10_attainment_fraction_mean: `{regime_summary.get('top10_attainment_fraction_mean')}`"
        )
        lines.append("")
    if flow_realism_summary:
        lines.append("## Flow Realism Summary")
        lines.append("")
        lines.append(
            f"- winner_burst_arrival_fraction: `{flow_realism_summary.get('winner_burst_arrival_fraction')}`"
        )
        lines.append(
            f"- winner_place_congestion_delay_s: `{flow_realism_summary.get('winner_place_congestion_delay_s')}`"
        )
        lines.append(
            f"- winner_retry_event_fraction: `{flow_realism_summary.get('winner_retry_event_fraction')}`"
        )
        lines.append(
            f"- winner_skipped_task_fraction: `{flow_realism_summary.get('winner_skipped_task_fraction')}`"
        )
        lines.append(
            f"- top10_place_congestion_delay_s_mean: `{flow_realism_summary.get('top10_place_congestion_delay_s_mean')}`"
        )
        lines.append(
            f"- top10_retry_event_fraction_mean: `{flow_realism_summary.get('top10_retry_event_fraction_mean')}`"
        )
        lines.append(
            f"- top10_skipped_task_fraction_mean: `{flow_realism_summary.get('top10_skipped_task_fraction_mean')}`"
        )
        lines.append("")
    if coordination_summary:
        lines.append("## Coordination Summary")
        lines.append("")
        lines.append(
            f"- winner_reservation_delay_s: `{coordination_summary.get('winner_reservation_delay_s')}`"
        )
        lines.append(
            f"- winner_shared_zone_delay_s: `{coordination_summary.get('winner_shared_zone_delay_s')}`"
        )
        lines.append(
            f"- winner_corridor_delay_s: `{coordination_summary.get('winner_corridor_delay_s')}`"
        )
        lines.append(
            f"- winner_shared_zone_conflicts: `{coordination_summary.get('winner_shared_zone_conflicts')}`"
        )
        lines.append(
            f"- winner_corridor_conflicts: `{coordination_summary.get('winner_corridor_conflicts')}`"
        )
        lines.append(
            f"- winner_pick_zone_conflicts: `{coordination_summary.get('winner_pick_zone_conflicts')}`"
        )
        lines.append(
            f"- winner_place_zone_conflicts: `{coordination_summary.get('winner_place_zone_conflicts')}`"
        )
        lines.append(
            f"- winner_blocked_release_events: `{coordination_summary.get('winner_blocked_release_events')}`"
        )
        lines.append(
            f"- winner_shared_zone_occupied_fraction: `{coordination_summary.get('winner_shared_zone_occupied_fraction')}`"
        )
        lines.append(
            f"- winner_corridor_occupied_fraction: `{coordination_summary.get('winner_corridor_occupied_fraction')}`"
        )
        lines.append(
            f"- winner_scene_conditioned_conflicts: `{coordination_summary.get('winner_scene_conditioned_conflicts')}`"
        )
        lines.append(
            f"- winner_scene_detour_reservations: `{coordination_summary.get('winner_scene_detour_reservations')}`"
        )
        lines.append(
            f"- top10_reservation_delay_s_mean: `{coordination_summary.get('top10_reservation_delay_s_mean')}`"
        )
        lines.append(
            f"- top10_corridor_conflicts_mean: `{coordination_summary.get('top10_corridor_conflicts_mean')}`"
        )
        lines.append(
            f"- top10_scene_conditioned_conflicts_mean: `{coordination_summary.get('top10_scene_conditioned_conflicts_mean')}`"
        )
        lines.append("")
    if motion_archetype_summary:
        lines.append("## Motion Archetypes")
        lines.append("")
        lines.append(
            f"- winner_selected_archetype: `{motion_archetype_summary.get('winner_selected_archetype')}`"
        )
        for family, frequencies in sorted(motion_archetype_summary.get("selected_frequency_by_family", {}).items()):
            lines.append(f"- `{family}` selected archetype frequency: `{frequencies}`")
            lines.append(
                f"- `{family}` non_direct_selection_rate_mean: "
                f"`{motion_archetype_summary.get('non_direct_selection_rate_mean_per_family', {}).get(family)}`"
            )
        lines.append("")
    if evaluation_mode_summary:
        lines.append("## Evaluation Mode")
        lines.append("")
        lines.append(f"- winner_evaluation_mode: `{evaluation_mode_summary.get('winner_evaluation_mode')}`")
        lines.append(f"- native_mode_fraction_top10: `{evaluation_mode_summary.get('native_mode_fraction_top10')}`")
        lines.append(f"- native_mode_count_top10: `{evaluation_mode_summary.get('native_mode_count_top10')}`")
        lines.append("")
    if scene_coverage_summary:
        lines.append("## Scene Coverage")
        lines.append("")
        lines.append(f"- scene_realism_enabled: `{scene_coverage_summary.get('scene_realism_enabled')}`")
        lines.append(f"- configured_scene_variant_count: `{scene_coverage_summary.get('configured_scene_variant_count')}`")
        lines.append(f"- configured_scene_presets: `{scene_coverage_summary.get('configured_scene_presets')}`")
        lines.append(f"- max_tasks_per_scene: `{scene_coverage_summary.get('max_tasks_per_scene')}`")
        lines.append(f"- generalized_geometry_configured: `{scene_coverage_summary.get('generalized_geometry_configured')}`")
        lines.append(f"- winner_scene_count: `{scene_coverage_summary.get('winner_scene_count')}`")
        lines.append(
            f"- winner_coordination_scene_count: `{scene_coverage_summary.get('winner_coordination_scene_count')}`"
        )
        lines.append(
            f"- winner_generalized_scene_task_fraction: `{scene_coverage_summary.get('winner_generalized_scene_task_fraction')}`"
        )
        lines.append(
            f"- winner_scene_detour_task_fraction: `{scene_coverage_summary.get('winner_scene_detour_task_fraction')}`"
        )
        lines.append(
            f"- winner_scene_obstacle_pressure_mean: `{scene_coverage_summary.get('winner_scene_obstacle_pressure_mean')}`"
        )
        lines.append(
            f"- winner_refinement_task_fraction: `{scene_coverage_summary.get('winner_refinement_task_fraction')}`"
        )
        lines.append(
            f"- winner_refinement_selected_tier: `{scene_coverage_summary.get('winner_refinement_selected_tier')}`"
        )
        lines.append(f"- top10_scene_count_mean: `{scene_coverage_summary.get('top10_scene_count_mean')}`")
        lines.append(
            f"- top10_coordination_scene_count_mean: `{scene_coverage_summary.get('top10_coordination_scene_count_mean')}`"
        )
        lines.append(
            f"- top10_generalized_scene_task_fraction_mean: `{scene_coverage_summary.get('top10_generalized_scene_task_fraction_mean')}`"
        )
        lines.append(
            f"- top10_scene_detour_task_fraction_mean: `{scene_coverage_summary.get('top10_scene_detour_task_fraction_mean')}`"
        )
        lines.append(
            f"- top10_scene_obstacle_pressure_mean: `{scene_coverage_summary.get('top10_scene_obstacle_pressure_mean')}`"
        )
        lines.append(
            f"- top10_refinement_task_fraction_mean: `{scene_coverage_summary.get('top10_refinement_task_fraction_mean')}`"
        )
        lines.append("")
    if execution_uncertainty_summary:
        lines.append("## Execution Uncertainty")
        lines.append("")
        lines.append(
            f"- execution_uncertainty_enabled: `{execution_uncertainty_summary.get('execution_uncertainty_enabled')}`"
        )
        lines.append(
            f"- winner_execution_perturbed_task_fraction: `{execution_uncertainty_summary.get('winner_execution_perturbed_task_fraction')}`"
        )
        lines.append(
            f"- winner_execution_recovery_event_fraction: `{execution_uncertainty_summary.get('winner_execution_recovery_event_fraction')}`"
        )
        lines.append(
            f"- winner_execution_replan_event_fraction: `{execution_uncertainty_summary.get('winner_execution_replan_event_fraction')}`"
        )
        lines.append(
            f"- winner_execution_failure_event_fraction: `{execution_uncertainty_summary.get('winner_execution_failure_event_fraction')}`"
        )
        lines.append(
            f"- winner_replanning_optimization_event_fraction: `{execution_uncertainty_summary.get('winner_replanning_optimization_event_fraction')}`"
        )
        lines.append(
            f"- winner_replanning_optimization_selected_tier: `{execution_uncertainty_summary.get('winner_replanning_optimization_selected_tier')}`"
        )
        lines.append(
            f"- winner_execution_state_error_mean_m: `{execution_uncertainty_summary.get('winner_execution_state_error_mean_m')}`"
        )
        lines.append(
            f"- winner_execution_latency_mean_s: `{execution_uncertainty_summary.get('winner_execution_latency_mean_s')}`"
        )
        lines.append(
            f"- top10_execution_perturbed_task_fraction_mean: `{execution_uncertainty_summary.get('top10_execution_perturbed_task_fraction_mean')}`"
        )
        lines.append(
            f"- top10_execution_recovery_event_fraction_mean: `{execution_uncertainty_summary.get('top10_execution_recovery_event_fraction_mean')}`"
        )
        lines.append(
            f"- top10_execution_replan_event_fraction_mean: `{execution_uncertainty_summary.get('top10_execution_replan_event_fraction_mean')}`"
        )
        lines.append(
            f"- top10_execution_failure_event_fraction_mean: `{execution_uncertainty_summary.get('top10_execution_failure_event_fraction_mean')}`"
        )
        lines.append(
            f"- top10_replanning_optimization_event_fraction_mean: `{execution_uncertainty_summary.get('top10_replanning_optimization_event_fraction_mean')}`"
        )
        lines.append("")
    if simulation_bridge_summary:
        lines.append("## Simulation Bridge")
        lines.append("")
        lines.append(f"- mode_label: `{simulation_bridge_summary.get('mode_label')}`")
        lines.append(f"- scene_fidelity_level: `{simulation_bridge_summary.get('scene_fidelity_level')}`")
        lines.append(f"- task_batch_size: `{simulation_bridge_summary.get('task_batch_size')}`")
        lines.append(f"- occupancy_precision_mode: `{simulation_bridge_summary.get('occupancy_precision_mode')}`")
        lines.append(f"- planner_iteration_cap: `{simulation_bridge_summary.get('planner_iteration_cap')}`")
        lines.append(
            f"- obstacle_aware_planning_active: `{simulation_bridge_summary.get('obstacle_aware_planning_active')}`"
        )
        lines.append(
            f"- execution_uncertainty_active: `{simulation_bridge_summary.get('execution_uncertainty_active')}`"
        )
        lines.append(
            f"- generalized_scene_geometry_active: `{simulation_bridge_summary.get('generalized_scene_geometry_active')}`"
        )
        lines.append(
            f"- replanning_optimization_active: `{simulation_bridge_summary.get('replanning_optimization_active')}`"
        )
        lines.append(f"- full_simulation_ready: `{simulation_bridge_summary.get('full_simulation_ready')}`")
        lines.append(
            f"- candidate_runtime_per_task_s_top10_mean: `{simulation_bridge_summary.get('candidate_runtime_per_task_s_top10_mean')}`"
        )
        lines.append(
            f"- candidate_runtime_per_scene_s_top10_mean: `{simulation_bridge_summary.get('candidate_runtime_per_scene_s_top10_mean')}`"
        )
        lines.append(
            f"- native_mode_fraction_top10: `{simulation_bridge_summary.get('native_mode_fraction_top10')}`"
        )
        lines.append(f"- benchmark_runtime_s: `{simulation_bridge_summary.get('benchmark_runtime_s')}`")
        for reason in simulation_bridge_summary.get("not_full_simulation_reasons", []):
            lines.append(f"- not_full_simulation_reason: `{reason}`")
        lines.append("")
    if deployment_realism_summary:
        lines.append("## Deployment Realism")
        lines.append("")
        lines.append(
            f"- winner_dominant_capex_driver: `{deployment_realism_summary.get('winner_dominant_capex_driver')}`"
        )
        lines.append(
            f"- winner_dominant_complexity_driver: `{deployment_realism_summary.get('winner_dominant_complexity_driver')}`"
        )
        lines.append(
            f"- winner_controls_capex_cost: `{deployment_realism_summary.get('winner_controls_capex_cost')}`"
        )
        lines.append(
            f"- winner_sensing_capex_cost: `{deployment_realism_summary.get('winner_sensing_capex_cost')}`"
        )
        lines.append(
            f"- winner_commissioning_capex_cost: `{deployment_realism_summary.get('winner_commissioning_capex_cost')}`"
        )
        lines.append(
            f"- winner_controls_architecture_burden: `{deployment_realism_summary.get('winner_controls_architecture_burden')}`"
        )
        lines.append(
            f"- winner_sensing_instrumentation_burden: `{deployment_realism_summary.get('winner_sensing_instrumentation_burden')}`"
        )
        lines.append(
            f"- winner_commissioning_burden: `{deployment_realism_summary.get('winner_commissioning_burden')}`"
        )
        lines.append(
            f"- winner_maintenance_burden: `{deployment_realism_summary.get('winner_maintenance_burden')}`"
        )
        lines.append(
            f"- winner_integration_burden: `{deployment_realism_summary.get('winner_integration_burden')}`"
        )
        lines.append(
            f"- top10_maintenance_burden_mean: `{deployment_realism_summary.get('top10_maintenance_burden_mean')}`"
        )
        lines.append(
            f"- top10_integration_burden_mean: `{deployment_realism_summary.get('top10_integration_burden_mean')}`"
        )
        lines.append("")
    if production_benchmark_summary:
        lines.append("## Production Hardening")
        lines.append("")
        lines.append(
            f"- candidate_runtime_budget_pass: `{production_benchmark_summary.get('candidate_runtime_budget_pass')}`"
        )
        lines.append(
            f"- benchmark_runtime_budget_pass: `{production_benchmark_summary.get('benchmark_runtime_budget_pass')}`"
        )
        lines.append(
            f"- sensitivity_runtime_budget_pass: `{production_benchmark_summary.get('sensitivity_runtime_budget_pass')}`"
        )
        lines.append(f"- benchmark_runtime_s: `{production_benchmark_summary.get('benchmark_runtime_s')}`")
        lines.append(f"- sensitivity_runtime_s: `{production_benchmark_summary.get('sensitivity_runtime_s')}`")
        lines.append(
            f"- planner_iteration_count_mean: `{production_benchmark_summary.get('planner_iteration_count_mean')}`"
        )
        lines.append(
            f"- occupancy_query_count_mean: `{production_benchmark_summary.get('occupancy_query_count_mean')}`"
        )
        lines.append(
            f"- conflict_resolution_count_mean: `{production_benchmark_summary.get('conflict_resolution_count_mean')}`"
        )
        lines.append(
            f"- simplified_surrogate_term_fraction: `{production_benchmark_summary.get('simplified_surrogate_term_fraction')}`"
        )
        lines.append(
            f"- simplified_surrogate_weight_fraction: `{production_benchmark_summary.get('simplified_surrogate_weight_fraction')}`"
        )
        lines.append(
            f"- runtime_budget_downgrade_applied: `{production_benchmark_summary.get('runtime_budget_downgrade_applied')}`"
        )
        lines.append(
            f"- remaining_surrogate_terms: `{production_benchmark_summary.get('remaining_surrogate_terms')}`"
        )
        for term in production_benchmark_summary.get("omitted_realism_terms", []):
            lines.append(f"- omitted_realism_term: `{term}`")
        lines.append("")
    if production_debug_artifacts:
        lines.append("## Replay Artifacts")
        lines.append("")
        for name, artifact_path in sorted(production_debug_artifacts.items()):
            lines.append(f"- `{name}`: `{artifact_path}`")
        lines.append("")
    if architecture_summary:
        lines.append("## Architecture Summary")
        lines.append("")
        lines.append(f"- winner_genotype_id: `{architecture_summary.get('winner_genotype_id')}`")
        lines.append(
            f"- winner_architecture_complexity_score: `{architecture_summary.get('winner_architecture_complexity_score')}`"
        )
        lines.append(
            f"- winner_architecture_footprint_m3: `{architecture_summary.get('winner_architecture_footprint_m3')}`"
        )
        lines.append(
            f"- winner_architecture_robustness_margin_min: `{architecture_summary.get('winner_architecture_robustness_margin_min')}`"
        )
        lines.append(
            f"- winner_architecture_pareto_score: `{architecture_summary.get('winner_architecture_pareto_score')}`"
        )
        lines.append("")
    if contested_regime_summary:
        lines.append("## Contested Regime Lens")
        lines.append("")
        lines.append(f"- available: `{contested_regime_summary.get('available')}`")
        lines.append(
            f"- derived_target_fruit_per_s: `{contested_regime_summary.get('derived_target_fruit_per_s')}`"
        )
        lines.append(
            f"- dominant_winner_family: `{contested_regime_summary.get('dominant_winner_family')}`"
        )
        lines.append(f"- regime_label: `{contested_regime_summary.get('regime_label')}`")
        lines.append(
            f"- score_margin_vs_nominal_baseline_mean: `{contested_regime_summary.get('score_margin_vs_nominal_baseline_mean')}`"
        )
        lines.append("")
    lines.append("## Global Leaderboard (Top 15)")
    lines.append("")
    lines.extend(
        [
            "| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |",
            "|---|---|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for idx, row in enumerate(global_rows, start=1):
        c = row["candidate"]
        m = row["metrics"]
        lines.append(
            f"| {idx} | {c['candidate_id']} | {c['family']} | {c['seed']} | "
            f"{m['throughput']:.4f} | {m['capex']:.1f} | {m['complexity']:.3f} | "
            f"{m['conflict_penalty']:.4f} | {m['score']:.4f} |"
        )
    lines.append("")
    lines.append("## Top Candidate Per Family")
    lines.append("")
    for family, row in top_per_family.items():
        c = row["candidate"]
        m = row["metrics"]
        lines.append(
            f"- `{family}`: `{c['candidate_id']}` "
            f"(score `{m['score']:.4f}`, throughput `{m['throughput']:.4f}`, CapEx `{m['capex']:.1f}`)"
        )
    lines.append("")
    lines.append("## Baseline Comparison")
    lines.append("")
    if baseline_best:
        b = baseline_best["metrics"]
        lines.append(
            f"- Best searched `{baseline_family}`: score `{b['score']:.4f}`, "
            f"throughput `{b['throughput']:.4f}`, CapEx `{b['capex']:.1f}`"
        )
        if global_rows:
            margin = global_rows[0]["metrics"]["score"] - b["score"]
            lines.append(f"- Score margin vs global winner: `{margin:.4f}`")
    else:
        lines.append(f"- No searched candidate found for baseline family `{baseline_family}`")
    if baseline_nominal:
        if baseline_nominal.get("feasible", False) and "metrics" in baseline_nominal:
            b = baseline_nominal["metrics"]
            lines.append(
                f"- Nominal `{baseline_family}` baseline: score `{b['score']:.4f}`, "
                f"throughput `{b['throughput']:.4f}`, CapEx `{b['capex']:.1f}`"
            )
            if global_rows:
                margin = global_rows[0]["metrics"]["score"] - b["score"]
                lines.append(f"- Score margin vs nominal baseline: `{margin:.4f}`")
        else:
            reason = baseline_nominal.get("rejection_reason", "unknown")
            lines.append(
                f"- Nominal `{baseline_family}` baseline: `infeasible` "
                f"(rejection reason `{reason}`)"
            )
    lines.append("")
    if sensitivity_summary:
        lines.append("## Sensitivity Summary")
        lines.append("")
        lines.append(f"- Base winner family: `{sensitivity_summary.get('base_winner_family')}`")
        lines.append(f"- Base regime label: `{sensitivity_summary.get('base_regime_label')}`")
        lines.append("- Interpretation: `Higher-rate scenarios are stress tests, not the primary benchmark objective.`")
        changed = sensitivity_summary.get("winner_changed_scenarios", [])
        lines.append(f"- Winner changed scenarios: `{changed}`")
        for scenario in sensitivity_summary.get("scenarios", [])[:5]:
            lines.append(
                f"- `{scenario['name']}`: winner `{scenario.get('dominant_winner_family')}`, "
                f"agreement `{scenario.get('winner_family_agreement_fraction')}`, "
                f"regime `{scenario.get('regime_label')}`, "
                f"margin vs nominal baseline `{scenario.get('score_margin_vs_nominal_baseline_mean')}`"
            )
        lines.append("")
    if feasibility_summary:
        lines.append("## Feasibility Summary")
        lines.append("")
        for family, fraction in sorted(feasibility_summary.get("feasible_fraction_per_family", {}).items()):
            count = feasibility_summary.get("feasible_count_per_family", {}).get(family)
            total = feasibility_summary.get("generated_count_per_family", {}).get(family)
            second_stage_pass = feasibility_summary.get("second_stage_pass_count_per_family", {}).get(family, 0)
            second_stage_reject = feasibility_summary.get("second_stage_reject_count_per_family", {}).get(family, 0)
            lines.append(
                f"- `{family}`: feasible `{count}` / `{total}` "
                f"(fraction `{fraction}`, second-stage pass `{second_stage_pass}`, "
                f"second-stage reject `{second_stage_reject}`)"
            )
            lines.append(
                f"- `{family}` geometry diagnostics: "
                f"source_access `{feasibility_summary.get('source_access_ratio_mean_per_family', {}).get(family)}`, "
                f"destination_access `{feasibility_summary.get('destination_access_ratio_mean_per_family', {}).get(family)}`, "
                f"corridor_overlap `{feasibility_summary.get('corridor_overlap_ratio_mean_per_family', {}).get(family)}`, "
                f"packaging_loss `{feasibility_summary.get('packaging_loss_ratio_mean_per_family', {}).get(family)}`"
            )
        lines.append(
            f"- max feasible fraction gap: `{feasibility_summary.get('max_feasible_fraction_gap')}`"
        )
        for family, reason_counts in sorted(
            feasibility_summary.get("rejection_reason_counts_per_family", {}).items()
        ):
            reason_text = ", ".join(f"{reason}={count}" for reason, count in sorted(reason_counts.items()))
            lines.append(f"- `{family}` rejection reasons: `{reason_text}`")
        lines.append("")
    lines.append("## Search Coverage")
    lines.append("")
    for family, count in sorted(coverage.items()):
        lines.append(f"- `{family}`: `{count}` searched catalog entries across seeds")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _global_leaderboard(seed_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for result in seed_results:
        rows.extend(result["ranked_results"])
    return sorted(rows, key=lambda x: x["metrics"]["score"], reverse=True)


def _top_per_family(seed_results: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    leaderboard = _global_leaderboard(seed_results)
    out: dict[str, dict[str, Any]] = {}
    for row in leaderboard:
        family = row["candidate"]["family"]
        if family not in out:
            out[family] = row
    return out


def _coverage(seed_results: list[dict[str, Any]]) -> dict[str, int]:
    coverage: dict[str, int] = {}
    for result in seed_results:
        for family, count in result["family_search_coverage"].items():
            coverage[family] = coverage.get(family, 0) + int(count)
    return coverage
