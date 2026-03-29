# Theta Benchmark Report (theta_proof_point_v1)

- Run ID: `20260314T035515Z`
- Seeds: `[11, 23, 37, 51, 73]`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-268833.218126`
- top_score_stddev: `14361.161302`
- score_margin_vs_baseline_mean: `52953.551622`
- score_margin_vs_nominal_baseline_mean: `128182.897894`

## Benchmark Verdict

- label: `benchmark inconclusive`
- reason: `effective feasible coverage differs materially across families`
- reason: `ranking is being evaluated in a strongly subtarget throughput regime`

## Regime Summary

- label: `infeasible_regime_ranking`
- target_fruit_per_s: `6.0`
- winner_attainment_fraction: `0.35`
- top10_attainment_fraction_mean: `0.348333`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.16129`
- winner_place_congestion_delay_s: `0.043995`
- winner_retry_event_fraction: `0.037634`
- winner_skipped_task_fraction: `0.021505`
- top10_place_congestion_delay_s_mean: `0.118722`
- top10_retry_event_fraction_mean: `0.036594`
- top10_skipped_task_fraction_mean: `0.020447`

## Coordination Summary

- winner_reservation_delay_s: `1.382979`
- winner_shared_zone_delay_s: `0.515133`
- winner_corridor_delay_s: `1.338495`
- winner_shared_zone_conflicts: `177`
- winner_corridor_conflicts: `285`
- winner_pick_zone_conflicts: `50`
- winner_place_zone_conflicts: `181`
- winner_blocked_release_events: `438`
- winner_shared_zone_occupied_fraction: `0.915585`
- winner_corridor_occupied_fraction: `0.719388`
- top10_reservation_delay_s_mean: `1.84832`
- top10_corridor_conflicts_mean: `353.4`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `2.0153`
- dominant_winner_family: `gantry_multi_head`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `105304.748894`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s37_c001081 | gantry_multi_head | 37 | 2.1000 | 28088.8 | 19.306 | 0.5342 | -250672.5753 |
| 2 | s37_c001336 | gantry_multi_head | 37 | 2.1000 | 29266.2 | 19.104 | 0.5289 | -250891.2535 |
| 3 | s37_c001149 | gantry_multi_head | 37 | 2.1333 | 30846.9 | 20.008 | 0.5596 | -251809.7452 |
| 4 | s11_c001782 | gantry_multi_head | 11 | 2.1000 | 32301.4 | 19.772 | 0.5603 | -253730.4976 |
| 5 | s37_c001103 | gantry_multi_head | 37 | 2.0667 | 29172.3 | 19.308 | 0.5306 | -255068.3680 |
| 6 | s37_c001267 | gantry_multi_head | 37 | 2.0667 | 28749.8 | 19.486 | 0.5349 | -255481.0304 |
| 7 | s37_c001890 | gantry_multi_head | 37 | 2.1333 | 35797.3 | 20.397 | 0.5534 | -256063.4526 |
| 8 | s37_c001285 | gantry_multi_head | 37 | 2.0667 | 28941.3 | 19.582 | 0.5346 | -256113.5511 |
| 9 | s11_c001271 | gantry_multi_head | 11 | 2.0667 | 34330.6 | 19.931 | 0.5266 | -260647.6341 |
| 10 | s37_c001911 | gantry_multi_head | 37 | 2.0667 | 31792.3 | 20.785 | 0.5660 | -261140.9138 |
| 11 | s11_c001420 | gantry_multi_head | 11 | 2.0000 | 28152.0 | 19.448 | 0.5274 | -261379.1595 |
| 12 | s37_c001504 | gantry_multi_head | 37 | 2.0667 | 34326.6 | 20.233 | 0.5366 | -262062.1201 |
| 13 | s11_c001878 | gantry_multi_head | 11 | 2.0000 | 29897.9 | 19.642 | 0.5441 | -262424.6716 |
| 14 | s37_c001322 | gantry_multi_head | 37 | 2.0333 | 30397.7 | 20.274 | 0.5596 | -262584.4734 |
| 15 | s11_c001044 | gantry_multi_head | 11 | 2.0000 | 29942.0 | 19.765 | 0.5428 | -263050.7289 |

## Top Candidate Per Family

- `gantry_multi_head`: `s37_c001081` (score `-250672.5753`, throughput `2.1000`, CapEx `28088.8`)
- `cartesian_multi_arm`: `s11_c000763` (score `-307733.3038`, throughput `1.8000`, CapEx `40260.1`)
- `rod_link_grabber_array`: `s37_c002576` (score `-336504.4316`, throughput `1.6333`, CapEx `27216.1`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-307733.3038`, throughput `1.8000`, CapEx `40260.1`
- Score margin vs global winner: `57060.7285`
- Nominal `cartesian_multi_arm` baseline: score `-385147.7688`, throughput `1.4000`, CapEx `46930.5`
- Score margin vs nominal baseline: `134475.1935`

## Sensitivity Summary

- Base winner family: `gantry_multi_head`
- Base regime label: `infeasible_regime_ranking`
- Winner changed scenarios: `[]`
- `base`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `128182.897894`
- `throughput_target_x025`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `100982.893894`
- `throughput_target_x050`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `128182.897894`
- `throughput_target_x075`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `128182.897894`
- `observed_contested_regime`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `105304.748894`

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
