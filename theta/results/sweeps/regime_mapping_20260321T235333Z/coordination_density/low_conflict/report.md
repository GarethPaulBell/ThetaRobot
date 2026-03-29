# Theta Genotype Catalog Benchmark Report (theta_genotype_catalog_benchmark_v1)

- Run ID: `20260322T000949Z`
- Benchmark mode: `genotype_catalog`
- Seeds: `[11, 23, 37, 51, 73]`
- Scope: `This report reflects the enabled genotype catalog, not a broad family search.`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-41777.80272`
- top_score_stddev: `3751.16014`
- score_margin_vs_baseline_mean: `90742.8017`
- score_margin_vs_nominal_baseline_mean: `95082.424017`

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
- winner_attainment_fraction: `0.666667`
- top10_attainment_fraction_mean: `0.625556`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.066667`
- winner_place_congestion_delay_s: `0.0`
- winner_retry_event_fraction: `0.0`
- winner_skipped_task_fraction: `0.244444`
- top10_place_congestion_delay_s_mean: `0.000724`
- top10_retry_event_fraction_mean: `0.001075`
- top10_skipped_task_fraction_mean: `0.24834`

## Coordination Summary

- winner_reservation_delay_s: `0.32627`
- winner_shared_zone_delay_s: `0.156254`
- winner_corridor_delay_s: `0.352332`
- winner_shared_zone_conflicts: `50`
- winner_corridor_conflicts: `79`
- winner_pick_zone_conflicts: `45`
- winner_place_zone_conflicts: `40`
- winner_blocked_release_events: `65`
- winner_shared_zone_occupied_fraction: `0.283995`
- winner_corridor_occupied_fraction: `0.097819`
- winner_scene_conditioned_conflicts: `79`
- winner_scene_detour_reservations: `45`
- top10_reservation_delay_s_mean: `0.233873`
- top10_corridor_conflicts_mean: `76.7`
- top10_scene_conditioned_conflicts_mean: `76.7`

## Motion Archetypes

- winner_selected_archetype: `arc_detour`
- `cartesian_multi_arm` selected archetype frequency: `{'brake_and_yield': 0.998383, 'direct_corridor': 0.001617}`
- `cartesian_multi_arm` non_direct_selection_rate_mean: `0.800065`
- `gantry_multi_head` selected archetype frequency: `{'brake_and_yield': 0.998009, 'direct_corridor': 0.001991}`
- `gantry_multi_head` non_direct_selection_rate_mean: `0.812126`
- `rod_link_grabber_array` selected archetype frequency: `{'arc_detour': 0.859898, 'brake_and_yield': 0.081726, 'vertical_first': 0.058376}`
- `rod_link_grabber_array` non_direct_selection_rate_mean: `0.850996`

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
- top10_scene_count_mean: `3.0`
- top10_coordination_scene_count_mean: `4.0`
- top10_generalized_scene_task_fraction_mean: `0.666667`
- top10_scene_detour_task_fraction_mean: `0.666667`
- top10_scene_obstacle_pressure_mean: `0.322673`
- top10_refinement_task_fraction_mean: `0.0`

## Execution Uncertainty

- execution_uncertainty_enabled: `True`
- winner_execution_perturbed_task_fraction: `0.755556`
- winner_execution_recovery_event_fraction: `0.066667`
- winner_execution_replan_event_fraction: `0.044444`
- winner_execution_failure_event_fraction: `0.0`
- winner_replanning_optimization_event_fraction: `0.422222`
- winner_replanning_optimization_selected_tier: `local_optimization`
- winner_execution_state_error_mean_m: `0.007144`
- winner_execution_latency_mean_s: `0.021396`
- top10_execution_perturbed_task_fraction_mean: `0.75166`
- top10_execution_recovery_event_fraction_mean: `0.110924`
- top10_execution_replan_event_fraction_mean: `0.072133`
- top10_execution_failure_event_fraction_mean: `0.0`
- top10_replanning_optimization_event_fraction_mean: `0.400535`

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
- candidate_runtime_per_task_s_top10_mean: `0.017848`
- candidate_runtime_per_scene_s_top10_mean: `0.413344`
- native_mode_fraction_top10: `1.0`
- benchmark_runtime_s: `118.642831`

## Deployment Realism

- winner_dominant_capex_driver: `mechanical_capex_cost`
- winner_dominant_complexity_driver: `controls_architecture_burden`
- winner_controls_capex_cost: `5130.0`
- winner_sensing_capex_cost: `2287.2`
- winner_commissioning_capex_cost: `7291.95`
- winner_controls_architecture_burden: `3.62`
- winner_sensing_instrumentation_burden: `2.7628`
- winner_commissioning_burden: `3.21008`
- winner_maintenance_burden: `3.166275`
- winner_integration_burden: `1.649639`
- top10_maintenance_burden_mean: `2.676453`
- top10_integration_burden_mean: `1.512061`

## Production Hardening

- candidate_runtime_budget_pass: `False`
- benchmark_runtime_budget_pass: `False`
- sensitivity_runtime_budget_pass: `True`
- benchmark_runtime_s: `118.642831`
- sensitivity_runtime_s: `0.158482`
- planner_iteration_count_mean: `142.5`
- occupancy_query_count_mean: `210.028571`
- conflict_resolution_count_mean: `58.228571`
- simplified_surrogate_term_fraction: `0.0`
- simplified_surrogate_weight_fraction: `0.0`
- runtime_budget_downgrade_applied: `False`
- remaining_surrogate_terms: `[]`

## Replay Artifacts

- `execution_failure_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\low_conflict\debug\execution_failure_replay.json`
- `failure_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\low_conflict\debug\failure_case_replay.json`
- `optimization_replan_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\low_conflict\debug\optimization_replan_replay.json`
- `refinement_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\low_conflict\debug\refinement_case_replay.json`
- `winner_execution_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\low_conflict\debug\winner_execution_replay.json`
- `winner_occupancy_conflict_trace`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\low_conflict\debug\winner_occupancy_conflict_trace.json`
- `winner_replay_manifest`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\low_conflict\debug\winner_replay_manifest.json`
- `winner_trajectory_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\low_conflict\debug\winner_trajectory_replay.json`

## Architecture Summary

- winner_genotype_id: `rod_triple_fastlane`
- winner_architecture_complexity_score: `8.9`
- winner_architecture_footprint_m3: `0.800128`
- winner_architecture_robustness_margin_min: `0.155556`
- winner_architecture_pareto_score: `-0.074898`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.3944`
- dominant_winner_family: `rod_link_grabber_array`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `60232.504417`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s51_g012_rod_triple_fastlane | rod_link_grabber_array | 51 | 2.0000 | 35906.0 | 12.879 | 0.3820 | -36537.5121 |
| 2 | s11_g012_rod_triple_fastlane | rod_link_grabber_array | 11 | 2.0000 | 35906.0 | 12.943 | 0.3976 | -37892.4588 |
| 3 | s51_g011_rod_dual_longstroke | rod_link_grabber_array | 51 | 1.8000 | 27274.8 | 8.822 | 0.3364 | -44538.9539 |
| 4 | s37_g012_rod_triple_fastlane | rod_link_grabber_array | 37 | 1.9333 | 35906.0 | 12.949 | 0.3903 | -44672.8696 |
| 5 | s73_g012_rod_triple_fastlane | rod_link_grabber_array | 73 | 1.9333 | 35906.0 | 12.944 | 0.4167 | -44829.5653 |
| 6 | s23_g012_rod_triple_fastlane | rod_link_grabber_array | 23 | 1.9333 | 35906.0 | 12.966 | 0.3912 | -44956.6078 |
| 7 | s11_g011_rod_dual_longstroke | rod_link_grabber_array | 11 | 1.8000 | 27274.8 | 8.877 | 0.3406 | -45694.8359 |
| 8 | s37_g011_rod_dual_longstroke | rod_link_grabber_array | 37 | 1.8000 | 27274.8 | 8.878 | 0.3395 | -45719.9378 |
| 9 | s23_g011_rod_dual_longstroke | rod_link_grabber_array | 23 | 1.8000 | 27274.8 | 8.883 | 0.3408 | -45783.1472 |
| 10 | s73_g011_rod_dual_longstroke | rod_link_grabber_array | 73 | 1.7667 | 27274.8 | 8.862 | 0.3372 | -48680.3498 |
| 11 | s11_g014_rod_rail_assist_dual | rod_link_grabber_array | 11 | 1.8333 | 31907.6 | 10.480 | 0.3581 | -48872.4166 |
| 12 | s51_g014_rod_rail_assist_dual | rod_link_grabber_array | 51 | 1.8000 | 31907.6 | 10.422 | 0.3578 | -51028.0345 |
| 13 | s23_g014_rod_rail_assist_dual | rod_link_grabber_array | 23 | 1.7667 | 31907.6 | 10.500 | 0.3644 | -55991.2486 |
| 14 | s37_g014_rod_rail_assist_dual | rod_link_grabber_array | 37 | 1.7667 | 31907.6 | 10.501 | 0.3635 | -56010.9355 |
| 15 | s73_g014_rod_rail_assist_dual | rod_link_grabber_array | 73 | 1.7333 | 31907.6 | 10.491 | 0.3615 | -59124.9914 |

## Top Candidate Per Family

- `rod_link_grabber_array`: `s51_g012_rod_triple_fastlane` (score `-36537.5121`, throughput `2.0000`, CapEx `35906.0`)
- `cartesian_multi_arm`: `s51_g002_cartesian_wide_clearance` (score `-128890.7975`, throughput `1.1333`, CapEx `29655.5`)
- `gantry_multi_head`: `s51_g005_gantry_compact_dual` (score `-193011.7179`, throughput `0.6000`, CapEx `16594.1`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-128890.7975`, throughput `1.1333`, CapEx `29655.5`
- Score margin vs global winner: `92353.2854`
- Nominal `cartesian_multi_arm` baseline: score `-131200.8187`, throughput `1.2000`, CapEx `35938.3`
- Score margin vs nominal baseline: `94663.3066`

## Sensitivity Summary

- Base winner family: `rod_link_grabber_array`
- Base regime label: `contested_but_subtarget`
- Interpretation: `Higher-rate scenarios are stress tests, not the primary benchmark objective.`
- Winner changed scenarios: `[]`
- `base`: winner `rod_link_grabber_array`, agreement `1.0`, regime `contested_but_subtarget`, margin vs nominal baseline `95082.424017`
- `throughput_target_x025`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `52776.765817`
- `throughput_target_x050`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `73176.777817`
- `throughput_target_x075`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `95082.424017`
- `observed_contested_regime`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `60232.504417`

## Feasibility Summary

- `cartesian_multi_arm`: feasible `25` / `25` (fraction `1.0`, second-stage pass `0`, second-stage reject `0`)
- `cartesian_multi_arm` geometry diagnostics: source_access `1.0`, destination_access `1.0`, corridor_overlap `1.0`, packaging_loss `0.25156`
- `gantry_multi_head`: feasible `20` / `25` (fraction `0.8`, second-stage pass `0`, second-stage reject `0`)
- `gantry_multi_head` geometry diagnostics: source_access `1.0`, destination_access `1.0`, corridor_overlap `1.0`, packaging_loss `0.0`
- `rod_link_grabber_array`: feasible `25` / `25` (fraction `1.0`, second-stage pass `0`, second-stage reject `0`)
- `rod_link_grabber_array` geometry diagnostics: source_access `1.0`, destination_access `1.0`, corridor_overlap `0.977778`, packaging_loss `0.0`
- max feasible fraction gap: `0.2`
- `gantry_multi_head` rejection reasons: `insufficient_source_access=5`

## Search Coverage

- `cartesian_multi_arm`: `20` searched catalog entries across seeds
- `gantry_multi_head`: `25` searched catalog entries across seeds
- `rod_link_grabber_array`: `25` searched catalog entries across seeds
