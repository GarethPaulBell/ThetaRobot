# Theta Benchmark Report (theta_proof_point_v1)

- Run ID: `20260314T024545Z`
- Seeds: `[11, 23, 37, 51, 73]`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `24073.743023`
- top_score_stddev: `4789.665149`
- score_margin_vs_baseline_mean: `14120.152692`
- score_margin_vs_nominal_baseline_mean: `51985.494543`

## Benchmark Verdict

- label: `benchmark inconclusive`
- reason: `effective feasible coverage differs materially across families`

## Regime Summary

- label: `near_target_ranking`
- target_fruit_per_s: `1.5`
- winner_attainment_fraction: `1.0`
- top10_attainment_fraction_mean: `1.0`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.229167`
- winner_place_congestion_delay_s: `0.003586`
- winner_retry_event_fraction: `0.020833`
- winner_skipped_task_fraction: `0.020833`
- top10_place_congestion_delay_s_mean: `0.000921`
- top10_retry_event_fraction_mean: `0.020833`
- top10_skipped_task_fraction_mean: `0.020833`

## Coordination Summary

- winner_reservation_delay_s: `0.122138`
- winner_shared_zone_delay_s: `0.038714`
- winner_corridor_delay_s: `0.113696`
- winner_shared_zone_conflicts: `5`
- winner_corridor_conflicts: `18`
- winner_pick_zone_conflicts: `1`
- winner_place_zone_conflicts: `4`
- winner_blocked_release_events: `20`
- winner_shared_zone_occupied_fraction: `0.444804`
- winner_corridor_occupied_fraction: `0.349489`
- top10_reservation_delay_s_mean: `0.178011`
- top10_corridor_conflicts_mean: `19.5`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.4952`
- dominant_winner_family: `gantry_multi_head`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `46132.010543`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s11_c001943 | gantry_multi_head | 11 | 1.5000 | 19597.7 | 5.304 | 0.1845 | 31996.1146 |
| 2 | s11_c001116 | gantry_multi_head | 11 | 1.5000 | 20170.4 | 5.315 | 0.1941 | 31279.0390 |
| 3 | s11_c001244 | gantry_multi_head | 11 | 1.5000 | 20800.2 | 5.785 | 0.1591 | 30306.6796 |
| 4 | s11_c001144 | gantry_multi_head | 11 | 1.5000 | 20580.7 | 5.828 | 0.1789 | 30260.9796 |
| 5 | s11_c001658 | gantry_multi_head | 11 | 1.5000 | 20615.7 | 5.829 | 0.1813 | 30183.5742 |
| 6 | s11_c001046 | gantry_multi_head | 11 | 1.5000 | 20977.6 | 5.798 | 0.1624 | 30119.2310 |
| 7 | s11_c001440 | gantry_multi_head | 11 | 1.5000 | 20950.3 | 5.819 | 0.1763 | 29918.0257 |
| 8 | s11_c001432 | gantry_multi_head | 11 | 1.5000 | 21150.5 | 5.854 | 0.1943 | 29484.5950 |
| 9 | s11_c001036 | gantry_multi_head | 11 | 1.5000 | 21160.2 | 6.375 | 0.1620 | 29024.9544 |
| 10 | s11_c001209 | gantry_multi_head | 11 | 1.5000 | 21695.5 | 6.349 | 0.1482 | 28686.2655 |
| 11 | s11_c001680 | gantry_multi_head | 11 | 1.5000 | 21950.0 | 6.384 | 0.1668 | 28169.1286 |
| 12 | s11_c001224 | gantry_multi_head | 11 | 1.4667 | 20197.0 | 5.313 | 0.1884 | 28001.1157 |
| 13 | s11_c001237 | gantry_multi_head | 11 | 1.5000 | 22762.0 | 6.014 | 0.1855 | 27955.2647 |
| 14 | s11_c001577 | gantry_multi_head | 11 | 1.5000 | 22857.4 | 6.021 | 0.1838 | 27889.3294 |
| 15 | s11_c001568 | gantry_multi_head | 11 | 1.5000 | 22439.3 | 6.357 | 0.1542 | 27843.1426 |

## Top Candidate Per Family

- `gantry_multi_head`: `s11_c001943` (score `31996.1146`, throughput `1.5000`, CapEx `19597.7`)
- `cartesian_multi_arm`: `s11_c000765` (score `19424.9898`, throughput `1.5000`, CapEx `30050.7`)
- `rod_link_grabber_array`: `s11_c002977` (score `15024.8964`, throughput `1.4333`, CapEx `23867.2`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `19424.9898`, throughput `1.5000`, CapEx `30050.7`
- Score margin vs global winner: `12571.1248`
- Nominal `cartesian_multi_arm` baseline: score `-11666.8725`, throughput `1.4000`, CapEx `46930.5`
- Score margin vs nominal baseline: `43662.9871`

## Sensitivity Summary

- Base winner family: `gantry_multi_head`
- Base regime label: `near_target_ranking`
- Winner changed scenarios: `[]`
- `base`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `51985.494543`
- `throughput_target_x025`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `41985.510543`
- `throughput_target_x050`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `41985.510543`
- `throughput_target_x075`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `42285.510543`
- `observed_contested_regime`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `46132.010543`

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
