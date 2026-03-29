# Theta Benchmark Report (theta_proof_point_v1)

- Run ID: `20260314T034938Z`
- Seeds: `[11, 23, 37, 51, 73]`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `11996.398435`
- top_score_stddev: `1425.450816`
- score_margin_vs_baseline_mean: `12004.227566`
- score_margin_vs_nominal_baseline_mean: `36616.790535`

## Benchmark Verdict

- label: `benchmark inconclusive`
- reason: `effective feasible coverage differs materially across families`

## Regime Summary

- label: `near_target_ranking`
- target_fruit_per_s: `1.0`
- winner_attainment_fraction: `1.0`
- top10_attainment_fraction_mean: `1.0`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.16129`
- winner_place_congestion_delay_s: `0.0`
- winner_retry_event_fraction: `0.064516`
- winner_skipped_task_fraction: `0.0`
- top10_place_congestion_delay_s_mean: `0.0`
- top10_retry_event_fraction_mean: `0.064516`
- top10_skipped_task_fraction_mean: `0.0`

## Coordination Summary

- winner_reservation_delay_s: `0.024709`
- winner_shared_zone_delay_s: `0.0`
- winner_corridor_delay_s: `0.024709`
- winner_shared_zone_conflicts: `0`
- winner_corridor_conflicts: `4`
- winner_pick_zone_conflicts: `0`
- winner_place_zone_conflicts: `0`
- winner_blocked_release_events: `4`
- winner_shared_zone_occupied_fraction: `0.451118`
- winner_corridor_occupied_fraction: `0.35445`
- top10_reservation_delay_s_mean: `0.025721`
- top10_corridor_conflicts_mean: `4.4`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.0255`
- dominant_winner_family: `gantry_multi_head`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `35216.783535`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s73_c001303 | gantry_multi_head | 73 | 1.0000 | 18363.0 | 4.656 | 0.1409 | 14585.0204 |
| 2 | s73_c001676 | gantry_multi_head | 73 | 1.0000 | 18336.9 | 4.682 | 0.1510 | 14496.4616 |
| 3 | s73_c001528 | gantry_multi_head | 73 | 1.0000 | 18516.6 | 4.651 | 0.1396 | 14444.5284 |
| 4 | s73_c001022 | gantry_multi_head | 73 | 1.0000 | 18410.0 | 4.687 | 0.1521 | 14401.3651 |
| 5 | s73_c001610 | gantry_multi_head | 73 | 1.0000 | 18749.8 | 4.621 | 0.1324 | 14299.3653 |
| 6 | s73_c001063 | gantry_multi_head | 73 | 1.0000 | 18795.4 | 4.617 | 0.1313 | 14265.7911 |
| 7 | s73_c001809 | gantry_multi_head | 73 | 1.0000 | 18777.2 | 4.629 | 0.1344 | 14247.8868 |
| 8 | s73_c001115 | gantry_multi_head | 73 | 1.0000 | 18636.0 | 4.678 | 0.1502 | 14208.4872 |
| 9 | s73_c001322 | gantry_multi_head | 73 | 1.0000 | 18534.6 | 4.703 | 0.1548 | 14187.2150 |
| 10 | s73_c001172 | gantry_multi_head | 73 | 1.0000 | 18818.1 | 4.669 | 0.1440 | 14094.1141 |
| 11 | s73_c001366 | gantry_multi_head | 73 | 1.0000 | 18975.8 | 4.625 | 0.1333 | 14062.4067 |
| 12 | s73_c001044 | gantry_multi_head | 73 | 1.0000 | 18918.3 | 4.649 | 0.1392 | 14048.3782 |
| 13 | s73_c001129 | gantry_multi_head | 73 | 1.0000 | 18921.0 | 4.651 | 0.1397 | 14041.6762 |
| 14 | s73_c001656 | gantry_multi_head | 73 | 1.0000 | 18925.4 | 4.657 | 0.1410 | 14020.9302 |
| 15 | s73_c001463 | gantry_multi_head | 73 | 1.0000 | 19068.2 | 4.617 | 0.1314 | 13991.6071 |

## Top Candidate Per Family

- `gantry_multi_head`: `s73_c001303` (score `14585.0204`, throughput `1.0000`, CapEx `18363.0`)
- `rod_link_grabber_array`: `s23_c002452` (score `8910.3342`, throughput `0.9667`, CapEx `18149.0`)
- `cartesian_multi_arm`: `s73_c000895` (score `2935.8440`, throughput `1.0000`, CapEx `27943.6`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `2935.8440`, throughput `1.0000`, CapEx `27943.6`
- Score margin vs global winner: `11649.1764`
- Nominal `cartesian_multi_arm` baseline: score `-21388.7518`, throughput `0.9667`, CapEx `46930.5`
- Score margin vs nominal baseline: `35973.7722`

## Sensitivity Summary

- Base winner family: `gantry_multi_head`
- Base regime label: `near_target_ranking`
- Winner changed scenarios: `[]`
- `base`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `36616.790535`
- `throughput_target_x025`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `34358.017429`
- `throughput_target_x050`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `34358.017429`
- `throughput_target_x075`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `34358.017429`
- `observed_contested_regime`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `35216.783535`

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
