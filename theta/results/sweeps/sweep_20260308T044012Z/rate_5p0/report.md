# Theta Benchmark Report (theta_proof_point_v1)

- Run ID: `20260308T044411Z`
- Seeds: `[11, 23, 37, 51, 73]`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-195936.053618`
- top_score_stddev: `10214.50639`
- score_margin_vs_baseline_mean: `40564.682534`
- score_margin_vs_nominal_baseline_mean: `117953.657222`

## Benchmark Verdict

- label: `benchmark inconclusive`
- reason: `effective feasible coverage differs materially across families`
- reason: `ranking is being evaluated in a strongly subtarget throughput regime`

## Regime Summary

- label: `infeasible_regime_ranking`
- target_fruit_per_s: `5.0`
- winner_attainment_fraction: `0.406667`
- top10_attainment_fraction_mean: `0.406667`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.155844`
- winner_place_congestion_delay_s: `0.078227`
- winner_retry_event_fraction: `0.025974`
- winner_skipped_task_fraction: `0.006494`
- top10_place_congestion_delay_s_mean: `0.129915`
- top10_retry_event_fraction_mean: `0.025974`
- top10_skipped_task_fraction_mean: `0.006494`

## Coordination Summary

- winner_reservation_delay_s: `1.306025`
- winner_shared_zone_delay_s: `0.449317`
- winner_corridor_delay_s: `1.270339`
- winner_shared_zone_conflicts: `136`
- winner_corridor_conflicts: `210`
- top10_reservation_delay_s_mean: `1.800482`
- top10_corridor_conflicts_mean: `285.7`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.9901`
- dominant_winner_family: `gantry_multi_head`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `95563.829622`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s11_c001420 | gantry_multi_head | 11 | 2.0333 | 28152.0 | 15.906 | 0.3431 | -180310.5246 |
| 2 | s11_c001815 | gantry_multi_head | 11 | 2.0333 | 28802.5 | 16.171 | 0.3542 | -182271.1654 |
| 3 | s11_c001044 | gantry_multi_head | 11 | 2.0333 | 29942.0 | 16.176 | 0.4393 | -182474.9160 |
| 4 | s11_c001878 | gantry_multi_head | 11 | 2.0333 | 29897.9 | 16.340 | 0.4427 | -183202.2124 |
| 5 | s11_c001207 | gantry_multi_head | 11 | 2.0333 | 31016.5 | 16.204 | 0.4424 | -183704.0202 |
| 6 | s11_c001041 | gantry_multi_head | 11 | 2.0333 | 30870.2 | 16.284 | 0.4449 | -183944.2778 |
| 7 | s11_c001782 | gantry_multi_head | 11 | 2.0333 | 32301.4 | 16.808 | 0.5116 | -186546.2951 |
| 8 | s11_c001271 | gantry_multi_head | 11 | 2.0333 | 34330.6 | 16.455 | 0.3458 | -186601.2601 |
| 9 | s11_c001622 | gantry_multi_head | 11 | 2.0333 | 34390.4 | 16.699 | 0.3506 | -187818.1201 |
| 10 | s11_c001777 | gantry_multi_head | 11 | 2.0333 | 33899.4 | 16.848 | 0.3520 | -188012.8726 |
| 11 | s11_c001917 | gantry_multi_head | 11 | 2.0000 | 30811.9 | 16.485 | 0.4399 | -188082.3378 |
| 12 | s11_c001470 | gantry_multi_head | 11 | 2.0000 | 30496.1 | 16.638 | 0.4415 | -188479.8322 |
| 13 | s37_c001336 | gantry_multi_head | 37 | 2.0000 | 29266.2 | 16.762 | 0.3767 | -189003.8066 |
| 14 | s11_c001441 | gantry_multi_head | 11 | 2.0333 | 34177.1 | 17.078 | 0.3591 | -189403.4321 |
| 15 | s11_c001720 | gantry_multi_head | 11 | 2.0333 | 36130.0 | 17.185 | 0.4488 | -190931.6998 |

## Top Candidate Per Family

- `gantry_multi_head`: `s11_c001420` (score `-180310.5246`, throughput `2.0333`, CapEx `28152.0`)
- `cartesian_multi_arm`: `s37_c000100` (score `-224073.6872`, throughput `1.9667`, CapEx `50781.7`)
- `rod_link_grabber_array`: `s11_c002000` (score `-250635.0085`, throughput `1.6333`, CapEx `33749.5`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-224073.6872`, throughput `1.9667`, CapEx `50781.7`
- Score margin vs global winner: `43763.1626`
- Nominal `cartesian_multi_arm` baseline: score `-294285.9957`, throughput `1.4333`, CapEx `46930.5`
- Score margin vs nominal baseline: `113975.4711`

## Sensitivity Summary

- Base winner family: `gantry_multi_head`
- Base regime label: `infeasible_regime_ranking`
- Winner changed scenarios: `[]`
- `base`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `117953.657222`
- `throughput_target_x025`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `81353.657222`
- `throughput_target_x050`: winner `gantry_multi_head`, agreement `1.0`, regime `contested_but_subtarget`, margin vs nominal baseline `117953.657222`
- `throughput_target_x075`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `117953.657222`
- `observed_contested_regime`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `95563.829622`

## Feasibility Summary

- `cartesian_multi_arm`: feasible `1563` / `5005` (fraction `0.312288`, second-stage pass `1522`, second-stage reject `0`)
- `gantry_multi_head`: feasible `1836` / `5000` (fraction `0.3672`, second-stage pass `1766`, second-stage reject `1`)
- `rod_link_grabber_array`: feasible `929` / `5000` (fraction `0.1858`, second-stage pass `917`, second-stage reject `0`)
- max feasible fraction gap: `0.1814`
- `cartesian_multi_arm` rejection reasons: `cartesian_frame_exceeds_limit=355, cartesian_lane_interference=49, footprint_exceeds_limit=1038, insufficient_x_reach=1250, insufficient_y_reach=750`
- `gantry_multi_head` rejection reasons: `footprint_exceeds_limit=414, gantry_beam_exceeds_limit=520, gantry_borderline_packaging_shortfall=1, gantry_head_packing_conflict=98, gantry_head_spacing_conflict=126, insufficient_x_reach=1250, insufficient_y_reach=755`
- `rod_link_grabber_array` rejection reasons: `footprint_exceeds_limit=3198, insufficient_y_reach=625, rod_interference_risk=248`

## Family Coverage

- `cartesian_multi_arm`: `5000` candidates
- `gantry_multi_head`: `5000` candidates
- `rod_link_grabber_array`: `5000` candidates
