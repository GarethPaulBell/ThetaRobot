# Theta Benchmark Report (theta_proof_point_v1)

- Run ID: `20260308T044739Z`
- Seeds: `[11, 23, 37, 51, 73]`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-414070.121133`
- top_score_stddev: `14086.187781`
- score_margin_vs_baseline_mean: `51056.033728`
- score_margin_vs_nominal_baseline_mean: `138170.433027`

## Benchmark Verdict

- label: `benchmark inconclusive`
- reason: `effective feasible coverage differs materially across families`
- reason: `ranking is being evaluated in a strongly subtarget throughput regime`

## Regime Summary

- label: `infeasible_regime_ranking`
- target_fruit_per_s: `8.0`
- winner_attainment_fraction: `0.270833`
- top10_attainment_fraction_mean: `0.267083`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.118852`
- winner_place_congestion_delay_s: `0.156819`
- winner_retry_event_fraction: `0.081967`
- winner_skipped_task_fraction: `0.028689`
- top10_place_congestion_delay_s_mean: `0.151762`
- top10_retry_event_fraction_mean: `0.078206`
- top10_skipped_task_fraction_mean: `0.027836`

## Coordination Summary

- winner_reservation_delay_s: `2.077722`
- winner_shared_zone_delay_s: `0.841377`
- winner_corridor_delay_s: `2.000146`
- winner_shared_zone_conflicts: `383`
- winner_corridor_conflicts: `523`
- top10_reservation_delay_s_mean: `2.161978`
- top10_corridor_conflicts_mean: `524.5`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `2.0545`
- dominant_winner_family: `gantry_multi_head`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `117165.993627`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s51_c001325 | gantry_multi_head | 51 | 2.1667 | 30981.7 | 25.328 | 0.4556 | -391738.2149 |
| 2 | s51_c001240 | gantry_multi_head | 51 | 2.1667 | 30849.2 | 25.958 | 0.4596 | -394453.7310 |
| 3 | s51_c001763 | gantry_multi_head | 51 | 2.1333 | 29893.9 | 25.690 | 0.4610 | -395675.3860 |
| 4 | s51_c001404 | gantry_multi_head | 51 | 2.2000 | 36375.5 | 26.437 | 0.4589 | -396407.2535 |
| 5 | s51_c001520 | gantry_multi_head | 51 | 2.2000 | 36356.6 | 26.448 | 0.4589 | -396439.8035 |
| 6 | s51_c001166 | gantry_multi_head | 51 | 2.1333 | 32170.7 | 26.369 | 0.5432 | -399998.9183 |
| 7 | s51_c001265 | gantry_multi_head | 51 | 2.1000 | 29162.9 | 26.190 | 0.3755 | -401507.0077 |
| 8 | s51_c001558 | gantry_multi_head | 51 | 2.1000 | 30419.4 | 26.586 | 0.4472 | -403417.8310 |
| 9 | s11_c001044 | gantry_multi_head | 11 | 2.0333 | 29942.0 | 25.241 | 0.4462 | -403651.2939 |
| 10 | s51_c001833 | gantry_multi_head | 51 | 2.1333 | 35389.0 | 26.788 | 0.4628 | -403762.1440 |
| 11 | s11_c001041 | gantry_multi_head | 11 | 2.0333 | 30870.2 | 25.204 | 0.4401 | -404358.8309 |
| 12 | s51_c001627 | gantry_multi_head | 51 | 2.1000 | 30082.7 | 26.907 | 0.4568 | -404632.0467 |
| 13 | s11_c001207 | gantry_multi_head | 11 | 2.0333 | 31016.5 | 25.302 | 0.4464 | -405003.8325 |
| 14 | s51_c001130 | gantry_multi_head | 51 | 2.0667 | 28977.8 | 26.270 | 0.3775 | -405069.8150 |
| 15 | s51_c001162 | gantry_multi_head | 51 | 2.1000 | 34192.4 | 26.539 | 0.3796 | -405788.3422 |

## Top Candidate Per Family

- `gantry_multi_head`: `s51_c001325` (score `-391738.2149`, throughput `2.1667`, CapEx `30981.7`)
- `cartesian_multi_arm`: `s11_c000763` (score `-447701.8956`, throughput `1.9000`, CapEx `40260.1`)
- `rod_link_grabber_array`: `s11_c002000` (score `-477533.8683`, throughput `1.7333`, CapEx `33749.5`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-447701.8956`, throughput `1.9000`, CapEx `40260.1`
- Score margin vs global winner: `55963.6807`
- Nominal `cartesian_multi_arm` baseline: score `-540343.4285`, throughput `1.5000`, CapEx `46930.5`
- Score margin vs nominal baseline: `148605.2136`

## Sensitivity Summary

- Base winner family: `gantry_multi_head`
- Base regime label: `infeasible_regime_ranking`
- Winner changed scenarios: `[]`
- `base`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `138170.433027`
- `throughput_target_x025`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `135770.433027`
- `throughput_target_x050`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `138170.433027`
- `throughput_target_x075`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `138170.433027`
- `observed_contested_regime`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `117165.993627`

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
