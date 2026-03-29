# Theta Genotype Catalog Benchmark Report (theta_genotype_catalog_benchmark_v1)

- Run ID: `20260321T225443Z`
- Benchmark mode: `genotype_catalog`
- Seeds: `[11]`
- Scope: `This report reflects the enabled genotype catalog, not a broad family search.`

## Reproducibility

- seed_count: `1`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-373655.1609`
- top_score_stddev: `0.0`
- score_margin_vs_baseline_mean: `117500.1452`
- score_margin_vs_nominal_baseline_mean: `120042.101217`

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
- top10_attainment_fraction_mean: `0.16875`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.177419`
- winner_place_congestion_delay_s: `0.0`
- winner_retry_event_fraction: `0.0`
- winner_skipped_task_fraction: `0.25`
- top10_place_congestion_delay_s_mean: `0.00244`
- top10_retry_event_fraction_mean: `0.0`
- top10_skipped_task_fraction_mean: `0.2`

## Coordination Summary

- winner_reservation_delay_s: `0.3869`
- winner_shared_zone_delay_s: `0.2021`
- winner_corridor_delay_s: `0.42598`
- winner_shared_zone_conflicts: `162`
- winner_corridor_conflicts: `253`
- winner_pick_zone_conflicts: `150`
- winner_place_zone_conflicts: `116`
- winner_blocked_release_events: `211`
- winner_shared_zone_occupied_fraction: `0.789107`
- winner_corridor_occupied_fraction: `0.265981`
- winner_scene_conditioned_conflicts: `253`
- winner_scene_detour_reservations: `124`
- top10_reservation_delay_s_mean: `0.412443`
- top10_corridor_conflicts_mean: `212.7`
- top10_scene_conditioned_conflicts_mean: `209.2`

## Motion Archetypes

- winner_selected_archetype: `arc_detour`
- `cartesian_multi_arm` selected archetype frequency: `{'brake_and_yield': 1.0}`
- `cartesian_multi_arm` non_direct_selection_rate_mean: `0.8`
- `gantry_multi_head` selected archetype frequency: `{'brake_and_yield': 1.0}`
- `gantry_multi_head` non_direct_selection_rate_mean: `0.8125`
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
- winner_execution_recovery_event_fraction: `0.08871`
- winner_execution_replan_event_fraction: `0.076613`
- winner_execution_failure_event_fraction: `0.0`
- winner_replanning_optimization_event_fraction: `0.471774`
- winner_replanning_optimization_selected_tier: `local_optimization`
- winner_execution_state_error_mean_m: `0.007062`
- winner_execution_latency_mean_s: `0.022923`
- top10_execution_perturbed_task_fraction_mean: `0.8`
- top10_execution_recovery_event_fraction_mean: `0.103226`
- top10_execution_replan_event_fraction_mean: `0.089516`
- top10_execution_failure_event_fraction_mean: `0.0`
- top10_replanning_optimization_event_fraction_mean: `0.433871`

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
- candidate_runtime_per_task_s_top10_mean: `0.018751`
- candidate_runtime_per_scene_s_top10_mean: `1.162586`
- native_mode_fraction_top10: `1.0`
- benchmark_runtime_s: `61.916697`

## Deployment Realism

- winner_dominant_capex_driver: `mechanical_capex_cost`
- winner_dominant_complexity_driver: `controls_architecture_burden`
- winner_controls_capex_cost: `5130.0`
- winner_sensing_capex_cost: `2287.2`
- winner_commissioning_capex_cost: `7291.95`
- winner_controls_architecture_burden: `3.62`
- winner_sensing_instrumentation_burden: `2.7628`
- winner_commissioning_burden: `3.21008`
- winner_maintenance_burden: `3.165833`
- winner_integration_burden: `3.42805`
- top10_maintenance_burden_mean: `2.313986`
- top10_integration_burden_mean: `5.487895`

## Production Hardening

- candidate_runtime_budget_pass: `False`
- benchmark_runtime_budget_pass: `False`
- sensitivity_runtime_budget_pass: `True`
- benchmark_runtime_s: `61.916697`
- sensitivity_runtime_s: `0.037121`
- planner_iteration_count_mean: `142.5`
- occupancy_query_count_mean: `565.428571`
- conflict_resolution_count_mean: `159.5`
- simplified_surrogate_term_fraction: `0.0`
- simplified_surrogate_weight_fraction: `0.0`
- runtime_budget_downgrade_applied: `False`
- remaining_surrogate_terms: `[]`

## Replay Artifacts

- `execution_failure_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\stressed\debug\execution_failure_replay.json`
- `failure_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\stressed\debug\failure_case_replay.json`
- `optimization_replan_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\stressed\debug\optimization_replan_replay.json`
- `refinement_case_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\stressed\debug\refinement_case_replay.json`
- `winner_execution_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\stressed\debug\winner_execution_replay.json`
- `winner_occupancy_conflict_trace`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\stressed\debug\winner_occupancy_conflict_trace.json`
- `winner_replay_manifest`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\stressed\debug\winner_replay_manifest.json`
- `winner_trajectory_replay`: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T225311Z\throughput_pressure\stressed\debug\winner_trajectory_replay.json`

## Architecture Summary

- winner_genotype_id: `rod_triple_fastlane`
- winner_architecture_complexity_score: `8.9`
- winner_architecture_footprint_m3: `0.800128`
- winner_architecture_robustness_margin_min: `0.155556`
- winner_architecture_pareto_score: `-0.23793`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.4175`
- dominant_winner_family: `rod_link_grabber_array`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `81730.754317`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s11_g012_rod_triple_fastlane | rod_link_grabber_array | 11 | 2.0000 | 35906.0 | 14.657 | 0.5631 | -373655.1609 |
| 2 | s11_g011_rod_dual_longstroke | rod_link_grabber_array | 11 | 1.8333 | 27274.8 | 10.701 | 0.4752 | -379900.7048 |
| 3 | s11_g014_rod_rail_assist_dual | rod_link_grabber_array | 11 | 1.8333 | 31907.6 | 12.356 | 0.5005 | -387549.6826 |
| 4 | s11_g013_rod_fixedpoint_widearc | rod_link_grabber_array | 11 | 1.5333 | 26139.5 | 12.803 | 0.4940 | -468931.3752 |
| 5 | s11_g002_cartesian_wide_clearance | cartesian_multi_arm | 11 | 1.1333 | 29655.5 | 14.398 | 0.5471 | -491155.3061 |
| 6 | s11_g000_cartesian_baseline_nominal | cartesian_multi_arm | 11 | 1.1667 | 35938.3 | 17.713 | 0.5472 | -493697.2621 |
| 7 | s11_g004_cartesian_fast_dual_grip | cartesian_multi_arm | 11 | 1.1333 | 31722.3 | 15.974 | 0.5443 | -495225.1263 |
| 8 | s11_g001_cartesian_dense_dual_grip | cartesian_multi_arm | 11 | 1.1000 | 31657.8 | 16.023 | 0.5361 | -499533.7570 |
| 9 | s11_g003_cartesian_tall_clearance | cartesian_multi_arm | 11 | 1.1667 | 29527.2 | 17.498 | 0.5238 | -549598.9547 |
| 10 | s11_g005_gantry_compact_dual | gantry_multi_head | 11 | 0.6000 | 16594.1 | 12.252 | 0.3500 | -609573.0267 |
| 11 | s11_g006_gantry_wide_clearance | gantry_multi_head | 11 | 0.6000 | 18166.5 | 12.929 | 0.3509 | -612181.3514 |
| 12 | s11_g008_gantry_dense_heads | gantry_multi_head | 11 | 0.6000 | 19418.9 | 14.164 | 0.3502 | -616837.7917 |
| 13 | s11_g009_gantry_tall_clearance | gantry_multi_head | 11 | 0.6000 | 18801.4 | 20.155 | 0.4157 | -747465.9665 |
| 14 | s11_g010_baseline_rod_link_array | rod_link_grabber_array | 11 | 0.3667 | 57613.3 | 32.307 | 0.4944 | -937592.9017 |

## Top Candidate Per Family

- `rod_link_grabber_array`: `s11_g012_rod_triple_fastlane` (score `-373655.1609`, throughput `2.0000`, CapEx `35906.0`)
- `cartesian_multi_arm`: `s11_g002_cartesian_wide_clearance` (score `-491155.3061`, throughput `1.1333`, CapEx `29655.5`)
- `gantry_multi_head`: `s11_g005_gantry_compact_dual` (score `-609573.0267`, throughput `0.6000`, CapEx `16594.1`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-491155.3061`, throughput `1.1333`, CapEx `29655.5`
- Score margin vs global winner: `117500.1452`
- Nominal `cartesian_multi_arm` baseline: score `-493697.2621`, throughput `1.1667`, CapEx `35938.3`
- Score margin vs nominal baseline: `120042.1012`

## Sensitivity Summary

- Base winner family: `rod_link_grabber_array`
- Base regime label: `infeasible_regime_ranking`
- Interpretation: `Higher-rate scenarios are stress tests, not the primary benchmark objective.`
- Winner changed scenarios: `[]`
- `base`: winner `rod_link_grabber_array`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `120042.101217`
- `throughput_target_x025`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `120042.101217`
- `throughput_target_x050`: winner `rod_link_grabber_array`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `120042.101217`
- `throughput_target_x075`: winner `rod_link_grabber_array`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `120042.101217`
- `observed_contested_regime`: winner `rod_link_grabber_array`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `81730.754317`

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
