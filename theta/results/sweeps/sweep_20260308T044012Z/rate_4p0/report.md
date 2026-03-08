# Theta Benchmark Report (theta_proof_point_v1)

- Run ID: `20260308T044254Z`
- Seeds: `[11, 23, 37, 51, 73]`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-119968.780566`
- top_score_stddev: `11371.161902`
- score_margin_vs_baseline_mean: `39673.204752`
- score_margin_vs_nominal_baseline_mean: `106085.565114`

## Benchmark Verdict

- label: `benchmark inconclusive`
- reason: `effective feasible coverage differs materially across families`
- reason: `ranking is being evaluated in a strongly subtarget throughput regime`

## Regime Summary

- label: `infeasible_regime_ranking`
- target_fruit_per_s: `4.0`
- winner_attainment_fraction: `0.516667`
- top10_attainment_fraction_mean: `0.508333`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.2`
- winner_place_congestion_delay_s: `0.021801`
- winner_retry_event_fraction: `0.032`
- winner_skipped_task_fraction: `0.008`
- top10_place_congestion_delay_s_mean: `0.04363`
- top10_retry_event_fraction_mean: `0.032`
- top10_skipped_task_fraction_mean: `0.008`

## Coordination Summary

- winner_reservation_delay_s: `0.544433`
- winner_shared_zone_delay_s: `0.164917`
- winner_corridor_delay_s: `0.537101`
- winner_shared_zone_conflicts: `49`
- winner_corridor_conflicts: `101`
- top10_reservation_delay_s_mean: `0.922365`
- top10_corridor_conflicts_mean: `136.2`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.9558`
- dominant_winner_family: `gantry_multi_head`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `84786.410812`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s37_c001992 | gantry_multi_head | 37 | 2.0667 | 27530.9 | 12.428 | 0.2022 | -100718.4594 |
| 2 | s37_c001336 | gantry_multi_head | 37 | 2.0667 | 29266.2 | 12.231 | 0.3546 | -101568.5569 |
| 3 | s37_c001410 | gantry_multi_head | 37 | 2.0333 | 26768.1 | 12.533 | 0.2003 | -103744.9690 |
| 4 | s37_c001103 | gantry_multi_head | 37 | 2.0333 | 29172.3 | 12.365 | 0.3541 | -105409.4915 |
| 5 | s37_c001081 | gantry_multi_head | 37 | 2.0333 | 28088.8 | 12.612 | 0.3588 | -105484.5976 |
| 6 | s37_c001955 | gantry_multi_head | 37 | 2.0667 | 32930.1 | 12.903 | 0.1969 | -105831.3897 |
| 7 | s37_c001529 | gantry_multi_head | 37 | 2.0000 | 27528.5 | 12.868 | 0.2000 | -109342.9404 |
| 8 | s37_c001531 | gantry_multi_head | 37 | 2.0333 | 32016.3 | 13.174 | 0.1997 | -109496.0392 |
| 9 | s37_c001285 | gantry_multi_head | 37 | 2.0000 | 28941.3 | 12.602 | 0.3530 | -109569.6373 |
| 10 | s37_c001267 | gantry_multi_head | 37 | 2.0000 | 28749.8 | 12.737 | 0.3575 | -110028.4533 |
| 11 | s37_c001114 | gantry_multi_head | 37 | 2.0333 | 32737.0 | 13.175 | 0.1997 | -110218.5139 |
| 12 | s37_c001723 | gantry_multi_head | 37 | 2.0333 | 32691.3 | 13.343 | 0.2001 | -110935.5701 |
| 13 | s37_c001906 | gantry_multi_head | 37 | 1.9667 | 26595.7 | 12.786 | 0.1946 | -111319.2788 |
| 14 | s37_c001423 | gantry_multi_head | 37 | 1.9667 | 27179.8 | 12.811 | 0.1911 | -111984.5714 |
| 15 | s37_c001171 | gantry_multi_head | 37 | 1.9333 | 21640.7 | 13.526 | 0.2531 | -112728.6054 |

## Top Candidate Per Family

- `gantry_multi_head`: `s37_c001992` (score `-100718.4594`, throughput `2.0667`, CapEx `27530.9`)
- `cartesian_multi_arm`: `s37_c000397` (score `-141802.5697`, throughput `1.9333`, CapEx `48001.3`)
- `rod_link_grabber_array`: `s37_c002191` (score `-178877.2319`, throughput `1.5333`, CapEx `24195.0`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-141802.5697`, throughput `1.9333`, CapEx `48001.3`
- Score margin vs global winner: `41084.1103`
- Nominal `cartesian_multi_arm` baseline: score `-201046.4042`, throughput `1.5333`, CapEx `46930.5`
- Score margin vs nominal baseline: `100327.9448`

## Sensitivity Summary

- Base winner family: `gantry_multi_head`
- Base regime label: `infeasible_regime_ranking`
- Winner changed scenarios: `[]`
- `base`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `106085.565114`
- `throughput_target_x025`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `71031.899052`
- `throughput_target_x050`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `105285.561114`
- `throughput_target_x075`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `106085.565114`
- `observed_contested_regime`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `84786.410812`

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
