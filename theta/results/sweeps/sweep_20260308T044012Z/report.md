# Theta Regime Sweep Report (theta_proof_point_v1)

- Sweep ID: `20260308T044012Z`
- Evaluated arrival rates: `0.5`, `1.0`, `1.5`, `2.0`, `3.0`, `4.0`, `5.0`, `6.0`, `8.0`

## Executive Summary

- Primary comparative benchmark selected at `2.0` fruit/s (`contested`).
- Selection rationale: `Selected 2.0 fruit/s as the highest contested rate. The rate is labeled contested, at least two families clear the feasible-candidate floor of 10, and deficit-plus-waiting dominance is 0.082989.`
- Observed regimes across sweep: `{'contested': 4, 'edge': 3, 'stress': 2}`
- `8.0 fruit/s` is classified as `stress` with top family `gantry_multi_head`.
- Top-family ordering stable across rates: `True`.

## Comparative vs Stress Interpretation

- Comparative benchmark: `2.0` fruit/s, top family `gantry_multi_head`, regime `contested`.
- Stress benchmark: `8.0 fruit/s`, top family `gantry_multi_head`, regime `stress`.
- Interpret stress-regime winners as overload behavior unless the primary comparative rate agrees.

## Table A: Family Frontier By Rate

| Arrival Rate | Family | Best Throughput | Attainment | Feasible Count | Feasible Fraction | Best Score | Regime |
|---:|---|---:|---:|---:|---:|---:|---|
| 0.5 | cartesian_multi_arm | 0.5333 | 1.0667 | 1563 | 0.3123 | -14307.6492 | contested |
| 0.5 | gantry_multi_head | 0.5333 | 1.0667 | 1836 | 0.3672 | -2797.5141 | contested |
| 0.5 | rod_link_grabber_array | 0.5333 | 1.0667 | 929 | 0.1858 | -2965.9195 | contested |
| 1.0 | cartesian_multi_arm | 1.0000 | 1.0000 | 1563 | 0.3123 | 4117.6610 | contested |
| 1.0 | gantry_multi_head | 1.0000 | 1.0000 | 1836 | 0.3672 | 15680.5274 | contested |
| 1.0 | rod_link_grabber_array | 0.9667 | 0.9667 | 929 | 0.1858 | 10198.1442 | contested |
| 1.5 | cartesian_multi_arm | 1.5000 | 1.0000 | 1563 | 0.3123 | 20258.5878 | contested |
| 1.5 | gantry_multi_head | 1.5000 | 1.0000 | 1836 | 0.3672 | 33065.2426 | contested |
| 1.5 | rod_link_grabber_array | 1.4333 | 0.9556 | 929 | 0.1858 | 15669.4854 | contested |
| 2.0 | cartesian_multi_arm | 1.7333 | 0.8667 | 1563 | 0.3123 | 3694.5451 | contested |
| 2.0 | gantry_multi_head | 1.8667 | 0.9333 | 1836 | 0.3672 | 32175.2078 | contested |
| 2.0 | rod_link_grabber_array | 1.6000 | 0.8000 | 929 | 0.1858 | -10090.8249 | contested |
| 3.0 | cartesian_multi_arm | 1.8333 | 0.6111 | 1563 | 0.3123 | -61801.5789 | edge |
| 3.0 | gantry_multi_head | 2.0667 | 0.6889 | 1836 | 0.3672 | -25489.1791 | edge |
| 3.0 | rod_link_grabber_array | 1.6000 | 0.5333 | 929 | 0.1858 | -97351.7181 | edge |
| 4.0 | cartesian_multi_arm | 1.9333 | 0.4833 | 1563 | 0.3123 | -141802.5697 | edge |
| 4.0 | gantry_multi_head | 2.0667 | 0.5167 | 1836 | 0.3672 | -100718.4594 | edge |
| 4.0 | rod_link_grabber_array | 1.5333 | 0.3833 | 929 | 0.1858 | -178877.2319 | edge |
| 5.0 | cartesian_multi_arm | 1.9667 | 0.3933 | 1563 | 0.3123 | -224073.6872 | edge |
| 5.0 | gantry_multi_head | 2.0333 | 0.4067 | 1836 | 0.3672 | -180310.5246 | edge |
| 5.0 | rod_link_grabber_array | 1.6333 | 0.3267 | 929 | 0.1858 | -250635.0085 | edge |
| 6.0 | cartesian_multi_arm | 1.8000 | 0.3000 | 1563 | 0.3123 | -306131.6998 | stress |
| 6.0 | gantry_multi_head | 2.1000 | 0.3500 | 1836 | 0.3672 | -249164.5353 | stress |
| 6.0 | rod_link_grabber_array | 1.6333 | 0.2722 | 929 | 0.1858 | -335733.4286 | stress |
| 8.0 | cartesian_multi_arm | 1.9000 | 0.2375 | 1563 | 0.3123 | -447701.8956 | stress |
| 8.0 | gantry_multi_head | 2.1667 | 0.2708 | 1836 | 0.3672 | -391738.2149 | stress |
| 8.0 | rod_link_grabber_array | 1.7333 | 0.2167 | 929 | 0.1858 | -477533.8683 | stress |

## Table B: Score Dominance By Rate

| Arrival Rate | Throughput Reward % | Deficit Penalty % | Waiting Penalty % | Conflict Penalty % | Cost + Complexity % | Regime |
|---:|---:|---:|---:|---:|---:|---|
| 0.5 | 46.9% | 0.0% | 0.0% | 0.0% | 52.0% | contested |
| 1.0 | 62.2% | 0.0% | 0.2% | 0.3% | 37.2% | contested |
| 1.5 | 69.0% | 0.0% | 0.4% | 0.7% | 29.9% | contested |
| 2.0 | 63.7% | 6.8% | 1.5% | 2.2% | 25.5% | contested |
| 3.0 | 43.3% | 29.3% | 4.8% | 1.5% | 20.9% | edge |
| 4.0 | 31.1% | 43.6% | 8.7% | 0.7% | 16.0% | edge |
| 5.0 | 23.7% | 51.9% | 9.6% | 0.9% | 13.8% | edge |
| 6.0 | 20.1% | 56.1% | 10.6% | 0.8% | 12.3% | stress |
| 8.0 | 15.3% | 61.9% | 11.1% | 0.7% | 10.9% | stress |

## Table C: Regime Summary

| Arrival Rate | Top Family | Second Family Gap | Families Near Target | Regime | Use For Claims |
|---:|---|---:|---:|---|---|
| 0.5 | gantry_multi_head | 168.4054 | 3 | contested | False |
| 1.0 | gantry_multi_head | 5482.3832 | 3 | contested | False |
| 1.5 | gantry_multi_head | 12806.6548 | 3 | contested | False |
| 2.0 | gantry_multi_head | 28480.6626 | 3 | contested | True |
| 3.0 | gantry_multi_head | 36312.3998 | 0 | edge | False |
| 4.0 | gantry_multi_head | 41084.1103 | 0 | edge | False |
| 5.0 | gantry_multi_head | 43763.1626 | 0 | edge | False |
| 6.0 | gantry_multi_head | 56967.1646 | 0 | stress | False |
| 8.0 | gantry_multi_head | 55963.6807 | 0 | stress | False |

## Selection Diagnostics

- policy result: `highest_contested`
- qualified rates: `[{'arrival_rate_fruit_per_s': 0.5, 'regime_label': 'contested'}, {'arrival_rate_fruit_per_s': 1.0, 'regime_label': 'contested'}, {'arrival_rate_fruit_per_s': 1.5, 'regime_label': 'contested'}, {'arrival_rate_fruit_per_s': 2.0, 'regime_label': 'contested'}, {'arrival_rate_fruit_per_s': 3.0, 'regime_label': 'edge'}, {'arrival_rate_fruit_per_s': 4.0, 'regime_label': 'edge'}, {'arrival_rate_fruit_per_s': 5.0, 'regime_label': 'edge'}]`
- rejected rates: `[{'arrival_rate_fruit_per_s': 6.0, 'regime_label': 'stress', 'reasons': ['regime is stress-classified']}, {'arrival_rate_fruit_per_s': 8.0, 'regime_label': 'stress', 'reasons': ['regime is stress-classified', 'deficit_plus_waiting_fraction 0.730023 exceeds threshold 0.700000']}]`
