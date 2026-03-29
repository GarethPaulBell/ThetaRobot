# Theta Genotype Catalog Benchmark Report (theta_genotype_catalog_benchmark_v1)

- Run ID: `20260321T225706Z`
- Benchmark mode: `genotype_catalog`
- Seeds: `[11]`
- Scope: `This report reflects the enabled genotype catalog, not a broad family search.`

## Reproducibility

- seed_count: `1`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-37892.4588`
- top_score_stddev: `0.0`
- score_margin_vs_baseline_mean: `92811.3947`
- score_margin_vs_nominal_baseline_mean: `94896.904017`

## Benchmark Verdict

- label: `robust winner`
- reason: `ranking is being evaluated in a strongly subtarget throughput regime`
- reason: `winner is stable across seeds and mild perturbations`

## Catalog Coverage

- benchmark_mode: `genotype_catalog`
- catalog_balance_pass: `True`
- feasible_representation_pass: `True`
- `cartesian_multi_arm`: enabled `5`, unique feasible `5`, task_native feasible `5`, geometry_backed feasible `0`
- `gantry_multi_head`: enabled `5`, unique feasible `4`, task_native feasible `4`, geometry_backed feasible `0`
- `rod_link_grabber_array`: enabled `5`, unique feasible `5`, task_native feasible `5`, geometry_backed feasible `0`

## Regime Summary

- label: `infeasible_regime_ranking`
- target_fruit_per_s: `3.0`
- winner_attainment_fraction: `0.666667`
- top10_attainment_fraction_mean: `0.45`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.150538`
- winner_place_congestion_delay_s: `0.003539`
- winner_retry_event_fraction: `0.0`
- winner_skipped_task_fraction: `0.247312`
- top10_place_congestion_delay_s_mean: `0.002465`
- top10_retry_event_fraction_mean: `0.0`
- top10_skipped_task_fraction_mean: `0.19785`

## Coordination Summary

- winner_reservation_delay_s: `0.345786`
- winner_shared_zone_delay_s: `0.186694`
- winner_corridor_delay_s: `0.372637`
- winner_shared_zone_conflicts: `55`
- winner_corridor_conflicts: `85`
- winner_pick_zone_conflicts: `54`
- winner_place_zone_conflicts: `42`
- winner_blocked_release_events: `70`
- winner_shared_zone_occupied_fraction: `0.297301`
- winner_corridor_occupied_fraction: `0.101187`
- winner_scene_conditioned_conflicts: `85`
- winner_scene_detour_reservations: `46`
- top10_reservation_delay_s_mean: `0.409036`
- top10_corridor_conflicts_mean: `78.9`
- top10_scene_conditioned_conflicts_mean: `77.4`

## Motion Archetypes

- winner_selected_archetype: `arc_detour`
- `cartesian_multi_arm` selected archetype frequency: `{'brake_and_yield': 1.0}`
- `cartesian_multi_arm` non_direct_selection_rate_mean: `0.80215`
- `gantry_multi_head` selected archetype frequency: `{'brake_and_yield': 0.9967, 'direct_corridor': 0.0033}`
- `gantry_multi_head` non_direct_selection_rate_mean: `0.811828`
- `rod_link_grabber_array` selected archetype frequency: `{'arc_detour': 0.858586, 'brake_and_yield': 0.083333, 'vertical_first': 0.058081}`
- `rod_link_grabber_array` non_direct_selection_rate_mean: `0.851613`

## Evaluation Mode

- winner_evaluation_mode: `native_mode`
- native_mode_fraction_top10: `1.0`
- native_mode_count_top10: `10`

## Scene Coverage

- scene_realism_enabled: `True`
- configured_scene_variant_count: `4`
- configured_scene_presets: `['scene_base', 'cluttered_lane', 'asymmetric_lane', 'stress']`
- max_tasks_per_scene: `4`
- generalized_geometry_configured: `True`
- winner_scene_count: `3`
- winner_coordination_scene_count: `4`
- winner_generalized_scene_task_fraction: `0.666667`
- winner_scene_detour_task_fraction: `0.666667`
- winner_scene_obstacle_pressure_mean: `0.313398`
- winner_refinement_task_fraction: `0.0`
- winner_refinement_selected_tier: `topology_only`
- top10_scene_count_mean: `3.2`
- top10_coordination_scene_count_mean: `4.0`
- top10_generalized_scene_task_fraction_mean: `0.683333`
- top10_scene_detour_task_fraction_mean: `0.683333`
- top10_scene_obstacle_pressure_mean: `0.365112`
- top10_refinement_task_fraction_mean: `0.408333`

## Execution Uncertainty

- execution_uncertainty_enabled: `True`
- winner_execution_perturbed_task_fraction: `0.752688`
- winner_execution_recovery_event_fraction: `0.075269`
- winner_execution_replan_event_fraction: `0.043011`
- winner_execution_failure_event_fraction: `0.0`
- winner_replanning_optimization_event_fraction: `0.44086`
- winner_replanning_optimization_selected_tier: `local_optimization`
- winner_execution_state_error_mean_m: `0.0068`
- winner_execution_latency_mean_s: `0.023446`
- top10_execution_perturbed_task_fraction_mean: `0.80215`
- top10_execution_recovery_event_fraction_mean: `0.077419`
- top10_execution_replan_event_fraction_mean: `0.063441`
- top10_execution_failure_event_fraction_mean: `0.0`
- top10_replanning_optimization_event_fraction_mean: `0.419355`

## Simulation Bridge

- mode_label: `scene_realistic_bridge`
- scene_fidelity_level: `deterministic_multi_scene_lane`
- task_batch_size: `9`
- occupancy_precision_mode: `indexed_polyline_windows`
- planner_iteration_cap: `16`
- obstacle_aware_planning_active: `True`
- execution_uncertainty_active: `True`
- generalized_scene_geometry_active: `True`
- replanning_optimization_active: `True`
- full_simulation_ready: `True`
- candidate_runtime_per_task_s_top10_mean: `0.018602`
- candidate_runtime_per_scene_s_top10_mean: `0.432495`
- native_mode_fraction_top10: `1.0`
- benchmark_runtime_s: `23.518457`

## Deployment Realism

- winner_dominant_capex_driver: `mechanical_capex_cost`
- winner_dominant_complexity_driver: `controls_architecture_burden`
- winner_controls_capex_cost: `5130.0`
- winner_sensing_capex_cost: `2287.2`
- winner_commissioning_capex_cost: `7291.95`
- winner_controls_architecture_burden: `3.62`
- winner_sensing_instrumentation_burden: `2.7628`
- winner_commissioning_burden: `3.21008`
- winner_maintenance_burden: `3.168169`
- winner_integration_burden: `1.712205`
- top10_maintenance_burden_mean: `2.313741`
- top10_integration_burden_mean: `2.291204`

## Production Hardening

- candidate_runtime_budget_pass: `False`
- benchmark_runtime_budget_pass: `True`
- sensitivity_runtime_budget_pass: `True`
- benchmark_runtime_s: `23.518457`
- sensitivity_runtime_s: `0.035409`
- planner_iteration_count_mean: `142.5`
- occupancy_query_count_mean: `210.642857`
- conflict_resolution_count_mean: `59.142857`
- simplified_surrogate_term_fraction: `0.0`
- simplified_surrogate_weight_fraction: `0.0`
- runtime_budget_downgrade_applied: `False`
- remaining_surrogate_terms: `[]`

## Replay Artifacts

- `execution_failure_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\coordination_density\low_conflict\debug\execution_failure_replay.json`
- `failure_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\coordination_density\low_conflict\debug\failure_case_replay.json`
- `optimization_replan_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\coordination_density\low_conflict\debug\optimization_replan_replay.json`
- `refinement_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\coordination_density\low_conflict\debug\refinement_case_replay.json`
- `winner_execution_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\coordination_density\low_conflict\debug\winner_execution_replay.json`
- `winner_occupancy_conflict_trace`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\coordination_density\low_conflict\debug\winner_occupancy_conflict_trace.json`
- `winner_replay_manifest`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\coordination_density\low_conflict\debug\winner_replay_manifest.json`
- `winner_trajectory_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\coordination_density\low_conflict\debug\winner_trajectory_replay.json`

## Architecture Summary

- winner_genotype_id: `rod_triple_fastlane`
- winner_architecture_complexity_score: `8.9`
- winner_architecture_footprint_m3: `0.800128`
- winner_architecture_robustness_margin_min: `0.155556`
- winner_architecture_pareto_score: `-0.08901`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.4175`
- dominant_winner_family: `rod_link_grabber_array`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `58062.026917`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s11_g012_rod_triple_fastlane | rod_link_grabber_array | 11 | 2.0000 | 35906.0 | 12.943 | 0.3976 | -37892.4588 |
| 2 | s11_g011_rod_dual_longstroke | rod_link_grabber_array | 11 | 1.8000 | 27274.8 | 8.877 | 0.3406 | -45694.8359 |
| 3 | s11_g014_rod_rail_assist_dual | rod_link_grabber_array | 11 | 1.8333 | 31907.6 | 10.480 | 0.3581 | -48872.4166 |
| 4 | s11_g013_rod_fixedpoint_widearc | rod_link_grabber_array | 11 | 1.5333 | 26139.5 | 8.813 | 0.3805 | -88282.5357 |
| 5 | s11_g002_cartesian_wide_clearance | cartesian_multi_arm | 11 | 1.1333 | 29655.5 | 11.433 | 0.3994 | -130703.8535 |
| 6 | s11_g000_cartesian_baseline_nominal | cartesian_multi_arm | 11 | 1.2000 | 35938.3 | 14.899 | 0.3886 | -132789.3628 |
| 7 | s11_g004_cartesian_fast_dual_grip | cartesian_multi_arm | 11 | 1.1333 | 31722.3 | 13.009 | 0.4008 | -134814.0885 |
| 8 | s11_g001_cartesian_dense_dual_grip | cartesian_multi_arm | 11 | 1.1333 | 31657.8 | 13.008 | 0.3983 | -134826.6526 |
| 9 | s11_g003_cartesian_tall_clearance | cartesian_multi_arm | 11 | 1.1667 | 29527.2 | 12.391 | 0.4515 | -147089.0117 |
| 10 | s11_g005_gantry_compact_dual | gantry_multi_head | 11 | 0.5667 | 16594.1 | 6.553 | 0.2786 | -198569.8824 |
| 11 | s11_g006_gantry_wide_clearance | gantry_multi_head | 11 | 0.5667 | 18166.5 | 7.224 | 0.2787 | -201054.0335 |
| 12 | s11_g008_gantry_dense_heads | gantry_multi_head | 11 | 0.5667 | 19418.9 | 8.354 | 0.2805 | -203634.5011 |
| 13 | s11_g009_gantry_tall_clearance | gantry_multi_head | 11 | 0.5000 | 18801.4 | 10.090 | 0.3294 | -255889.5906 |
| 14 | s11_g010_baseline_rod_link_array | rod_link_grabber_array | 11 | 0.3667 | 57613.3 | 18.386 | 0.4410 | -359354.5717 |

## Top Candidate Per Family

- `rod_link_grabber_array`: `s11_g012_rod_triple_fastlane` (score `-37892.4588`, throughput `2.0000`, CapEx `35906.0`)
- `cartesian_multi_arm`: `s11_g002_cartesian_wide_clearance` (score `-130703.8535`, throughput `1.1333`, CapEx `29655.5`)
- `gantry_multi_head`: `s11_g005_gantry_compact_dual` (score `-198569.8824`, throughput `0.5667`, CapEx `16594.1`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-130703.8535`, throughput `1.1333`, CapEx `29655.5`
- Score margin vs global winner: `92811.3947`
- Nominal `cartesian_multi_arm` baseline: score `-132789.3628`, throughput `1.2000`, CapEx `35938.3`
- Score margin vs nominal baseline: `94896.9040`

## Sensitivity Summary

- Base winner family: `rod_link_grabber_array`
- Base regime label: `contested_but_subtarget`
- Interpretation: `Higher-rate scenarios are stress tests, not the primary benchmark objective.`
- Winner changed scenarios: `[]`
- `base`: winner `rod_link_grabber_array`, agreement `1.0`, regime `contested_but_subtarget`, margin vs nominal baseline `94896.904017`
- `throughput_target_x025`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `51094.526917`
- `throughput_target_x050`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `69094.526917`
- `throughput_target_x075`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `94896.904017`
- `observed_contested_regime`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `58062.026917`

## Feasibility Summary

- `cartesian_multi_arm`: feasible `5` / `5` (fraction `1.0`, second-stage pass `0`, second-stage reject `0`)
- `cartesian_multi_arm` geometry diagnostics: source_access `1.0`, destination_access `1.0`, corridor_overlap `1.0`, packaging_loss `0.25156`
- `gantry_multi_head`: feasible `4` / `5` (fraction `0.8`, second-stage pass `0`, second-stage reject `0`)
- `gantry_multi_head` geometry diagnostics: source_access `1.0`, destination_access `1.0`, corridor_overlap `1.0`, packaging_loss `0.0`
- `rod_link_grabber_array`: feasible `5` / `5` (fraction `1.0`, second-stage pass `0`, second-stage reject `0`)
- `rod_link_grabber_array` geometry diagnostics: source_access `1.0`, destination_access `1.0`, corridor_overlap `0.977778`, packaging_loss `0.0`
- max feasible fraction gap: `0.2`
- `gantry_multi_head` rejection reasons: `insufficient_source_access=1`

## Search Coverage

- `cartesian_multi_arm`: `4` searched catalog entries across seeds
- `gantry_multi_head`: `5` searched catalog entries across seeds
- `rod_link_grabber_array`: `5` searched catalog entries across seeds
