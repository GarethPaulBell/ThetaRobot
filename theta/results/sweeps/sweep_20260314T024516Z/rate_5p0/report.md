# Theta Benchmark Report (theta_proof_point_v1)

- Run ID: `20260314T024912Z`
- Seeds: `[11, 23, 37, 51, 73]`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-196961.056418`
- top_score_stddev: `10062.407407`
- score_margin_vs_baseline_mean: `41065.100534`
- score_margin_vs_nominal_baseline_mean: `119415.158222`

## Benchmark Verdict

- label: `benchmark inconclusive`
- reason: `effective feasible coverage differs materially across families`
- reason: `ranking is being evaluated in a strongly subtarget throughput regime`

## Regime Summary

- label: `infeasible_regime_ranking`
- target_fruit_per_s: `5.0`
- winner_attainment_fraction: `0.406667`
- top10_attainment_fraction_mean: `0.406`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.155844`
- winner_place_congestion_delay_s: `0.078227`
- winner_retry_event_fraction: `0.025974`
- winner_skipped_task_fraction: `0.006494`
- top10_place_congestion_delay_s_mean: `0.139466`
- top10_retry_event_fraction_mean: `0.025974`
- top10_skipped_task_fraction_mean: `0.006494`

## Coordination Summary

- winner_reservation_delay_s: `1.306025`
- winner_shared_zone_delay_s: `0.449317`
- winner_corridor_delay_s: `1.270339`
- winner_shared_zone_conflicts: `136`
- winner_corridor_conflicts: `210`
- winner_pick_zone_conflicts: `38`
- winner_place_zone_conflicts: `136`
- winner_blocked_release_events: `361`
- winner_shared_zone_occupied_fraction: `0.765343`
- winner_corridor_occupied_fraction: `0.601341`
- top10_reservation_delay_s_mean: `1.879082`
- top10_corridor_conflicts_mean: `297.2`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.9894`
- dominant_winner_family: `gantry_multi_head`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `97019.450622`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s11_c001420 | gantry_multi_head | 11 | 2.0333 | 28152.0 | 15.906 | 0.4792 | -181535.5866 |
| 2 | s11_c001044 | gantry_multi_head | 11 | 2.0333 | 29942.0 | 16.176 | 0.4992 | -183014.1060 |
| 3 | s11_c001815 | gantry_multi_head | 11 | 2.0333 | 28802.5 | 16.171 | 0.4864 | -183461.0914 |
| 4 | s11_c001878 | gantry_multi_head | 11 | 2.0333 | 29897.9 | 16.340 | 0.5031 | -183745.8664 |
| 5 | s11_c001207 | gantry_multi_head | 11 | 2.0333 | 31016.5 | 16.204 | 0.5016 | -184236.0642 |
| 6 | s11_c001041 | gantry_multi_head | 11 | 2.0333 | 30870.2 | 16.284 | 0.5027 | -184463.8118 |
| 7 | s11_c001782 | gantry_multi_head | 11 | 2.0333 | 32301.4 | 16.808 | 0.5227 | -186646.4021 |
| 8 | s11_c001271 | gantry_multi_head | 11 | 2.0333 | 34330.6 | 16.455 | 0.4790 | -187799.8531 |
| 9 | s11_c001917 | gantry_multi_head | 11 | 2.0000 | 30811.9 | 16.485 | 0.5028 | -188648.6358 |
| 10 | s11_c001622 | gantry_multi_head | 11 | 2.0333 | 34390.4 | 16.699 | 0.4816 | -188997.1471 |
| 11 | s11_c001470 | gantry_multi_head | 11 | 2.0000 | 30496.1 | 16.638 | 0.5038 | -189040.5232 |
| 12 | s11_c001777 | gantry_multi_head | 11 | 2.0333 | 33899.4 | 16.848 | 0.4858 | -189216.9196 |
| 13 | s37_c001336 | gantry_multi_head | 37 | 2.0000 | 29266.2 | 16.762 | 0.4971 | -190087.4156 |
| 14 | s11_c001441 | gantry_multi_head | 11 | 2.0333 | 34177.1 | 17.078 | 0.4882 | -190564.8641 |
| 15 | s11_c001715 | gantry_multi_head | 11 | 2.0333 | 36972.3 | 17.359 | 0.5183 | -191339.5633 |

## Top Candidate Per Family

- `gantry_multi_head`: `s11_c001420` (score `-181535.5866`, throughput `2.0333`, CapEx `28152.0`)
- `cartesian_multi_arm`: `s37_c000100` (score `-224748.3902`, throughput `1.9667`, CapEx `50781.7`)
- `rod_link_grabber_array`: `s11_c002000` (score `-251073.0835`, throughput `1.6333`, CapEx `33749.5`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-224748.3902`, throughput `1.9667`, CapEx `50781.7`
- Score margin vs global winner: `43212.8036`
- Nominal `cartesian_multi_arm` baseline: score `-296800.8927`, throughput `1.4333`, CapEx `46930.5`
- Score margin vs nominal baseline: `115265.3061`

## Sensitivity Summary

- Base winner family: `gantry_multi_head`
- Base regime label: `infeasible_regime_ranking`
- Winner changed scenarios: `[]`
- `base`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `119415.158222`
- `throughput_target_x025`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `82815.158222`
- `throughput_target_x050`: winner `gantry_multi_head`, agreement `1.0`, regime `contested_but_subtarget`, margin vs nominal baseline `119415.158222`
- `throughput_target_x075`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `119415.158222`
- `observed_contested_regime`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `97019.450622`

## Feasibility Summary

- `cartesian_multi_arm`: feasible `1563` / `5005` (fraction `0.312288`, second-stage pass `1522`, second-stage reject `0`)
- `cartesian_multi_arm` geometry diagnostics: source_access `1.144957`, destination_access `1.201867`, corridor_overlap `0.819985`, packaging_loss `0.492825`
- `gantry_multi_head`: feasible `1836` / `5000` (fraction `0.3672`, second-stage pass `1766`, second-stage reject `1`)
- `gantry_multi_head` geometry diagnostics: source_access `1.134027`, destination_access `1.206041`, corridor_overlap `0.804306`, packaging_loss `0.454774`
- `rod_link_grabber_array`: feasible `929` / `5000` (fraction `0.1858`, second-stage pass `917`, second-stage reject `0`)
- `rod_link_grabber_array` geometry diagnostics: source_access `1.211434`, destination_access `1.220966`, corridor_overlap `0.935641`, packaging_loss `0.568884`
- max feasible fraction gap: `0.1814`
- `cartesian_multi_arm` rejection reasons: `cartesian_frame_exceeds_limit=355, cartesian_lane_interference=49, footprint_exceeds_limit=1038, insufficient_x_reach=1250, insufficient_y_reach=750`
- `gantry_multi_head` rejection reasons: `footprint_exceeds_limit=414, gantry_beam_exceeds_limit=520, gantry_borderline_packaging_shortfall=1, gantry_head_packing_conflict=98, gantry_head_spacing_conflict=126, insufficient_x_reach=1250, insufficient_y_reach=755`
- `rod_link_grabber_array` rejection reasons: `footprint_exceeds_limit=3198, insufficient_y_reach=625, rod_packaging_interference_risk=248`

## Family Coverage

- `cartesian_multi_arm`: `5000` candidates
- `gantry_multi_head`: `5000` candidates
- `rod_link_grabber_array`: `5000` candidates
