# Theta Benchmark Report (theta_proof_point_v1)

- Run ID: `20260314T024612Z`
- Seeds: `[11, 23, 37, 51, 73]`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `25954.790354`
- top_score_stddev: `5213.443942`
- score_margin_vs_baseline_mean: `30914.610304`
- score_margin_vs_nominal_baseline_mean: `95104.111134`

## Benchmark Verdict

- label: `benchmark inconclusive`
- reason: `effective feasible coverage differs materially across families`

## Regime Summary

- label: `near_target_ranking`
- target_fruit_per_s: `2.0`
- winner_attainment_fraction: `0.933334`
- top10_attainment_fraction_mean: `0.936667`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.129032`
- winner_place_congestion_delay_s: `0.011064`
- winner_retry_event_fraction: `0.064516`
- winner_skipped_task_fraction: `0.0`
- top10_place_congestion_delay_s_mean: `0.033873`
- top10_retry_event_fraction_mean: `0.053098`
- top10_skipped_task_fraction_mean: `0.003175`

## Coordination Summary

- winner_reservation_delay_s: `0.834812`
- winner_shared_zone_delay_s: `0.467186`
- winner_corridor_delay_s: `0.809148`
- winner_shared_zone_conflicts: `54`
- winner_corridor_conflicts: `64`
- winner_pick_zone_conflicts: `5`
- winner_place_zone_conflicts: `62`
- winner_blocked_release_events: `100`
- winner_shared_zone_occupied_fraction: `0.365859`
- winner_corridor_occupied_fraction: `0.287461`
- top10_reservation_delay_s_mean: `0.95846`
- top10_corridor_conflicts_mean: `68.1`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.9012`
- dominant_winner_family: `gantry_multi_head`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `74382.56632`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s23_c001173 | gantry_multi_head | 23 | 1.8667 | 21695.8 | 6.847 | 0.3362 | 31743.2438 |
| 2 | s23_c001912 | gantry_multi_head | 23 | 1.8667 | 22387.5 | 7.358 | 0.3369 | 30461.7006 |
| 3 | s23_c001383 | gantry_multi_head | 23 | 1.8667 | 23206.6 | 7.356 | 0.3348 | 29684.0683 |
| 4 | s37_c001285 | gantry_multi_head | 37 | 1.9000 | 28941.3 | 6.346 | 0.2745 | 29429.7844 |
| 5 | s23_c001385 | gantry_multi_head | 23 | 1.8667 | 23131.8 | 7.424 | 0.3490 | 29332.2319 |
| 6 | s11_c001420 | gantry_multi_head | 11 | 1.9000 | 28152.0 | 6.551 | 0.3183 | 28974.4103 |
| 7 | s23_c001372 | gantry_multi_head | 23 | 1.8333 | 21490.4 | 7.018 | 0.3396 | 27848.6135 |
| 8 | s23_c001077 | gantry_multi_head | 23 | 1.8667 | 25164.2 | 8.060 | 0.3312 | 26930.6977 |
| 9 | s23_c001126 | gantry_multi_head | 23 | 1.8667 | 25240.0 | 8.054 | 0.3295 | 26926.8932 |
| 10 | s11_c001044 | gantry_multi_head | 11 | 1.9000 | 29942.0 | 7.028 | 0.2999 | 26811.9590 |
| 11 | s23_c001822 | gantry_multi_head | 23 | 1.8333 | 22589.3 | 7.378 | 0.3431 | 26749.2299 |
| 12 | s23_c001381 | gantry_multi_head | 23 | 1.8667 | 28178.2 | 6.412 | 0.3072 | 26220.8557 |
| 13 | s23_c001708 | gantry_multi_head | 23 | 1.8667 | 25386.9 | 8.173 | 0.3525 | 26055.3332 |
| 14 | s23_c001742 | gantry_multi_head | 23 | 1.8667 | 25562.5 | 8.157 | 0.3516 | 25955.5572 |
| 15 | s11_c001207 | gantry_multi_head | 11 | 1.9000 | 31016.5 | 7.046 | 0.3008 | 25652.1392 |

## Top Candidate Per Family

- `gantry_multi_head`: `s23_c001173` (score `31743.2438`, throughput `1.8667`, CapEx `21695.8`)
- `cartesian_multi_arm`: `s23_c000435` (score `3497.8591`, throughput `1.7333`, CapEx `32098.5`)
- `rod_link_grabber_array`: `s11_c002138` (score `-9979.7469`, throughput `1.6000`, CapEx `27432.9`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `3497.8591`, throughput `1.7333`, CapEx `32098.5`
- Score margin vs global winner: `28245.3846`
- Nominal `cartesian_multi_arm` baseline: score `-61917.5782`, throughput `1.3333`, CapEx `46930.5`
- Score margin vs nominal baseline: `93660.8220`

## Sensitivity Summary

- Base winner family: `gantry_multi_head`
- Base regime label: `near_target_ranking`
- Winner changed scenarios: `[]`
- `base`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `95104.111134`
- `throughput_target_x025`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `60302.104683`
- `throughput_target_x050`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `60302.104683`
- `throughput_target_x075`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `74302.096683`
- `observed_contested_regime`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `74382.56632`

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
