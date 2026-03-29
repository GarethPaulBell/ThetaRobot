# Theta Genotype Catalog Benchmark Report (theta_genotype_catalog_benchmark_v1)

- Run ID: `20260322T001401Z`
- Benchmark mode: `genotype_catalog`
- Seeds: `[11, 23, 37, 51, 73]`
- Scope: `This report reflects the enabled genotype catalog, not a broad family search.`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-48916.08884`
- top_score_stddev: `3064.328665`
- score_margin_vs_baseline_mean: `82760.94744`
- score_margin_vs_nominal_baseline_mean: `86094.690697`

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
- winner_attainment_fraction: `0.6`
- top10_attainment_fraction_mean: `0.596667`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.11828`
- winner_place_congestion_delay_s: `0.004839`
- winner_retry_event_fraction: `0.0`
- winner_skipped_task_fraction: `0.247312`
- top10_place_congestion_delay_s_mean: `0.014857`
- top10_retry_event_fraction_mean: `0.0`
- top10_skipped_task_fraction_mean: `0.24834`

## Coordination Summary

- winner_reservation_delay_s: `0.123542`
- winner_shared_zone_delay_s: `0.007032`
- winner_corridor_delay_s: `0.123542`
- winner_shared_zone_conflicts: `6`
- winner_corridor_conflicts: `68`
- winner_pick_zone_conflicts: `0`
- winner_place_zone_conflicts: `6`
- winner_blocked_release_events: `68`
- winner_shared_zone_occupied_fraction: `0.442708`
- winner_corridor_occupied_fraction: `0.151418`
- winner_scene_conditioned_conflicts: `68`
- winner_scene_detour_reservations: `46`
- top10_reservation_delay_s_mean: `0.178018`
- top10_corridor_conflicts_mean: `71.7`
- top10_scene_conditioned_conflicts_mean: `71.7`

## Motion Archetypes

- winner_selected_archetype: `arc_detour`
- `cartesian_multi_arm` selected archetype frequency: `{'brake_and_yield': 1.0}`
- `cartesian_multi_arm` non_direct_selection_rate_mean: `0.801328`
- `gantry_multi_head` selected archetype frequency: `{'brake_and_yield': 0.998009, 'direct_corridor': 0.001991}`
- `gantry_multi_head` non_direct_selection_rate_mean: `0.812155`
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
- winner_scene_obstacle_pressure_mean: `0.331947`
- winner_refinement_task_fraction: `0.0`
- winner_refinement_selected_tier: `topology_only`
- top10_scene_count_mean: `3.0`
- top10_coordination_scene_count_mean: `4.0`
- top10_generalized_scene_task_fraction_mean: `0.666667`
- top10_scene_detour_task_fraction_mean: `0.666667`
- top10_scene_obstacle_pressure_mean: `0.35309`
- top10_refinement_task_fraction_mean: `0.0`

## Execution Uncertainty

- execution_uncertainty_enabled: `True`
- winner_execution_perturbed_task_fraction: `0.752688`
- winner_execution_recovery_event_fraction: `0.064516`
- winner_execution_replan_event_fraction: `0.043011`
- winner_execution_failure_event_fraction: `0.0`
- winner_replanning_optimization_event_fraction: `0.376344`
- winner_replanning_optimization_selected_tier: `local_optimization`
- winner_execution_state_error_mean_m: `0.006474`
- winner_execution_latency_mean_s: `0.023177`
- top10_execution_perturbed_task_fraction_mean: `0.75166`
- top10_execution_recovery_event_fraction_mean: `0.099294`
- top10_execution_replan_event_fraction_mean: `0.079943`
- top10_execution_failure_event_fraction_mean: `0.0`
- top10_replanning_optimization_event_fraction_mean: `0.364959`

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
- candidate_runtime_per_task_s_top10_mean: `0.01761`
- candidate_runtime_per_scene_s_top10_mean: `0.407591`
- native_mode_fraction_top10: `1.0`
- benchmark_runtime_s: `116.698121`

## Deployment Realism

- winner_dominant_capex_driver: `mechanical_capex_cost`
- winner_dominant_complexity_driver: `controls_architecture_burden`
- winner_controls_capex_cost: `4130.0`
- winner_sensing_capex_cost: `1652.4`
- winner_commissioning_capex_cost: `5603.37`
- winner_controls_architecture_burden: `2.4`
- winner_sensing_instrumentation_burden: `1.7976`
- winner_commissioning_burden: `2.188928`
- winner_maintenance_burden: `2.186462`
- winner_integration_burden: `1.303164`
- top10_maintenance_burden_mean: `2.578786`
- top10_integration_burden_mean: `1.397703`

## Production Hardening

- candidate_runtime_budget_pass: `False`
- benchmark_runtime_budget_pass: `False`
- sensitivity_runtime_budget_pass: `True`
- benchmark_runtime_s: `116.698121`
- sensitivity_runtime_s: `0.16307`
- planner_iteration_count_mean: `142.5`
- occupancy_query_count_mean: `210.414286`
- conflict_resolution_count_mean: `58.085714`
- simplified_surrogate_term_fraction: `0.0`
- simplified_surrogate_weight_fraction: `0.0`
- runtime_budget_downgrade_applied: `False`
- remaining_surrogate_terms: `[]`

## Replay Artifacts

- `execution_failure_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\stressed\debug\execution_failure_replay.json`
- `failure_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\stressed\debug\failure_case_replay.json`
- `optimization_replan_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\stressed\debug\optimization_replan_replay.json`
- `refinement_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\stressed\debug\refinement_case_replay.json`
- `winner_execution_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\stressed\debug\winner_execution_replay.json`
- `winner_occupancy_conflict_trace`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\stressed\debug\winner_occupancy_conflict_trace.json`
- `winner_replay_manifest`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\stressed\debug\winner_replay_manifest.json`
- `winner_trajectory_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\coordination_density\stressed\debug\winner_trajectory_replay.json`

## Architecture Summary

- winner_genotype_id: `rod_dual_longstroke`
- winner_architecture_complexity_score: `6.15`
- winner_architecture_footprint_m3: `0.602`
- winner_architecture_robustness_margin_min: `0.222222`
- winner_architecture_pareto_score: `0.247684`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.379`
- dominant_winner_family: `rod_link_grabber_array`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `57137.311217`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s23_g011_rod_dual_longstroke | rod_link_grabber_array | 23 | 1.8000 | 27274.8 | 8.850 | 0.3351 | -45081.1232 |
| 2 | s11_g011_rod_dual_longstroke | rod_link_grabber_array | 11 | 1.8000 | 27274.8 | 8.885 | 0.3381 | -45828.7961 |
| 3 | s73_g011_rod_dual_longstroke | rod_link_grabber_array | 73 | 1.7667 | 27274.8 | 8.887 | 0.3413 | -49222.2410 |
| 4 | s51_g012_rod_triple_fastlane | rod_link_grabber_array | 51 | 1.8667 | 35906.0 | 12.957 | 0.4013 | -51619.1407 |
| 5 | s51_g011_rod_dual_longstroke | rod_link_grabber_array | 51 | 1.7333 | 27274.8 | 8.853 | 0.3404 | -51867.7701 |
| 6 | s11_g014_rod_rail_assist_dual | rod_link_grabber_array | 11 | 1.8000 | 31907.6 | 10.504 | 0.3628 | -52733.5897 |
| 7 | s37_g011_rod_dual_longstroke | rod_link_grabber_array | 37 | 1.7333 | 27274.8 | 8.898 | 0.3427 | -52829.1432 |
| 8 | s37_g012_rod_triple_fastlane | rod_link_grabber_array | 37 | 1.8667 | 35906.0 | 13.018 | 0.4158 | -52978.2202 |
| 9 | s23_g014_rod_rail_assist_dual | rod_link_grabber_array | 23 | 1.7667 | 31907.6 | 10.481 | 0.3612 | -55567.8685 |
| 10 | s73_g014_rod_rail_assist_dual | rod_link_grabber_array | 73 | 1.7667 | 31907.6 | 10.485 | 0.3589 | -55637.0059 |
| 11 | s73_g012_rod_triple_fastlane | rod_link_grabber_array | 73 | 1.8333 | 35906.0 | 13.006 | 0.3960 | -55872.0605 |
| 12 | s37_g014_rod_rail_assist_dual | rod_link_grabber_array | 37 | 1.7667 | 31907.6 | 10.509 | 0.3674 | -56186.4124 |
| 13 | s51_g014_rod_rail_assist_dual | rod_link_grabber_array | 51 | 1.7333 | 31907.6 | 10.468 | 0.3635 | -58678.1984 |
| 14 | s23_g012_rod_triple_fastlane | rod_link_grabber_array | 23 | 1.8000 | 35906.0 | 13.011 | 0.4098 | -59468.4275 |
| 15 | s11_g012_rod_triple_fastlane | rod_link_grabber_array | 11 | 1.7333 | 35906.0 | 13.077 | 0.4170 | -67540.4445 |

## Top Candidate Per Family

- `rod_link_grabber_array`: `s23_g011_rod_dual_longstroke` (score `-45081.1232`, throughput `1.8000`, CapEx `27274.8`)
- `cartesian_multi_arm`: `s73_g002_cartesian_wide_clearance` (score `-129954.2408`, throughput `1.1333`, CapEx `29655.5`)
- `gantry_multi_head`: `s51_g005_gantry_compact_dual` (score `-193554.9402`, throughput `0.6000`, CapEx `16594.1`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-129954.2408`, throughput `1.1333`, CapEx `29655.5`
- Score margin vs global winner: `84873.1176`
- Nominal `cartesian_multi_arm` baseline: score `-131785.6345`, throughput `1.2000`, CapEx `35938.3`
- Score margin vs nominal baseline: `86704.5113`

## Sensitivity Summary

- Base winner family: `rod_link_grabber_array`
- Base regime label: `contested_but_subtarget`
- Interpretation: `Higher-rate scenarios are stress tests, not the primary benchmark objective.`
- Winner changed scenarios: `[]`
- `base`: winner `rod_link_grabber_array`, agreement `1.0`, regime `contested_but_subtarget`, margin vs nominal baseline `86094.690697`
- `throughput_target_x025`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `50444.984817`
- `throughput_target_x050`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `70044.968817`
- `throughput_target_x075`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `86094.690697`
- `observed_contested_regime`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `57137.311217`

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
