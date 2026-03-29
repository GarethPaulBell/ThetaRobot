# Theta Genotype Catalog Benchmark Report (theta_genotype_catalog_benchmark_v1)

- Run ID: `20260321T235952Z`
- Benchmark mode: `genotype_catalog`
- Seeds: `[11, 23, 37, 51, 73]`
- Scope: `This report reflects the enabled genotype catalog, not a broad family search.`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-374426.83218`
- top_score_stddev: `1700.129095`
- score_margin_vs_baseline_mean: `114529.54815`
- score_margin_vs_nominal_baseline_mean: `115574.842017`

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
- target_fruit_per_s: `8.0`
- winner_attainment_fraction: `0.25`
- top10_attainment_fraction_mean: `0.23875`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.118852`
- winner_place_congestion_delay_s: `0.00155`
- winner_retry_event_fraction: `0.0`
- winner_skipped_task_fraction: `0.25`
- top10_place_congestion_delay_s_mean: `0.000442`
- top10_retry_event_fraction_mean: `0.000407`
- top10_skipped_task_fraction_mean: `0.249389`

## Coordination Summary

- winner_reservation_delay_s: `0.373085`
- winner_shared_zone_delay_s: `0.19678`
- winner_corridor_delay_s: `0.412108`
- winner_shared_zone_conflicts: `160`
- winner_corridor_conflicts: `247`
- winner_pick_zone_conflicts: `144`
- winner_place_zone_conflicts: `110`
- winner_blocked_release_events: `207`
- winner_shared_zone_occupied_fraction: `0.782234`
- winner_corridor_occupied_fraction: `0.265235`
- winner_scene_conditioned_conflicts: `247`
- winner_scene_detour_reservations: `122`
- top10_reservation_delay_s_mean: `0.252012`
- top10_corridor_conflicts_mean: `214.7`
- top10_scene_conditioned_conflicts_mean: `214.7`

## Motion Archetypes

- winner_selected_archetype: `arc_detour`
- `cartesian_multi_arm` selected archetype frequency: `{'brake_and_yield': 0.999796, 'direct_corridor': 0.000204}`
- `cartesian_multi_arm` non_direct_selection_rate_mean: `0.800326`
- `gantry_multi_head` selected archetype frequency: `{'brake_and_yield': 0.999248, 'direct_corridor': 0.000752}`
- `gantry_multi_head` non_direct_selection_rate_mean: `0.812343`
- `rod_link_grabber_array` selected archetype frequency: `{'arc_detour': 0.861798, 'brake_and_yield': 0.079548, 'vertical_first': 0.058654}`
- `rod_link_grabber_array` non_direct_selection_rate_mean: `0.850366`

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
- winner_execution_perturbed_task_fraction: `0.75`
- winner_execution_recovery_event_fraction: `0.106557`
- winner_execution_replan_event_fraction: `0.069672`
- winner_execution_failure_event_fraction: `0.0`
- winner_replanning_optimization_event_fraction: `0.45082`
- winner_replanning_optimization_selected_tier: `local_optimization`
- winner_execution_state_error_mean_m: `0.006992`
- winner_execution_latency_mean_s: `0.023081`
- top10_execution_perturbed_task_fraction_mean: `0.750611`
- top10_execution_recovery_event_fraction_mean: `0.108883`
- top10_execution_replan_event_fraction_mean: `0.071748`
- top10_execution_failure_event_fraction_mean: `0.0`
- top10_replanning_optimization_event_fraction_mean: `0.413994`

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
- candidate_runtime_per_task_s_top10_mean: `0.018388`
- candidate_runtime_per_scene_s_top10_mean: `1.127931`
- native_mode_fraction_top10: `1.0`
- benchmark_runtime_s: `314.923214`

## Deployment Realism

- winner_dominant_capex_driver: `mechanical_capex_cost`
- winner_dominant_complexity_driver: `controls_architecture_burden`
- winner_controls_capex_cost: `5130.0`
- winner_sensing_capex_cost: `2287.2`
- winner_commissioning_capex_cost: `7291.95`
- winner_controls_architecture_burden: `3.62`
- winner_sensing_instrumentation_burden: `2.7628`
- winner_commissioning_burden: `3.21008`
- winner_maintenance_burden: `3.168`
- winner_integration_burden: `3.366544`
- top10_maintenance_burden_mean: `2.67705`
- top10_integration_burden_mean: `3.278387`

## Production Hardening

- candidate_runtime_budget_pass: `False`
- benchmark_runtime_budget_pass: `False`
- sensitivity_runtime_budget_pass: `True`
- benchmark_runtime_s: `314.923214`
- sensitivity_runtime_s: `0.173301`
- planner_iteration_count_mean: `142.5`
- occupancy_query_count_mean: `559.085714`
- conflict_resolution_count_mean: `157.171429`
- simplified_surrogate_term_fraction: `0.0`
- simplified_surrogate_weight_fraction: `0.0`
- runtime_budget_downgrade_applied: `False`
- remaining_surrogate_terms: `[]`

## Replay Artifacts

- `execution_failure_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\stressed\debug\execution_failure_replay.json`
- `failure_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\stressed\debug\failure_case_replay.json`
- `optimization_replan_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\stressed\debug\optimization_replan_replay.json`
- `refinement_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\stressed\debug\refinement_case_replay.json`
- `winner_execution_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\stressed\debug\winner_execution_replay.json`
- `winner_occupancy_conflict_trace`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\stressed\debug\winner_occupancy_conflict_trace.json`
- `winner_replay_manifest`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\stressed\debug\winner_replay_manifest.json`
- `winner_trajectory_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\stressed\debug\winner_trajectory_replay.json`

## Architecture Summary

- winner_genotype_id: `rod_triple_fastlane`
- winner_architecture_complexity_score: `8.9`
- winner_architecture_footprint_m3: `0.800128`
- winner_architecture_robustness_margin_min: `0.155556`
- winner_architecture_pareto_score: `-0.230177`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.4182`
- dominant_winner_family: `rod_link_grabber_array`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `78987.973837`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s51_g012_rod_triple_fastlane | rod_link_grabber_array | 51 | 2.0000 | 35906.0 | 14.598 | 0.5545 | -372311.2629 |
| 2 | s37_g012_rod_triple_fastlane | rod_link_grabber_array | 37 | 2.0000 | 35906.0 | 14.644 | 0.5572 | -373291.7652 |
| 3 | s11_g012_rod_triple_fastlane | rod_link_grabber_array | 11 | 2.0000 | 35906.0 | 14.657 | 0.5631 | -373655.1609 |
| 4 | s73_g012_rod_triple_fastlane | rod_link_grabber_array | 73 | 1.9667 | 35906.0 | 14.632 | 0.5558 | -376397.8068 |
| 5 | s23_g012_rod_triple_fastlane | rod_link_grabber_array | 23 | 1.9667 | 35906.0 | 14.638 | 0.5524 | -376478.1651 |
| 6 | s37_g011_rod_dual_longstroke | rod_link_grabber_array | 37 | 1.8667 | 27274.8 | 10.711 | 0.4786 | -376774.4335 |
| 7 | s23_g011_rod_dual_longstroke | rod_link_grabber_array | 23 | 1.8333 | 27274.8 | 10.683 | 0.4791 | -379587.0734 |
| 8 | s73_g011_rod_dual_longstroke | rod_link_grabber_array | 73 | 1.8333 | 27274.8 | 10.688 | 0.4779 | -379706.0762 |
| 9 | s11_g011_rod_dual_longstroke | rod_link_grabber_array | 11 | 1.8333 | 27274.8 | 10.701 | 0.4752 | -379900.7048 |
| 10 | s51_g011_rod_dual_longstroke | rod_link_grabber_array | 51 | 1.8000 | 27274.8 | 10.719 | 0.4795 | -383653.8356 |
| 11 | s73_g014_rod_rail_assist_dual | rod_link_grabber_array | 73 | 1.8333 | 31907.6 | 12.293 | 0.4999 | -386300.8120 |
| 12 | s23_g014_rod_rail_assist_dual | rod_link_grabber_array | 23 | 1.8333 | 31907.6 | 12.313 | 0.5016 | -386707.4575 |
| 13 | s37_g014_rod_rail_assist_dual | rod_link_grabber_array | 37 | 1.8333 | 31907.6 | 12.343 | 0.5035 | -387268.9018 |
| 14 | s11_g014_rod_rail_assist_dual | rod_link_grabber_array | 11 | 1.8333 | 31907.6 | 12.356 | 0.5005 | -387549.6826 |
| 15 | s51_g014_rod_rail_assist_dual | rod_link_grabber_array | 51 | 1.8000 | 31907.6 | 12.314 | 0.5030 | -390065.3818 |

## Top Candidate Per Family

- `rod_link_grabber_array`: `s51_g012_rod_triple_fastlane` (score `-372311.2629`, throughput `2.0000`, CapEx `35906.0`)
- `cartesian_multi_arm`: `s37_g000_cartesian_baseline_nominal` (score `-485922.4921`, throughput `1.2333`, CapEx `35938.3`)
- `gantry_multi_head`: `s73_g005_gantry_compact_dual` (score `-607433.7720`, throughput `0.6000`, CapEx `16594.1`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-485922.4921`, throughput `1.2333`, CapEx `35938.3`
- Score margin vs global winner: `113611.2292`
- Nominal `cartesian_multi_arm` baseline: score `-485922.4921`, throughput `1.2333`, CapEx `35938.3`
- Score margin vs nominal baseline: `113611.2292`

## Sensitivity Summary

- Base winner family: `rod_link_grabber_array`
- Base regime label: `infeasible_regime_ranking`
- Interpretation: `Higher-rate scenarios are stress tests, not the primary benchmark objective.`
- Winner changed scenarios: `[]`
- `base`: winner `rod_link_grabber_array`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `115574.842017`
- `throughput_target_x025`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `115574.842017`
- `throughput_target_x050`: winner `rod_link_grabber_array`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `115574.842017`
- `throughput_target_x075`: winner `rod_link_grabber_array`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `115574.842017`
- `observed_contested_regime`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `78987.973837`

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
