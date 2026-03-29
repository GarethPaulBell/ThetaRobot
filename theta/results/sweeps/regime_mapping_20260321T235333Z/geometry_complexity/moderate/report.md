# Theta Genotype Catalog Benchmark Report (theta_genotype_catalog_benchmark_v1)

- Run ID: `20260322T000558Z`
- Benchmark mode: `genotype_catalog`
- Seeds: `[11, 23, 37, 51, 73]`
- Scope: `This report reflects the enabled genotype catalog, not a broad family search.`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-37891.0126`
- top_score_stddev: `2783.260528`
- score_margin_vs_baseline_mean: `85000.52124`
- score_margin_vs_nominal_baseline_mean: `89904.041837`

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
- winner_attainment_fraction: `0.622222`
- top10_attainment_fraction_mean: `0.63`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.066667`
- winner_place_congestion_delay_s: `0.0`
- winner_retry_event_fraction: `0.0`
- winner_skipped_task_fraction: `0.333333`
- top10_place_congestion_delay_s_mean: `0.001098`
- top10_retry_event_fraction_mean: `0.001087`
- top10_skipped_task_fraction_mean: `0.33048`

## Coordination Summary

- winner_reservation_delay_s: `0.102175`
- winner_shared_zone_delay_s: `0.003939`
- winner_corridor_delay_s: `0.102175`
- winner_shared_zone_conflicts: `5`
- winner_corridor_conflicts: `59`
- winner_pick_zone_conflicts: `0`
- winner_place_zone_conflicts: `5`
- winner_blocked_release_events: `59`
- winner_shared_zone_occupied_fraction: `0.368381`
- winner_corridor_occupied_fraction: `0.130065`
- winner_scene_conditioned_conflicts: `59`
- winner_scene_detour_reservations: `30`
- top10_reservation_delay_s_mean: `0.17138`
- top10_corridor_conflicts_mean: `69.0`
- top10_scene_conditioned_conflicts_mean: `62.4`

## Motion Archetypes

- winner_selected_archetype: `arc_detour`
- `cartesian_multi_arm` selected archetype frequency: `{'brake_and_yield': 1.0}`
- `cartesian_multi_arm` non_direct_selection_rate_mean: `0.735616`
- `gantry_multi_head` selected archetype frequency: `{'brake_and_yield': 0.999282, 'direct_corridor': 0.000718}`
- `gantry_multi_head` non_direct_selection_rate_mean: `0.751613`
- `rod_link_grabber_array` selected archetype frequency: `{'arc_detour': 0.830819, 'brake_and_yield': 0.086746, 'vertical_first': 0.082435}`
- `rod_link_grabber_array` non_direct_selection_rate_mean: `0.801712`

## Evaluation Mode

- winner_evaluation_mode: `native_mode`
- native_mode_fraction_top10: `1.0`
- native_mode_count_top10: `10`

## Scene Coverage

- scene_realism_enabled: `True`
- configured_scene_variant_count: `3`
- configured_scene_presets: `['scene_base', 'cluttered_lane', 'asymmetric_lane']`
- max_tasks_per_scene: `4`
- generalized_geometry_configured: `True`
- winner_scene_count: `2`
- winner_coordination_scene_count: `3`
- winner_generalized_scene_task_fraction: `0.5`
- winner_scene_detour_task_fraction: `0.5`
- winner_scene_obstacle_pressure_mean: `0.248136`
- winner_refinement_task_fraction: `0.0`
- winner_refinement_selected_tier: `topology_only`
- top10_scene_count_mean: `2.0`
- top10_coordination_scene_count_mean: `3.0`
- top10_generalized_scene_task_fraction_mean: `0.5`
- top10_scene_detour_task_fraction_mean: `0.5`
- top10_scene_obstacle_pressure_mean: `0.239768`
- top10_refinement_task_fraction_mean: `0.0`

## Execution Uncertainty

- execution_uncertainty_enabled: `True`
- winner_execution_perturbed_task_fraction: `0.666667`
- winner_execution_recovery_event_fraction: `0.055556`
- winner_execution_replan_event_fraction: `0.022222`
- winner_execution_failure_event_fraction: `0.0`
- winner_replanning_optimization_event_fraction: `0.333333`
- winner_replanning_optimization_selected_tier: `local_optimization`
- winner_execution_state_error_mean_m: `0.006129`
- winner_execution_latency_mean_s: `0.017808`
- top10_execution_perturbed_task_fraction_mean: `0.66952`
- top10_execution_recovery_event_fraction_mean: `0.086233`
- top10_execution_replan_event_fraction_mean: `0.065762`
- top10_execution_failure_event_fraction_mean: `0.0`
- top10_replanning_optimization_event_fraction_mean: `0.350998`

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
- candidate_runtime_per_task_s_top10_mean: `0.015042`
- candidate_runtime_per_scene_s_top10_mean: `0.464344`
- native_mode_fraction_top10: `1.0`
- benchmark_runtime_s: `102.273377`

## Deployment Realism

- winner_dominant_capex_driver: `mechanical_capex_cost`
- winner_dominant_complexity_driver: `controls_architecture_burden`
- winner_controls_capex_cost: `4130.0`
- winner_sensing_capex_cost: `1652.4`
- winner_commissioning_capex_cost: `5603.37`
- winner_controls_architecture_burden: `2.4`
- winner_sensing_instrumentation_burden: `1.7976`
- winner_commissioning_burden: `2.188928`
- winner_maintenance_burden: `2.187026`
- winner_integration_burden: `1.120037`
- top10_maintenance_burden_mean: `2.675908`
- top10_integration_burden_mean: `1.385971`

## Production Hardening

- candidate_runtime_budget_pass: `False`
- benchmark_runtime_budget_pass: `False`
- sensitivity_runtime_budget_pass: `True`
- benchmark_runtime_s: `102.273377`
- sensitivity_runtime_s: `0.150842`
- planner_iteration_count_mean: `106.285714`
- occupancy_query_count_mean: `191.071429`
- conflict_resolution_count_mean: `58.314286`
- simplified_surrogate_term_fraction: `0.0`
- simplified_surrogate_weight_fraction: `0.0`
- runtime_budget_downgrade_applied: `False`
- remaining_surrogate_terms: `[]`

## Replay Artifacts

- `execution_failure_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\moderate\debug\execution_failure_replay.json`
- `failure_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\moderate\debug\failure_case_replay.json`
- `optimization_replan_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\moderate\debug\optimization_replan_replay.json`
- `refinement_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\moderate\debug\refinement_case_replay.json`
- `winner_execution_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\moderate\debug\winner_execution_replay.json`
- `winner_occupancy_conflict_trace`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\moderate\debug\winner_occupancy_conflict_trace.json`
- `winner_replay_manifest`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\moderate\debug\winner_replay_manifest.json`
- `winner_trajectory_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\moderate\debug\winner_trajectory_replay.json`

## Architecture Summary

- winner_genotype_id: `rod_dual_longstroke`
- winner_architecture_complexity_score: `6.15`
- winner_architecture_footprint_m3: `0.602`
- winner_architecture_robustness_margin_min: `0.222222`
- winner_architecture_pareto_score: `0.350771`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.4056`
- dominant_winner_family: `rod_link_grabber_array`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `56723.674157`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s51_g011_rod_dual_longstroke | rod_link_grabber_array | 51 | 1.8667 | 27274.8 | 8.667 | 0.2947 | -34386.5923 |
| 2 | s11_g012_rod_triple_fastlane | rod_link_grabber_array | 11 | 2.0000 | 35906.0 | 12.831 | 0.3965 | -35740.7640 |
| 3 | s37_g012_rod_triple_fastlane | rod_link_grabber_array | 37 | 1.9667 | 35906.0 | 12.827 | 0.2910 | -37904.7675 |
| 4 | s23_g012_rod_triple_fastlane | rod_link_grabber_array | 23 | 1.9667 | 35906.0 | 12.835 | 0.3847 | -38991.2922 |
| 5 | s11_g011_rod_dual_longstroke | rod_link_grabber_array | 11 | 1.8333 | 27274.8 | 8.726 | 0.3035 | -39029.0777 |
| 6 | s51_g012_rod_triple_fastlane | rod_link_grabber_array | 51 | 1.9333 | 35906.0 | 12.810 | 0.2536 | -40785.3070 |
| 7 | s73_g012_rod_triple_fastlane | rod_link_grabber_array | 73 | 1.9333 | 35906.0 | 12.840 | 0.3798 | -42431.6470 |
| 8 | s73_g011_rod_dual_longstroke | rod_link_grabber_array | 73 | 1.8000 | 27274.8 | 8.730 | 0.3037 | -42459.0185 |
| 9 | s23_g011_rod_dual_longstroke | rod_link_grabber_array | 23 | 1.8000 | 27274.8 | 8.731 | 0.3072 | -42473.5358 |
| 10 | s37_g011_rod_dual_longstroke | rod_link_grabber_array | 37 | 1.8000 | 27274.8 | 8.740 | 0.3074 | -42663.3671 |
| 11 | s51_g014_rod_rail_assist_dual | rod_link_grabber_array | 51 | 1.8333 | 31907.6 | 10.297 | 0.3205 | -44865.5221 |
| 12 | s11_g014_rod_rail_assist_dual | rod_link_grabber_array | 11 | 1.8333 | 31907.6 | 10.331 | 0.3192 | -45575.2504 |
| 13 | s73_g014_rod_rail_assist_dual | rod_link_grabber_array | 73 | 1.7667 | 31907.6 | 10.349 | 0.3264 | -52672.6993 |
| 14 | s37_g014_rod_rail_assist_dual | rod_link_grabber_array | 37 | 1.7667 | 31907.6 | 10.367 | 0.3315 | -53048.3365 |
| 15 | s23_g014_rod_rail_assist_dual | rod_link_grabber_array | 23 | 1.7667 | 31907.6 | 10.375 | 0.3296 | -53165.5534 |

## Top Candidate Per Family

- `rod_link_grabber_array`: `s51_g011_rod_dual_longstroke` (score `-34386.5923`, throughput `1.8667`, CapEx `27274.8`)
- `cartesian_multi_arm`: `s51_g002_cartesian_wide_clearance` (score `-119279.3125`, throughput `1.1667`, CapEx `29655.5`)
- `gantry_multi_head`: `s51_g005_gantry_compact_dual` (score `-179096.6367`, throughput `0.6000`, CapEx `16594.1`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-119279.3125`, throughput `1.1667`, CapEx `29655.5`
- Score margin vs global winner: `84892.7202`
- Nominal `cartesian_multi_arm` baseline: score `-122937.5428`, throughput `1.2333`, CapEx `35938.3`
- Score margin vs nominal baseline: `88550.9505`

## Sensitivity Summary

- Base winner family: `rod_link_grabber_array`
- Base regime label: `contested_but_subtarget`
- Interpretation: `Higher-rate scenarios are stress tests, not the primary benchmark objective.`
- Winner changed scenarios: `[]`
- `base`: winner `rod_link_grabber_array`, agreement `1.0`, regime `contested_but_subtarget`, margin vs nominal baseline `89904.041837`
- `throughput_target_x025`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `49592.744157`
- `throughput_target_x050`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `68392.736157`
- `throughput_target_x075`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `89904.041837`
- `observed_contested_regime`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `56723.674157`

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
