# Theta Genotype Catalog Benchmark Report (theta_genotype_catalog_benchmark_v1)

- Run ID: `20260321T225342Z`
- Benchmark mode: `genotype_catalog`
- Seeds: `[11]`
- Scope: `This report reflects the enabled genotype catalog, not a broad family search.`

## Reproducibility

- seed_count: `1`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-6794.2043`
- top_score_stddev: `0.0`
- score_margin_vs_baseline_mean: `51825.5394`
- score_margin_vs_nominal_baseline_mean: `58213.824817`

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
- target_fruit_per_s: `2.0`
- winner_attainment_fraction: `0.766667`
- top10_attainment_fraction_mean: `0.618333`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.190476`
- winner_place_congestion_delay_s: `0.0`
- winner_retry_event_fraction: `0.0`
- winner_skipped_task_fraction: `0.253968`
- top10_place_congestion_delay_s_mean: `0.002722`
- top10_retry_event_fraction_mean: `0.0`
- top10_skipped_task_fraction_mean: `0.203174`

## Coordination Summary

- winner_reservation_delay_s: `0.049846`
- winner_shared_zone_delay_s: `0.002185`
- winner_corridor_delay_s: `0.049846`
- winner_shared_zone_conflicts: `2`
- winner_corridor_conflicts: `28`
- winner_pick_zone_conflicts: `0`
- winner_place_zone_conflicts: `2`
- winner_blocked_release_events: `28`
- winner_shared_zone_occupied_fraction: `0.294603`
- winner_corridor_occupied_fraction: `0.103672`
- winner_scene_conditioned_conflicts: `28`
- winner_scene_detour_reservations: `31`
- top10_reservation_delay_s_mean: `0.346852`
- top10_corridor_conflicts_mean: `44.8`
- top10_scene_conditioned_conflicts_mean: `43.8`

## Motion Archetypes

- winner_selected_archetype: `arc_detour`
- `cartesian_multi_arm` selected archetype frequency: `{'brake_and_yield': 1.0}`
- `cartesian_multi_arm` non_direct_selection_rate_mean: `0.796826`
- `gantry_multi_head` selected archetype frequency: `{'brake_and_yield': 0.995098, 'direct_corridor': 0.004902}`
- `gantry_multi_head` non_direct_selection_rate_mean: `0.805556`
- `rod_link_grabber_array` selected archetype frequency: `{'arc_detour': 0.861423, 'brake_and_yield': 0.078652, 'vertical_first': 0.059925}`
- `rod_link_grabber_array` non_direct_selection_rate_mean: `0.847619`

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
- top10_scene_count_mean: `3.2`
- top10_coordination_scene_count_mean: `4.0`
- top10_generalized_scene_task_fraction_mean: `0.683333`
- top10_scene_detour_task_fraction_mean: `0.683333`
- top10_scene_obstacle_pressure_mean: `0.365112`
- top10_refinement_task_fraction_mean: `0.408333`

## Execution Uncertainty

- execution_uncertainty_enabled: `True`
- winner_execution_perturbed_task_fraction: `0.746032`
- winner_execution_recovery_event_fraction: `0.079365`
- winner_execution_replan_event_fraction: `0.063492`
- winner_execution_failure_event_fraction: `0.0`
- winner_replanning_optimization_event_fraction: `0.253968`
- winner_replanning_optimization_selected_tier: `local_optimization`
- winner_execution_state_error_mean_m: `0.006779`
- winner_execution_latency_mean_s: `0.02325`
- top10_execution_perturbed_task_fraction_mean: `0.796826`
- top10_execution_recovery_event_fraction_mean: `0.061905`
- top10_execution_replan_event_fraction_mean: `0.055556`
- top10_execution_failure_event_fraction_mean: `0.0`
- top10_replanning_optimization_event_fraction_mean: `0.387301`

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
- candidate_runtime_per_task_s_top10_mean: `0.017931`
- candidate_runtime_per_scene_s_top10_mean: `0.282416`
- native_mode_fraction_top10: `1.0`
- benchmark_runtime_s: `15.416676`

## Deployment Realism

- winner_dominant_capex_driver: `mechanical_capex_cost`
- winner_dominant_complexity_driver: `controls_architecture_burden`
- winner_controls_capex_cost: `4130.0`
- winner_sensing_capex_cost: `1652.4`
- winner_commissioning_capex_cost: `5603.37`
- winner_controls_architecture_burden: `2.4`
- winner_sensing_instrumentation_burden: `1.7976`
- winner_commissioning_burden: `2.188928`
- winner_maintenance_burden: `2.163602`
- winner_integration_burden: `1.075705`
- top10_maintenance_burden_mean: `2.306353`
- top10_integration_burden_mean: `1.71381`

## Production Hardening

- candidate_runtime_budget_pass: `False`
- benchmark_runtime_budget_pass: `True`
- sensitivity_runtime_budget_pass: `True`
- benchmark_runtime_s: `15.416676`
- sensitivity_runtime_s: `0.034002`
- planner_iteration_count_mean: `142.5`
- occupancy_query_count_mean: `135.714286`
- conflict_resolution_count_mean: `33.785714`
- simplified_surrogate_term_fraction: `0.0`
- simplified_surrogate_weight_fraction: `0.0`
- runtime_budget_downgrade_applied: `False`
- remaining_surrogate_terms: `[]`

## Replay Artifacts

- `execution_failure_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\below_target\debug\execution_failure_replay.json`
- `failure_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\below_target\debug\failure_case_replay.json`
- `optimization_replan_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\below_target\debug\optimization_replan_replay.json`
- `refinement_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\below_target\debug\refinement_case_replay.json`
- `winner_execution_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\below_target\debug\winner_execution_replay.json`
- `winner_occupancy_conflict_trace`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\below_target\debug\winner_occupancy_conflict_trace.json`
- `winner_replay_manifest`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\below_target\debug\winner_replay_manifest.json`
- `winner_trajectory_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\below_target\debug\winner_trajectory_replay.json`

## Architecture Summary

- winner_genotype_id: `rod_dual_longstroke`
- winner_architecture_complexity_score: `6.15`
- winner_architecture_footprint_m3: `0.602`
- winner_architecture_robustness_margin_min: `0.222222`
- winner_architecture_pareto_score: `0.064082`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.2985`
- dominant_winner_family: `rod_link_grabber_array`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `40449.021817`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s11_g011_rod_dual_longstroke | rod_link_grabber_array | 11 | 1.5333 | 27274.8 | 8.603 | 0.2429 | -6794.2043 |
| 2 | s11_g013_rod_fixedpoint_widearc | rod_link_grabber_array | 11 | 1.5333 | 26139.5 | 8.076 | 0.3335 | -13163.8119 |
| 3 | s11_g014_rod_rail_assist_dual | rod_link_grabber_array | 11 | 1.5333 | 31907.6 | 10.213 | 0.2600 | -13510.1218 |
| 4 | s11_g012_rod_triple_fastlane | rod_link_grabber_array | 11 | 1.5333 | 35906.0 | 12.770 | 0.1883 | -20168.5247 |
| 5 | s11_g002_cartesian_wide_clearance | cartesian_multi_arm | 11 | 1.1333 | 29655.5 | 10.853 | 0.3436 | -58619.7437 |
| 6 | s11_g004_cartesian_fast_dual_grip | cartesian_multi_arm | 11 | 1.1333 | 31722.3 | 12.424 | 0.3447 | -62620.7271 |
| 7 | s11_g000_cartesian_baseline_nominal | cartesian_multi_arm | 11 | 1.1667 | 35938.3 | 14.360 | 0.3450 | -65008.0291 |
| 8 | s11_g001_cartesian_dense_dual_grip | cartesian_multi_arm | 11 | 1.1000 | 31657.8 | 12.425 | 0.3418 | -66008.2261 |
| 9 | s11_g003_cartesian_tall_clearance | cartesian_multi_arm | 11 | 1.1333 | 29527.2 | 11.433 | 0.4093 | -70914.5511 |
| 10 | s11_g005_gantry_compact_dual | gantry_multi_head | 11 | 0.5667 | 16594.1 | 5.414 | 0.2639 | -115717.2861 |
| 11 | s11_g006_gantry_wide_clearance | gantry_multi_head | 11 | 0.5667 | 18166.5 | 6.081 | 0.2636 | -118118.0444 |
| 12 | s11_g008_gantry_dense_heads | gantry_multi_head | 11 | 0.5667 | 19418.9 | 7.218 | 0.2656 | -120842.1685 |
| 13 | s11_g009_gantry_tall_clearance | gantry_multi_head | 11 | 0.5667 | 18801.4 | 8.111 | 0.3095 | -149589.4952 |
| 14 | s11_g010_baseline_rod_link_array | rod_link_grabber_array | 11 | 0.3667 | 57613.3 | 15.778 | 0.4071 | -247013.1082 |

## Top Candidate Per Family

- `rod_link_grabber_array`: `s11_g011_rod_dual_longstroke` (score `-6794.2043`, throughput `1.5333`, CapEx `27274.8`)
- `cartesian_multi_arm`: `s11_g002_cartesian_wide_clearance` (score `-58619.7437`, throughput `1.1333`, CapEx `29655.5`)
- `gantry_multi_head`: `s11_g005_gantry_compact_dual` (score `-115717.2861`, throughput `0.5667`, CapEx `16594.1`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-58619.7437`, throughput `1.1333`, CapEx `29655.5`
- Score margin vs global winner: `51825.5394`
- Nominal `cartesian_multi_arm` baseline: score `-65008.0291`, throughput `1.1667`, CapEx `35938.3`
- Score margin vs nominal baseline: `58213.8248`

## Sensitivity Summary

- Base winner family: `rod_link_grabber_array`
- Base regime label: `near_target_ranking`
- Interpretation: `Higher-rate scenarios are stress tests, not the primary benchmark objective.`
- Winner changed scenarios: `[]`
- `base`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `58213.824817`
- `throughput_target_x025`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `36213.864817`
- `throughput_target_x050`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `36213.864817`
- `throughput_target_x075`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `56213.844817`
- `observed_contested_regime`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `40449.021817`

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
