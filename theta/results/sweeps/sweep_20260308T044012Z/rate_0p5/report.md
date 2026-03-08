# Theta Benchmark Report (theta_proof_point_v1)

- Run ID: `20260308T044012Z`
- Seeds: `[11, 23, 37, 51, 73]`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-5717.1875`
- top_score_stddev: `2203.575515`
- score_margin_vs_baseline_mean: `11627.867416`
- score_margin_vs_nominal_baseline_mean: `34494.97428`

## Benchmark Verdict

- label: `benchmark inconclusive`
- reason: `effective feasible coverage differs materially across families`

## Regime Summary

- label: `near_target_ranking`
- target_fruit_per_s: `0.5`
- winner_attainment_fraction: `1.066666`
- top10_attainment_fraction_mean: `1.066666`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.176471`
- winner_place_congestion_delay_s: `0.0`
- winner_retry_event_fraction: `0.0`
- winner_skipped_task_fraction: `0.0`
- top10_place_congestion_delay_s_mean: `0.0`
- top10_retry_event_fraction_mean: `0.0`
- top10_skipped_task_fraction_mean: `0.0`

## Coordination Summary

- winner_reservation_delay_s: `0.0`
- winner_shared_zone_delay_s: `0.0`
- winner_corridor_delay_s: `0.0`
- winner_shared_zone_conflicts: `0`
- winner_corridor_conflicts: `0`
- top10_reservation_delay_s_mean: `0.0`
- top10_corridor_conflicts_mean: `0.0`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `0.5159`
- dominant_winner_family: `gantry_multi_head`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `34121.74468`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s11_c001210 | gantry_multi_head | 11 | 0.5333 | 18306.9 | 4.446 | 0.0000 | -2797.5141 |
| 2 | s11_c001395 | gantry_multi_head | 11 | 0.5333 | 18364.9 | 4.477 | 0.0000 | -2810.6067 |
| 3 | s11_c001604 | gantry_multi_head | 11 | 0.5333 | 18368.5 | 4.468 | 0.0000 | -2825.6128 |
| 4 | s11_c002973 | rod_link_grabber_array | 11 | 0.5333 | 17015.7 | 5.792 | 0.0000 | -2965.9195 |
| 5 | s11_c001005 | gantry_multi_head | 11 | 0.5333 | 18500.1 | 4.444 | 0.0000 | -2993.1313 |
| 6 | s11_c001123 | gantry_multi_head | 11 | 0.5333 | 18516.8 | 4.449 | 0.0000 | -3001.8663 |
| 7 | s11_c001131 | gantry_multi_head | 11 | 0.5333 | 18602.2 | 4.482 | 0.0000 | -3039.2717 |
| 8 | s11_c001072 | gantry_multi_head | 11 | 0.5333 | 18593.8 | 4.444 | 0.0000 | -3087.2877 |
| 9 | s11_c002791 | rod_link_grabber_array | 11 | 0.5333 | 17165.0 | 5.775 | 0.0000 | -3129.6168 |
| 10 | s11_c001865 | gantry_multi_head | 11 | 0.5333 | 18748.0 | 4.442 | 0.0000 | -3244.1640 |
| 11 | s73_c001610 | gantry_multi_head | 73 | 0.5333 | 18749.8 | 4.434 | 0.0000 | -3257.2913 |
| 12 | s11_c001978 | gantry_multi_head | 11 | 0.5333 | 18762.3 | 4.440 | 0.0000 | -3260.7313 |
| 13 | s73_c001809 | gantry_multi_head | 73 | 0.5333 | 18777.2 | 4.437 | 0.0000 | -3280.4015 |
| 14 | s73_c001063 | gantry_multi_head | 73 | 0.5333 | 18795.4 | 4.433 | 0.0000 | -3305.0501 |
| 15 | s11_c002401 | rod_link_grabber_array | 11 | 0.5333 | 17380.7 | 5.758 | 0.0000 | -3360.8357 |

## Top Candidate Per Family

- `gantry_multi_head`: `s11_c001210` (score `-2797.5141`, throughput `0.5333`, CapEx `18306.9`)
- `rod_link_grabber_array`: `s11_c002973` (score `-2965.9195`, throughput `0.5333`, CapEx `17015.7`)
- `cartesian_multi_arm`: `s11_c000854` (score `-14307.6492`, throughput `0.5333`, CapEx `27974.7`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-14307.6492`, throughput `0.5333`, CapEx `27974.7`
- Score margin vs global winner: `11510.1351`
- Nominal `cartesian_multi_arm` baseline: score `-35778.1794`, throughput `0.5333`, CapEx `46930.5`
- Score margin vs nominal baseline: `32980.6653`

## Sensitivity Summary

- Base winner family: `gantry_multi_head`
- Base regime label: `near_target_ranking`
- Winner changed scenarios: `[]`
- `base`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `34494.97428`
- `throughput_target_x025`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `33694.95828`
- `throughput_target_x050`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `33694.95828`
- `throughput_target_x075`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `33694.95828`
- `observed_contested_regime`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `34121.74468`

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
