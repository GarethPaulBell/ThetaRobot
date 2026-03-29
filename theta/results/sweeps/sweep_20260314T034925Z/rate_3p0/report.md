# Theta Benchmark Report (theta_proof_point_v1)

- Run ID: `20260314T035109Z`
- Seeds: `[11, 23, 37, 51, 73]`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-40272.50685`
- top_score_stddev: `9497.521483`
- score_margin_vs_baseline_mean: `39908.452518`
- score_margin_vs_nominal_baseline_mean: `106492.59215`

## Benchmark Verdict

- label: `benchmark inconclusive`
- reason: `effective feasible coverage differs materially across families`
- reason: `ranking is being evaluated in a strongly subtarget throughput regime`

## Regime Summary

- label: `infeasible_regime_ranking`
- target_fruit_per_s: `3.0`
- winner_attainment_fraction: `0.688889`
- top10_attainment_fraction_mean: `0.662222`

## Flow Realism Summary

- winner_burst_arrival_fraction: `0.210526`
- winner_place_congestion_delay_s: `0.051856`
- winner_retry_event_fraction: `0.021053`
- winner_skipped_task_fraction: `0.0`
- top10_place_congestion_delay_s_mean: `0.042096`
- top10_retry_event_fraction_mean: `0.025445`
- top10_skipped_task_fraction_mean: `0.004301`

## Coordination Summary

- winner_reservation_delay_s: `1.118001`
- winner_shared_zone_delay_s: `0.377327`
- winner_corridor_delay_s: `1.106317`
- winner_shared_zone_conflicts: `83`
- winner_corridor_conflicts: `124`
- winner_pick_zone_conflicts: `22`
- winner_place_zone_conflicts: `85`
- winner_blocked_release_events: `201`
- winner_shared_zone_occupied_fraction: `0.451057`
- winner_corridor_occupied_fraction: `0.354402`
- top10_reservation_delay_s_mean: `1.04188`
- top10_corridor_conflicts_mean: `113.8`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `2.0076`
- dominant_winner_family: `gantry_multi_head`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `83167.752274`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s37_c001336 | gantry_multi_head | 37 | 2.0667 | 29266.2 | 8.778 | 0.3739 | -26056.8631 |
| 2 | s37_c001285 | gantry_multi_head | 37 | 2.0333 | 28941.3 | 9.032 | 0.3818 | -30299.1709 |
| 3 | s37_c001103 | gantry_multi_head | 37 | 2.0333 | 29172.3 | 9.013 | 0.3843 | -30481.2758 |
| 4 | s37_c001081 | gantry_multi_head | 37 | 2.0000 | 28088.8 | 9.122 | 0.3855 | -33239.5957 |
| 5 | s23_c001381 | gantry_multi_head | 23 | 2.0000 | 28178.2 | 9.195 | 0.3890 | -33627.2629 |
| 6 | s23_c001051 | gantry_multi_head | 23 | 2.0000 | 29173.7 | 9.052 | 0.3882 | -33960.4672 |
| 7 | s37_c001353 | gantry_multi_head | 37 | 1.9333 | 20521.7 | 9.717 | 0.3770 | -35501.2291 |
| 8 | s37_c001171 | gantry_multi_head | 37 | 1.9333 | 21640.7 | 9.615 | 0.3744 | -36151.4934 |
| 9 | s37_c001155 | gantry_multi_head | 37 | 1.9333 | 21373.5 | 10.033 | 0.4038 | -36370.3722 |
| 10 | s37_c001241 | gantry_multi_head | 37 | 1.9333 | 21966.7 | 10.083 | 0.4041 | -37178.3153 |
| 11 | s37_c001735 | gantry_multi_head | 37 | 1.9333 | 21444.9 | 10.368 | 0.4085 | -37950.2651 |
| 12 | s37_c001446 | gantry_multi_head | 37 | 1.9333 | 23291.4 | 10.377 | 0.3759 | -38859.5140 |
| 13 | s23_c001803 | gantry_multi_head | 23 | 1.9667 | 29051.6 | 9.478 | 0.3959 | -39195.0270 |
| 14 | s37_c001273 | gantry_multi_head | 37 | 1.9333 | 23613.1 | 10.427 | 0.3742 | -39381.7837 |
| 15 | s23_c001141 | gantry_multi_head | 23 | 1.9667 | 30590.7 | 9.558 | 0.4144 | -39536.7779 |

## Top Candidate Per Family

- `gantry_multi_head`: `s37_c001336` (score `-26056.8631`, throughput `2.0667`, CapEx `29266.2`)
- `cartesian_multi_arm`: `s37_c000991` (score `-62208.2349`, throughput `1.8333`, CapEx `31634.1`)
- `rod_link_grabber_array`: `s37_c002718` (score `-97656.6561`, throughput `1.6000`, CapEx `31924.7`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-62208.2349`, throughput `1.8333`, CapEx `31634.1`
- Score margin vs global winner: `36151.3718`
- Nominal `cartesian_multi_arm` baseline: score `-127244.5376`, throughput `1.4667`, CapEx `46930.5`
- Score margin vs nominal baseline: `101187.6745`

## Sensitivity Summary

- Base winner family: `gantry_multi_head`
- Base regime label: `infeasible_regime_ranking`
- Winner changed scenarios: `[]`
- `base`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `106492.59215`
- `throughput_target_x025`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `67621.177214`
- `throughput_target_x050`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `79221.181214`
- `throughput_target_x075`: winner `gantry_multi_head`, agreement `1.0`, regime `contested_but_subtarget`, margin vs nominal baseline `106492.59215`
- `observed_contested_regime`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `83167.752274`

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
