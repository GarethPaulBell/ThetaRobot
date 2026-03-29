# Theta Genotype Catalog Benchmark Report (theta_genotype_catalog_benchmark_v1)

- Run ID: `20260321T235705Z`
- Benchmark mode: `genotype_catalog`
- Seeds: `[11, 23, 37, 51, 73]`
- Scope: `This report reflects the enabled genotype catalog, not a broad family search.`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-107859.24318`
- top_score_stddev: `3159.476229`
- score_margin_vs_baseline_mean: `97584.97292`
- score_margin_vs_nominal_baseline_mean: `100547.456957`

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
- target_fruit_per_s: `4.0`
- winner_attainment_fraction: `0.5`
- top10_attainment_fraction_mean: `0.470833`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.07438`
- winner_place_congestion_delay_s: `0.002252`
- winner_retry_event_fraction: `0.0`
- winner_skipped_task_fraction: `0.247934`
- top10_place_congestion_delay_s_mean: `0.00048`
- top10_retry_event_fraction_mean: `0.001613`
- top10_skipped_task_fraction_mean: `0.249574`

## Coordination Summary

- winner_reservation_delay_s: `0.37323`
- winner_shared_zone_delay_s: `0.196558`
- winner_corridor_delay_s: `0.411324`
- winner_shared_zone_conflicts: `78`
- winner_corridor_conflicts: `118`
- winner_pick_zone_conflicts: `71`
- winner_place_zone_conflicts: `62`
- winner_blocked_release_events: `93`
- winner_shared_zone_occupied_fraction: `0.389028`
- winner_corridor_occupied_fraction: `0.131596`
- winner_scene_conditioned_conflicts: `118`
- winner_scene_detour_reservations: `60`
- top10_reservation_delay_s_mean: `0.252363`
- top10_corridor_conflicts_mean: `106.4`
- top10_scene_conditioned_conflicts_mean: `106.4`

## Motion Archetypes

- winner_selected_archetype: `arc_detour`
- `cartesian_multi_arm` selected archetype frequency: `{'brake_and_yield': 0.999594, 'direct_corridor': 0.000406}`
- `cartesian_multi_arm` non_direct_selection_rate_mean: `0.800661`
- `gantry_multi_head` selected archetype frequency: `{'brake_and_yield': 0.999, 'direct_corridor': 0.001}`
- `gantry_multi_head` non_direct_selection_rate_mean: `0.812607`
- `rod_link_grabber_array` selected archetype frequency: `{'arc_detour': 0.861239, 'brake_and_yield': 0.080275, 'vertical_first': 0.058486}`
- `rod_link_grabber_array` non_direct_selection_rate_mean: `0.850736`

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
- top10_scene_obstacle_pressure_mean: `0.322672`
- top10_refinement_task_fraction_mean: `0.0`

## Execution Uncertainty

- execution_uncertainty_enabled: `True`
- winner_execution_perturbed_task_fraction: `0.752066`
- winner_execution_recovery_event_fraction: `0.090909`
- winner_execution_replan_event_fraction: `0.066116`
- winner_execution_failure_event_fraction: `0.0`
- winner_replanning_optimization_event_fraction: `0.528926`
- winner_replanning_optimization_selected_tier: `local_optimization`
- winner_execution_state_error_mean_m: `0.007146`
- winner_execution_latency_mean_s: `0.022278`
- top10_execution_perturbed_task_fraction_mean: `0.751226`
- top10_execution_recovery_event_fraction_mean: `0.096687`
- top10_execution_replan_event_fraction_mean: `0.068241`
- top10_execution_failure_event_fraction_mean: `0.0008`
- top10_replanning_optimization_event_fraction_mean: `0.422048`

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
- candidate_runtime_per_task_s_top10_mean: `0.01891`
- candidate_runtime_per_scene_s_top10_mean: `0.58171`
- native_mode_fraction_top10: `1.0`
- benchmark_runtime_s: `157.468073`

## Deployment Realism

- winner_dominant_capex_driver: `mechanical_capex_cost`
- winner_dominant_complexity_driver: `controls_architecture_burden`
- winner_controls_capex_cost: `5130.0`
- winner_sensing_capex_cost: `2287.2`
- winner_commissioning_capex_cost: `7291.95`
- winner_controls_architecture_burden: `3.62`
- winner_sensing_instrumentation_burden: `2.7628`
- winner_commissioning_burden: `3.21008`
- winner_maintenance_burden: `3.168061`
- winner_integration_burden: `2.017387`
- top10_maintenance_burden_mean: `2.676691`
- top10_integration_burden_mean: `1.863114`

## Production Hardening

- candidate_runtime_budget_pass: `False`
- benchmark_runtime_budget_pass: `False`
- sensitivity_runtime_budget_pass: `True`
- benchmark_runtime_s: `157.468073`
- sensitivity_runtime_s: `0.152742`
- planner_iteration_count_mean: `142.5`
- occupancy_query_count_mean: `280.042857`
- conflict_resolution_count_mean: `78.371429`
- simplified_surrogate_term_fraction: `0.0`
- simplified_surrogate_weight_fraction: `0.0`
- runtime_budget_downgrade_applied: `False`
- remaining_surrogate_terms: `[]`

## Replay Artifacts

- `execution_failure_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\above_target\debug\execution_failure_replay.json`
- `failure_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\above_target\debug\failure_case_replay.json`
- `optimization_replan_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\above_target\debug\optimization_replan_replay.json`
- `refinement_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\above_target\debug\refinement_case_replay.json`
- `winner_execution_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\above_target\debug\winner_execution_replay.json`
- `winner_occupancy_conflict_trace`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\above_target\debug\winner_occupancy_conflict_trace.json`
- `winner_replay_manifest`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\above_target\debug\winner_replay_manifest.json`
- `winner_trajectory_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\above_target\debug\winner_trajectory_replay.json`

## Architecture Summary

- winner_genotype_id: `rod_triple_fastlane`
- winner_architecture_complexity_score: `8.9`
- winner_architecture_footprint_m3: `0.800128`
- winner_architecture_robustness_margin_min: `0.155556`
- winner_architecture_pareto_score: `-0.124072`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.3923`
- dominant_winner_family: `rod_link_grabber_array`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `64834.382037`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s51_g012_rod_triple_fastlane | rod_link_grabber_array | 51 | 2.0000 | 35906.0 | 13.249 | 0.4366 | -104333.4138 |
| 2 | s73_g012_rod_triple_fastlane | rod_link_grabber_array | 73 | 2.0000 | 35906.0 | 13.253 | 0.4426 | -104475.2004 |
| 3 | s51_g011_rod_dual_longstroke | rod_link_grabber_array | 51 | 1.8667 | 27274.8 | 9.164 | 0.3668 | -104936.1865 |
| 4 | s23_g012_rod_triple_fastlane | rod_link_grabber_array | 23 | 1.9667 | 35906.0 | 13.263 | 0.4463 | -108090.3237 |
| 5 | s37_g011_rod_dual_longstroke | rod_link_grabber_array | 37 | 1.8333 | 27274.8 | 9.239 | 0.3710 | -109843.7027 |
| 6 | s11_g012_rod_triple_fastlane | rod_link_grabber_array | 11 | 1.9333 | 35906.0 | 13.313 | 0.4561 | -112553.5753 |
| 7 | s73_g011_rod_dual_longstroke | rod_link_grabber_array | 73 | 1.8000 | 27274.8 | 9.229 | 0.3712 | -112985.4335 |
| 8 | s37_g012_rod_triple_fastlane | rod_link_grabber_array | 37 | 1.9000 | 35906.0 | 13.307 | 0.4362 | -115544.0137 |
| 9 | s23_g011_rod_dual_longstroke | rod_link_grabber_array | 23 | 1.7667 | 27274.8 | 9.230 | 0.3679 | -116306.8682 |
| 10 | s11_g011_rod_dual_longstroke | rod_link_grabber_array | 11 | 1.7667 | 27274.8 | 9.268 | 0.3723 | -117114.2306 |
| 11 | s51_g014_rod_rail_assist_dual | rod_link_grabber_array | 51 | 1.8000 | 31907.6 | 10.812 | 0.3947 | -119128.1560 |
| 12 | s23_g014_rod_rail_assist_dual | rod_link_grabber_array | 23 | 1.8000 | 31907.6 | 10.840 | 0.3953 | -119693.2735 |
| 13 | s37_g014_rod_rail_assist_dual | rod_link_grabber_array | 37 | 1.8000 | 31907.6 | 10.868 | 0.3953 | -120278.1091 |
| 14 | s73_g014_rod_rail_assist_dual | rod_link_grabber_array | 73 | 1.7667 | 31907.6 | 10.863 | 0.3973 | -123532.7134 |
| 15 | s11_g014_rod_rail_assist_dual | rod_link_grabber_array | 11 | 1.7333 | 31907.6 | 10.886 | 0.3968 | -127339.6766 |

## Top Candidate Per Family

- `rod_link_grabber_array`: `s51_g012_rod_triple_fastlane` (score `-104333.4138`, throughput `2.0000`, CapEx `35906.0`)
- `cartesian_multi_arm`: `s51_g002_cartesian_wide_clearance` (score `-201476.2310`, throughput `1.1333`, CapEx `29655.5`)
- `gantry_multi_head`: `s51_g005_gantry_compact_dual` (score `-274943.7819`, throughput `0.6000`, CapEx `16594.1`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-201476.2310`, throughput `1.1333`, CapEx `29655.5`
- Score margin vs global winner: `97142.8172`
- Nominal `cartesian_multi_arm` baseline: score `-206810.8816`, throughput `1.1667`, CapEx `35938.3`
- Score margin vs nominal baseline: `102477.4678`

## Sensitivity Summary

- Base winner family: `rod_link_grabber_array`
- Base regime label: `infeasible_regime_ranking`
- Interpretation: `Higher-rate scenarios are stress tests, not the primary benchmark objective.`
- Winner changed scenarios: `[]`
- `base`: winner `rod_link_grabber_array`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `100547.456957`
- `throughput_target_x025`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `57369.419837`
- `throughput_target_x050`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `100547.456957`
- `throughput_target_x075`: winner `rod_link_grabber_array`, agreement `1.0`, regime `contested_but_subtarget`, margin vs nominal baseline `100547.456957`
- `observed_contested_regime`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `64834.382037`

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
