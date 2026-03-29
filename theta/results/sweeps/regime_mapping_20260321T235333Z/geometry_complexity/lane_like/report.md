# Theta Genotype Catalog Benchmark Report (theta_genotype_catalog_benchmark_v1)

- Run ID: `20260322T000527Z`
- Benchmark mode: `genotype_catalog`
- Seeds: `[11, 23, 37, 51, 73]`
- Scope: `This report reflects the enabled genotype catalog, not a broad family search.`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-46343.99512`
- top_score_stddev: `3205.898045`
- score_margin_vs_baseline_mean: `108452.462537`
- score_margin_vs_nominal_baseline_mean: `108452.462537`

## Benchmark Verdict

- label: `robust winner`
- reason: `winner is stable across seeds and mild perturbations`

## Catalog Coverage

- benchmark_mode: `genotype_catalog`
- catalog_balance_pass: `True`
- feasible_representation_pass: `True`
- `cartesian_multi_arm`: enabled `5`, unique feasible `5`, task_native feasible `5`, geometry_backed feasible `0`
- `gantry_multi_head`: enabled `5`, unique feasible `4`, task_native feasible `4`, geometry_backed feasible `0`
- `rod_link_grabber_array`: enabled `5`, unique feasible `5`, task_native feasible `5`, geometry_backed feasible `0`

## Regime Summary

- label: `contested_but_subtarget`
- target_fruit_per_s: `3.0`
- winner_attainment_fraction: `0.633333`
- top10_attainment_fraction_mean: `0.627778`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.066667`
- winner_place_congestion_delay_s: `0.0`
- winner_retry_event_fraction: `0.0`
- winner_skipped_task_fraction: `0.0`
- top10_place_congestion_delay_s_mean: `0.0`
- top10_retry_event_fraction_mean: `0.0`
- top10_skipped_task_fraction_mean: `0.0`

## Coordination Summary

- winner_reservation_delay_s: `0.16267`
- winner_shared_zone_delay_s: `0.010804`
- winner_corridor_delay_s: `0.16267`
- winner_shared_zone_conflicts: `10`
- winner_corridor_conflicts: `89`
- winner_pick_zone_conflicts: `0`
- winner_place_zone_conflicts: `10`
- winner_blocked_release_events: `89`
- winner_shared_zone_occupied_fraction: `0.533344`
- winner_corridor_occupied_fraction: `0.201626`
- winner_scene_conditioned_conflicts: `0`
- winner_scene_detour_reservations: `0`
- top10_reservation_delay_s_mean: `0.244049`
- top10_corridor_conflicts_mean: `108.6`
- top10_scene_conditioned_conflicts_mean: `0.0`

## Motion Archetypes

- winner_selected_archetype: `arc_detour`
- `cartesian_multi_arm` selected archetype frequency: `{'brake_and_yield': 1.0}`
- `cartesian_multi_arm` non_direct_selection_rate_mean: `1.0`
- `gantry_multi_head` selected archetype frequency: `{'brake_and_yield': 1.0}`
- `gantry_multi_head` non_direct_selection_rate_mean: `1.0`
- `rod_link_grabber_array` selected archetype frequency: `{'arc_detour': 0.8, 'brake_and_yield': 0.2}`
- `rod_link_grabber_array` non_direct_selection_rate_mean: `1.0`

## Evaluation Mode

- winner_evaluation_mode: `native_mode`
- native_mode_fraction_top10: `1.0`
- native_mode_count_top10: `10`

## Scene Coverage

- scene_realism_enabled: `True`
- configured_scene_variant_count: `1`
- configured_scene_presets: `['scene_base']`
- max_tasks_per_scene: `4`
- generalized_geometry_configured: `True`
- winner_scene_count: `1`
- winner_coordination_scene_count: `1`
- winner_generalized_scene_task_fraction: `0.0`
- winner_scene_detour_task_fraction: `0.0`
- winner_scene_obstacle_pressure_mean: `0.0`
- winner_refinement_task_fraction: `0.0`
- winner_refinement_selected_tier: `topology_only`
- top10_scene_count_mean: `1.0`
- top10_coordination_scene_count_mean: `1.0`
- top10_generalized_scene_task_fraction_mean: `0.0`
- top10_scene_detour_task_fraction_mean: `0.0`
- top10_scene_obstacle_pressure_mean: `0.0`
- top10_refinement_task_fraction_mean: `0.0`

## Execution Uncertainty

- execution_uncertainty_enabled: `True`
- winner_execution_perturbed_task_fraction: `1.0`
- winner_execution_recovery_event_fraction: `0.111111`
- winner_execution_replan_event_fraction: `0.111111`
- winner_execution_failure_event_fraction: `0.0`
- winner_replanning_optimization_event_fraction: `0.455556`
- winner_replanning_optimization_selected_tier: `local_optimization`
- winner_execution_state_error_mean_m: `0.00959`
- winner_execution_latency_mean_s: `0.02977`
- top10_execution_perturbed_task_fraction_mean: `1.0`
- top10_execution_recovery_event_fraction_mean: `0.110946`
- top10_execution_replan_event_fraction_mean: `0.110946`
- top10_execution_failure_event_fraction_mean: `0.0`
- top10_replanning_optimization_event_fraction_mean: `0.530116`

## Simulation Bridge

- mode_label: `scene_realistic_bridge`
- scene_fidelity_level: `deterministic_multi_scene_lane`
- task_batch_size: `9`
- occupancy_precision_mode: `indexed_polyline_windows`
- planner_iteration_cap: `16`
- obstacle_aware_planning_active: `True`
- execution_uncertainty_active: `True`
- generalized_scene_geometry_active: `False`
- replanning_optimization_active: `True`
- full_simulation_ready: `False`
- candidate_runtime_per_task_s_top10_mean: `0.004581`
- candidate_runtime_per_scene_s_top10_mean: `0.420715`
- native_mode_fraction_top10: `1.0`
- benchmark_runtime_s: `29.081337`
- not_full_simulation_reason: `no arbitrary scene-mesh collision geometry`

## Deployment Realism

- winner_dominant_capex_driver: `mechanical_capex_cost`
- winner_dominant_complexity_driver: `controls_architecture_burden`
- winner_controls_capex_cost: `4130.0`
- winner_sensing_capex_cost: `1230.0`
- winner_commissioning_capex_cost: `5458.12`
- winner_controls_architecture_burden: `2.4`
- winner_sensing_instrumentation_burden: `1.14`
- winner_commissioning_burden: `2.047328`
- winner_maintenance_burden: `1.881713`
- winner_integration_burden: `1.648145`
- top10_maintenance_burden_mean: `2.294767`
- top10_integration_burden_mean: `1.840994`

## Production Hardening

- candidate_runtime_budget_pass: `True`
- benchmark_runtime_budget_pass: `True`
- sensitivity_runtime_budget_pass: `True`
- benchmark_runtime_s: `29.081337`
- sensitivity_runtime_s: `0.160024`
- planner_iteration_count_mean: `18.214286`
- occupancy_query_count_mean: `292.071429`
- conflict_resolution_count_mean: `102.885714`
- simplified_surrogate_term_fraction: `0.0`
- simplified_surrogate_weight_fraction: `0.0`
- runtime_budget_downgrade_applied: `False`
- remaining_surrogate_terms: `[]`
- omitted_realism_term: `generalized multi-primitive scene geometry in the authoritative path`

## Replay Artifacts

- `execution_failure_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\lane_like\debug\execution_failure_replay.json`
- `failure_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\lane_like\debug\failure_case_replay.json`
- `optimization_replan_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\lane_like\debug\optimization_replan_replay.json`
- `winner_execution_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\lane_like\debug\winner_execution_replay.json`
- `winner_occupancy_conflict_trace`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\lane_like\debug\winner_occupancy_conflict_trace.json`
- `winner_replay_manifest`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\lane_like\debug\winner_replay_manifest.json`
- `winner_trajectory_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\lane_like\debug\winner_trajectory_replay.json`

## Architecture Summary

- winner_genotype_id: `rod_fixedpoint_widearc`
- winner_architecture_complexity_score: `4.65`
- winner_architecture_footprint_m3: `1.145664`
- winner_architecture_robustness_margin_min: `0.1`
- winner_architecture_pareto_score: `0.399236`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.4182`
- dominant_winner_family: `rod_link_grabber_array`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `74627.999137`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s51_g013_rod_fixedpoint_widearc | rod_link_grabber_array | 51 | 1.9000 | 26139.5 | 8.282 | 0.4381 | -41754.0731 |
| 2 | s11_g013_rod_fixedpoint_widearc | rod_link_grabber_array | 11 | 1.9000 | 26139.5 | 8.373 | 0.4412 | -43610.9525 |
| 3 | s23_g013_rod_fixedpoint_widearc | rod_link_grabber_array | 23 | 1.8667 | 26139.5 | 8.407 | 0.4483 | -47683.0931 |
| 4 | s37_g013_rod_fixedpoint_widearc | rod_link_grabber_array | 37 | 1.8667 | 26139.5 | 8.426 | 0.4502 | -48079.8449 |
| 5 | s73_g013_rod_fixedpoint_widearc | rod_link_grabber_array | 73 | 1.8333 | 26139.5 | 8.388 | 0.4430 | -50592.0120 |
| 6 | s51_g012_rod_triple_fastlane | rod_link_grabber_array | 51 | 1.9667 | 35906.0 | 13.369 | 0.5339 | -51104.4600 |
| 7 | s51_g011_rod_dual_longstroke | rod_link_grabber_array | 51 | 1.8333 | 27274.8 | 9.317 | 0.4276 | -51905.0081 |
| 8 | s11_g012_rod_triple_fastlane | rod_link_grabber_array | 11 | 1.9667 | 35906.0 | 13.454 | 0.5405 | -52871.7996 |
| 9 | s11_g011_rod_dual_longstroke | rod_link_grabber_array | 11 | 1.8333 | 27274.8 | 9.410 | 0.4308 | -53811.8816 |
| 10 | s51_g014_rod_rail_assist_dual | rod_link_grabber_array | 51 | 1.8667 | 31907.6 | 10.916 | 0.4412 | -54994.8537 |
| 11 | s11_g014_rod_rail_assist_dual | rod_link_grabber_array | 11 | 1.8667 | 31907.6 | 11.009 | 0.4446 | -56903.6550 |
| 12 | s37_g012_rod_triple_fastlane | rod_link_grabber_array | 37 | 1.9333 | 35906.0 | 13.515 | 0.5454 | -57468.7438 |
| 13 | s23_g011_rod_dual_longstroke | rod_link_grabber_array | 23 | 1.8000 | 27274.8 | 9.446 | 0.4379 | -57910.6610 |
| 14 | s37_g011_rod_dual_longstroke | rod_link_grabber_array | 37 | 1.8000 | 27274.8 | 9.466 | 0.4401 | -58353.4865 |
| 15 | s73_g012_rod_triple_fastlane | rod_link_grabber_array | 73 | 1.9000 | 35906.0 | 13.476 | 0.5368 | -59974.8142 |

## Top Candidate Per Family

- `rod_link_grabber_array`: `s51_g013_rod_fixedpoint_widearc` (score `-41754.0731`, throughput `1.9000`, CapEx `26139.5`)
- `cartesian_multi_arm`: `s51_g000_cartesian_baseline_nominal` (score `-150238.0894`, throughput `1.2000`, CapEx `35938.3`)
- `gantry_multi_head`: `s51_g005_gantry_compact_dual` (score `-234478.2798`, throughput `0.6000`, CapEx `16594.1`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-150238.0894`, throughput `1.2000`, CapEx `35938.3`
- Score margin vs global winner: `108484.0163`
- Nominal `cartesian_multi_arm` baseline: score `-150238.0894`, throughput `1.2000`, CapEx `35938.3`
- Score margin vs nominal baseline: `108484.0163`

## Sensitivity Summary

- Base winner family: `rod_link_grabber_array`
- Base regime label: `contested_but_subtarget`
- Interpretation: `Higher-rate scenarios are stress tests, not the primary benchmark objective.`
- Winner changed scenarios: `[]`
- `base`: winner `rod_link_grabber_array`, agreement `1.0`, regime `contested_but_subtarget`, margin vs nominal baseline `108452.462537`
- `throughput_target_x025`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `66852.470537`
- `throughput_target_x050`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `86052.458537`
- `throughput_target_x075`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `108452.462537`
- `observed_contested_regime`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `74627.999137`

## Feasibility Summary

- `cartesian_multi_arm`: feasible `25` / `25` (fraction `1.0`, second-stage pass `0`, second-stage reject `0`)
- `cartesian_multi_arm` geometry diagnostics: source_access `1.0`, destination_access `1.0`, corridor_overlap `1.0`, packaging_loss `0.25156`
- `gantry_multi_head`: feasible `20` / `25` (fraction `0.8`, second-stage pass `0`, second-stage reject `0`)
- `gantry_multi_head` geometry diagnostics: source_access `1.0`, destination_access `1.0`, corridor_overlap `1.0`, packaging_loss `0.0`
- `rod_link_grabber_array`: feasible `25` / `25` (fraction `1.0`, second-stage pass `0`, second-stage reject `0`)
- `rod_link_grabber_array` geometry diagnostics: source_access `1.0`, destination_access `1.0`, corridor_overlap `1.0`, packaging_loss `0.0`
- max feasible fraction gap: `0.2`
- `gantry_multi_head` rejection reasons: `insufficient_source_access=5`

## Search Coverage

- `cartesian_multi_arm`: `20` searched catalog entries across seeds
- `gantry_multi_head`: `25` searched catalog entries across seeds
- `rod_link_grabber_array`: `25` searched catalog entries across seeds
