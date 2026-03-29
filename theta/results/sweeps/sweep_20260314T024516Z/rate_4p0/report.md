# Theta Benchmark Report (theta_proof_point_v1)

- Run ID: `20260314T024754Z`
- Seeds: `[11, 23, 37, 51, 73]`

## Reproducibility

- seed_count: `5`
- winner_family_agreement_fraction: `1.0`
- top_score_mean: `-120581.666671`
- top_score_stddev: `10974.935262`
- score_margin_vs_baseline_mean: `40287.270648`
- score_margin_vs_nominal_baseline_mean: `107871.830609`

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
- winner_place_congestion_delay_s: `0.062245`
- winner_retry_event_fraction: `0.032`
- winner_skipped_task_fraction: `0.008`
- top10_place_congestion_delay_s_mean: `0.04363`
- top10_retry_event_fraction_mean: `0.032`
- top10_skipped_task_fraction_mean: `0.008`

## Coordination Summary

- winner_reservation_delay_s: `1.267532`
- winner_shared_zone_delay_s: `0.515797`
- winner_corridor_delay_s: `1.207144`
- winner_shared_zone_conflicts: `126`
- winner_corridor_conflicts: `172`
- winner_pick_zone_conflicts: `36`
- winner_place_zone_conflicts: `121`
- winner_blocked_release_events: `294`
- winner_shared_zone_occupied_fraction: `0.606324`
- winner_corridor_occupied_fraction: `0.476398`
- top10_reservation_delay_s_mean: `0.922365`
- top10_corridor_conflicts_mean: `136.2`

## Contested Regime Lens

- available: `True`
- derived_target_fruit_per_s: `1.9607`
- dominant_winner_family: `gantry_multi_head`
- regime_label: `near_target_ranking`
- score_margin_vs_nominal_baseline_mean: `86428.553307`

## Global Leaderboard (Top 15)

| Rank | Candidate | Family | Seed | Throughput | CapEx | Complexity | Conflicts | Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | s37_c001336 | gantry_multi_head | 37 | 2.0667 | 29266.2 | 12.231 | 0.4438 | -102371.5819 |
| 2 | s37_c001992 | gantry_multi_head | 37 | 2.0667 | 27530.9 | 12.428 | 0.4166 | -102648.0324 |
| 3 | s37_c001410 | gantry_multi_head | 37 | 2.0333 | 26768.1 | 12.533 | 0.4171 | -105696.6100 |
| 4 | s37_c001103 | gantry_multi_head | 37 | 2.0333 | 29172.3 | 12.365 | 0.4453 | -106230.3185 |
| 5 | s37_c001081 | gantry_multi_head | 37 | 2.0333 | 28088.8 | 12.612 | 0.4508 | -106312.7146 |
| 6 | s37_c001955 | gantry_multi_head | 37 | 2.0667 | 32930.1 | 12.903 | 0.4109 | -107757.3897 |
| 7 | s37_c001285 | gantry_multi_head | 37 | 2.0000 | 28941.3 | 12.602 | 0.4477 | -110421.4243 |
| 8 | s37_c001267 | gantry_multi_head | 37 | 2.0000 | 28749.8 | 12.737 | 0.4517 | -110875.5603 |
| 9 | s37_c001529 | gantry_multi_head | 37 | 2.0000 | 27528.5 | 12.868 | 0.4228 | -111348.7164 |
| 10 | s37_c001531 | gantry_multi_head | 37 | 2.0333 | 32016.3 | 13.174 | 0.4154 | -111437.2132 |
| 11 | s37_c001114 | gantry_multi_head | 37 | 2.0333 | 32737.0 | 13.175 | 0.4154 | -112159.8859 |
| 12 | s37_c001723 | gantry_multi_head | 37 | 2.0333 | 32691.3 | 13.343 | 0.4186 | -112902.1691 |
| 13 | s37_c001906 | gantry_multi_head | 37 | 1.9667 | 26595.7 | 12.786 | 0.4201 | -113348.2568 |
| 14 | s37_c001423 | gantry_multi_head | 37 | 1.9667 | 27179.8 | 12.811 | 0.4188 | -114033.9434 |
| 15 | s11_c001044 | gantry_multi_head | 11 | 1.9667 | 29942.0 | 12.864 | 0.4400 | -114164.8197 |

## Top Candidate Per Family

- `gantry_multi_head`: `s37_c001336` (score `-102371.5819`, throughput `2.0667`, CapEx `29266.2`)
- `cartesian_multi_arm`: `s37_c000397` (score `-144011.5117`, throughput `1.9333`, CapEx `48001.3`)
- `rod_link_grabber_array`: `s37_c002191` (score `-180762.0839`, throughput `1.5333`, CapEx `24195.0`)

## Baseline Comparison

- Best searched `cartesian_multi_arm`: score `-144011.5117`, throughput `1.9333`, CapEx `48001.3`
- Score margin vs global winner: `41639.9297`
- Nominal `cartesian_multi_arm` baseline: score `-203476.1342`, throughput `1.5333`, CapEx `46930.5`
- Score margin vs nominal baseline: `101104.5523`

## Sensitivity Summary

- Base winner family: `gantry_multi_head`
- Base regime label: `infeasible_regime_ranking`
- Winner changed scenarios: `[]`
- `base`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `107871.830609`
- `throughput_target_x025`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `72402.625987`
- `throughput_target_x050`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `107071.826609`
- `throughput_target_x075`: winner `gantry_multi_head`, agreement `1.0`, regime `infeasible_regime_ranking`, margin vs nominal baseline `107871.830609`
- `observed_contested_regime`: winner `gantry_multi_head`, agreement `1.0`, regime `near_target_ranking`, margin vs nominal baseline `86428.553307`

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
