# Theta Benchmark Report (theta_proof_point_v1)

- Run ID: `20260314T035712Z`
- Seeds: `[11, 23, 37, 51, 73]`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-415789.193133`
- top_score_stddev: `14334.588474`
- score_margin_vs_baseline_mean: `51139.762528`
- score_margin_vs_nominal_baseline_mean: `138928.749627`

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
- winner_pick_zone_conflicts: `151`
- winner_place_zone_conflicts: `397`
- winner_blocked_release_events: `913`
- winner_shared_zone_occupied_fraction: `0.983859`
- winner_corridor_occupied_fraction: `0.773032`
- top10_reservation_delay_s_mean: `2.161978`
- top10_corridor_conflicts_mean: `524.5`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `2.0545`
- dominant_winner_family: `gantry_multi_head`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `117924.310227`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s51_c001325 | gantry_multi_head | 51 | 2.1667 | 30981.7 | 25.328 | 0.6100 | -393127.5269 |
| 2 | s51_c001240 | gantry_multi_head | 51 | 2.1667 | 30849.2 | 25.958 | 0.6177 | -395875.8390 |
| 3 | s51_c001763 | gantry_multi_head | 51 | 2.1333 | 29893.9 | 25.690 | 0.6154 | -397065.2740 |
| 4 | s51_c001404 | gantry_multi_head | 51 | 2.2000 | 36375.5 | 26.437 | 0.6140 | -397803.2075 |
| 5 | s51_c001520 | gantry_multi_head | 51 | 2.2000 | 36356.6 | 26.448 | 0.6140 | -397836.4865 |
| 6 | s51_c001166 | gantry_multi_head | 51 | 2.1333 | 32170.7 | 26.369 | 0.6271 | -400754.4053 |
| 7 | s51_c001265 | gantry_multi_head | 51 | 2.1000 | 29162.9 | 26.190 | 0.5894 | -403432.0357 |
| 8 | s51_c001558 | gantry_multi_head | 51 | 2.1000 | 30419.4 | 26.586 | 0.6146 | -404924.7460 |
| 9 | s11_c001044 | gantry_multi_head | 11 | 2.0333 | 29942.0 | 25.241 | 0.6031 | -405063.9339 |
| 10 | s51_c001833 | gantry_multi_head | 51 | 2.1333 | 35389.0 | 26.788 | 0.6197 | -405173.8570 |
| 11 | s11_c001041 | gantry_multi_head | 11 | 2.0333 | 30870.2 | 25.204 | 0.5989 | -405788.8679 |
| 12 | s51_c001627 | gantry_multi_head | 51 | 2.1000 | 30082.7 | 26.907 | 0.6203 | -406103.5377 |
| 13 | s11_c001207 | gantry_multi_head | 11 | 2.0333 | 31016.5 | 25.302 | 0.6039 | -406421.2515 |
| 14 | s11_c001782 | gantry_multi_head | 11 | 2.0333 | 32301.4 | 25.505 | 0.6110 | -406873.9766 |
| 15 | s51_c001130 | gantry_multi_head | 51 | 2.0667 | 28977.8 | 26.270 | 0.5911 | -406991.9000 |

## Top Candidate Per Family

- `gantry_multi_head`: `s51_c001325` (score `-393127.5269`, throughput `2.1667`, CapEx `30981.7`)
- `cartesian_multi_arm`: `s11_c000763` (score `-449703.3606`, throughput `1.9000`, CapEx `40260.1`)
- `rod_link_grabber_array`: `s11_c002000` (score `-478857.8673`, throughput `1.7333`, CapEx `33749.5`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-449703.3606`, throughput `1.9000`, CapEx `40260.1`
- Score margin vs global winner: `56575.8337`
- Nominal `cartesian_multi_arm` baseline: score `-542794.8395`, throughput `1.5000`, CapEx `46930.5`
- Score margin vs nominal baseline: `149667.3126`

## Sensitivity Summary

- Base winner family: `gantry_multi_head`
- Base regime label: `infeasible_regime_ranking`
- Winner changed scenarios: `[]`
- `base`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `138928.749627`
- `throughput_target_x025`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `136528.749627`
- `throughput_target_x050`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `138928.749627`
- `throughput_target_x075`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `138928.749627`
- `observed_contested_regime`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `117924.310227`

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
