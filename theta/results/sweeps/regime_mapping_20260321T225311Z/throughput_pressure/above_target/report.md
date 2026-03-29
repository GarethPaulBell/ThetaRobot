# Theta Genotype Catalog Benchmark Report (theta_genotype_catalog_benchmark_v1)

- Run ID: `20260321T225402Z`
- Benchmark mode: `genotype_catalog`
- Seeds: `[11]`
- Scope: `This report reflects the enabled genotype catalog, not a broad family search.`

## Reproducibility

- seed_count: `1`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-112553.5753`
- top_score_stddev: `0.0`
- score_margin_vs_baseline_mean: `97832.2114`
- score_margin_vs_nominal_baseline_mean: `99207.056217`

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
- winner_attainment_fraction: `0.483333`
- top10_attainment_fraction_mean: `0.325`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.169355`
- winner_place_congestion_delay_s: `0.0`
- winner_retry_event_fraction: `0.0`
- winner_skipped_task_fraction: `0.25`
- top10_place_congestion_delay_s_mean: `0.002506`
- top10_retry_event_fraction_mean: `0.0`
- top10_skipped_task_fraction_mean: `0.2`

## Coordination Summary

- winner_reservation_delay_s: `0.397675`
- winner_shared_zone_delay_s: `0.21569`
- winner_corridor_delay_s: `0.438323`
- winner_shared_zone_conflicts: `88`
- winner_corridor_conflicts: `127`
- winner_pick_zone_conflicts: `79`
- winner_place_zone_conflicts: `57`
- winner_blocked_release_events: `110`
- winner_shared_zone_occupied_fraction: `0.397017`
- winner_corridor_occupied_fraction: `0.135122`
- winner_scene_conditioned_conflicts: `127`
- winner_scene_detour_reservations: `62`
- top10_reservation_delay_s_mean: `0.412973`
- top10_corridor_conflicts_mean: `105.9`
- top10_scene_conditioned_conflicts_mean: `103.6`

## Motion Archetypes

- winner_selected_archetype: `arc_detour`
- `cartesian_multi_arm` selected archetype frequency: `{'brake_and_yield': 1.0}`
- `cartesian_multi_arm` non_direct_selection_rate_mean: `0.8`
- `gantry_multi_head` selected archetype frequency: `{'brake_and_yield': 0.997519, 'direct_corridor': 0.002481}`
- `gantry_multi_head` non_direct_selection_rate_mean: `0.810484`
- `rod_link_grabber_array` selected archetype frequency: `{'arc_detour': 0.86148, 'brake_and_yield': 0.079696, 'vertical_first': 0.058824}`
- `rod_link_grabber_array` non_direct_selection_rate_mean: `0.85`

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
- winner_execution_perturbed_task_fraction: `0.75`
- winner_execution_recovery_event_fraction: `0.104839`
- winner_execution_replan_event_fraction: `0.096774`
- winner_execution_failure_event_fraction: `0.0`
- winner_replanning_optimization_event_fraction: `0.475806`
- winner_replanning_optimization_selected_tier: `local_optimization`
- winner_execution_state_error_mean_m: `0.006713`
- winner_execution_latency_mean_s: `0.021284`
- top10_execution_perturbed_task_fraction_mean: `0.8`
- top10_execution_recovery_event_fraction_mean: `0.12258`
- top10_execution_replan_event_fraction_mean: `0.108871`
- top10_execution_failure_event_fraction_mean: `0.0`
- top10_replanning_optimization_event_fraction_mean: `0.425`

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
- candidate_runtime_per_task_s_top10_mean: `0.019065`
- candidate_runtime_per_scene_s_top10_mean: `0.591009`
- native_mode_fraction_top10: `1.0`
- benchmark_runtime_s: `31.481803`

## Deployment Realism

- winner_dominant_capex_driver: `mechanical_capex_cost`
- winner_dominant_complexity_driver: `controls_architecture_burden`
- winner_controls_capex_cost: `5130.0`
- winner_sensing_capex_cost: `2287.2`
- winner_commissioning_capex_cost: `7291.95`
- winner_controls_architecture_burden: `3.62`
- winner_sensing_instrumentation_burden: `2.7628`
- winner_commissioning_burden: `3.21008`
- winner_maintenance_burden: `3.165476`
- winner_integration_burden: `2.084126`
- top10_maintenance_burden_mean: `2.313102`
- top10_integration_burden_mean: `2.961534`

## Production Hardening

- candidate_runtime_budget_pass: `False`
- benchmark_runtime_budget_pass: `True`
- sensitivity_runtime_budget_pass: `True`
- benchmark_runtime_s: `31.481803`
- sensitivity_runtime_s: `0.031746`
- planner_iteration_count_mean: `142.5`
- occupancy_query_count_mean: `282.285714`
- conflict_resolution_count_mean: `79.285714`
- simplified_surrogate_term_fraction: `0.0`
- simplified_surrogate_weight_fraction: `0.0`
- runtime_budget_downgrade_applied: `False`
- remaining_surrogate_terms: `[]`

## Replay Artifacts

- `execution_failure_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\above_target\debug\execution_failure_replay.json`
- `failure_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\above_target\debug\failure_case_replay.json`
- `optimization_replan_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\above_target\debug\optimization_replan_replay.json`
- `refinement_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\above_target\debug\refinement_case_replay.json`
- `winner_execution_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\above_target\debug\winner_execution_replay.json`
- `winner_occupancy_conflict_trace`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\above_target\debug\winner_occupancy_conflict_trace.json`
- `winner_replay_manifest`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\above_target\debug\winner_replay_manifest.json`
- `winner_trajectory_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\above_target\debug\winner_trajectory_replay.json`

## Architecture Summary

- winner_genotype_id: `rod_triple_fastlane`
- winner_architecture_complexity_score: `8.9`
- winner_architecture_footprint_m3: `0.800128`
- winner_architecture_robustness_margin_min: `0.155556`
- winner_architecture_pareto_score: `-0.208251`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.365`
- dominant_winner_family: `rod_link_grabber_array`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `64044.703917`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s11_g012_rod_triple_fastlane | rod_link_grabber_array | 11 | 1.9333 | 35906.0 | 13.313 | 0.4561 | -112553.5753 |
| 2 | s11_g011_rod_dual_longstroke | rod_link_grabber_array | 11 | 1.7667 | 27274.8 | 9.268 | 0.3723 | -117114.2306 |
| 3 | s11_g014_rod_rail_assist_dual | rod_link_grabber_array | 11 | 1.7333 | 31907.6 | 10.886 | 0.3968 | -127339.6766 |
| 4 | s11_g013_rod_fixedpoint_widearc | rod_link_grabber_array | 11 | 1.5333 | 26139.5 | 9.604 | 0.4343 | -164553.9258 |
| 5 | s11_g002_cartesian_wide_clearance | cartesian_multi_arm | 11 | 1.0667 | 29655.5 | 12.062 | 0.4455 | -210385.7867 |
| 6 | s11_g000_cartesian_baseline_nominal | cartesian_multi_arm | 11 | 1.1333 | 35938.3 | 15.498 | 0.4282 | -211760.6315 |
| 7 | s11_g004_cartesian_fast_dual_grip | cartesian_multi_arm | 11 | 1.0667 | 31722.3 | 13.643 | 0.4422 | -214535.8590 |
| 8 | s11_g001_cartesian_dense_dual_grip | cartesian_multi_arm | 11 | 1.0667 | 31657.8 | 13.655 | 0.4409 | -214825.1212 |
| 9 | s11_g003_cartesian_tall_clearance | cartesian_multi_arm | 11 | 1.1333 | 29527.2 | 13.423 | 0.4896 | -231353.3802 |
| 10 | s11_g005_gantry_compact_dual | gantry_multi_head | 11 | 0.5667 | 16594.1 | 7.752 | 0.2929 | -282606.7590 |
| 11 | s11_g006_gantry_wide_clearance | gantry_multi_head | 11 | 0.5667 | 18166.5 | 8.425 | 0.2932 | -285137.4734 |
| 12 | s11_g008_gantry_dense_heads | gantry_multi_head | 11 | 0.5667 | 19418.9 | 9.582 | 0.2941 | -288254.6299 |
| 13 | s11_g009_gantry_tall_clearance | gantry_multi_head | 11 | 0.6000 | 18801.4 | 12.090 | 0.3490 | -345979.6586 |
| 14 | s11_g010_baseline_rod_link_array | rod_link_grabber_array | 11 | 0.3667 | 57613.3 | 21.346 | 0.4743 | -478717.1890 |

## Top Candidate Per Family

- `rod_link_grabber_array`: `s11_g012_rod_triple_fastlane` (score `-112553.5753`, throughput `1.9333`, CapEx `35906.0`)
- `cartesian_multi_arm`: `s11_g002_cartesian_wide_clearance` (score `-210385.7867`, throughput `1.0667`, CapEx `29655.5`)
- `gantry_multi_head`: `s11_g005_gantry_compact_dual` (score `-282606.7590`, throughput `0.5667`, CapEx `16594.1`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-210385.7867`, throughput `1.0667`, CapEx `29655.5`
- Score margin vs global winner: `97832.2114`
- Nominal `cartesian_multi_arm` baseline: score `-211760.6315`, throughput `1.1333`, CapEx `35938.3`
- Score margin vs nominal baseline: `99207.0562`

## Sensitivity Summary

- Base winner family: `rod_link_grabber_array`
- Base regime label: `infeasible_regime_ranking`
- Interpretation: `Higher-rate scenarios are stress tests, not the primary benchmark objective.`
- Winner changed scenarios: `[]`
- `base`: winner `rod_link_grabber_array`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `99207.056217`
- `throughput_target_x025`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `56646.360917`
- `throughput_target_x050`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `99207.056217`
- `throughput_target_x075`: winner `rod_link_grabber_array`, agreement `1.0`, regime `contested_but_subtarget`, margin vs nominal baseline `99207.056217`
- `observed_contested_regime`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `64044.703917`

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
