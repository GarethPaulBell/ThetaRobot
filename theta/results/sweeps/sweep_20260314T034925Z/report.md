# Theta Regime Sweep Report (theta_proof_point_v1)

- Sweep ID: `20260314T034925Z`
- Evaluated arrival rates: `0.5`, `1.0`, `1.5`, `2.0`, `3.0`, `4.0`, `5.0`, `6.0`, `8.0`
- Declared primary comparative target: `2.0` fruit/s
- Declared engineering stretch target: `3.0` fruit/s
- Declared stress target: `8.0` fruit/s

## Executive Summary

- Primary comparative benchmark selected at `2.0` fruit/s (`contested`).
- The selected comparative benchmark matches the declared primary comparative target.
- Selection rationale: `Selected 2.0 fruit/s as the highest contested rate. The rate is labeled contested, at least two families clear the feasible-candidate floor of 10, and deficit-plus-waiting dominance is 0.082684.`
- Observed regimes across sweep: `{'contested': 4, 'edge': 3, 'stress': 2}`
- `8.0 fruit/s` is classified as `stress` with top family `gantry_multi_head`.
- Top-family ordering stable across rates: `True`.

## Comparative vs Stress Interpretation

- Comparative benchmark: `2.0` fruit/s, top family `gantry_multi_head`, regime `contested`.
- Engineering stretch target: `3.0` fruit/s, top family `gantry_multi_head`, regime `edge`.
- Stress benchmark: `8.0 fruit/s`, top family `gantry_multi_head`, regime `stress`.
- Interpret stress-regime winners as overload behavior unless the primary comparative rate agrees.

## Table A: Family Frontier By Rate

| Arrival Rate | Family | Best Throughput | Attainment | Feasible Count | Feasible Fraction | Best Score | Regime |
|---:|---|---:|---:|---:|---:|---:|---|
| 0.5 | cartesian_multi_arm | 0.5333 | 1.0667 | 1563 | 0.3123 | -14967.1782 | contested |
| 0.5 | gantry_multi_head | 0.5333 | 1.0667 | 1836 | 0.3672 | -3384.9261 | contested |
| 0.5 | rod_link_grabber_array | 0.5333 | 1.0667 | 929 | 0.1858 | -3738.4435 | contested |
| 1.0 | cartesian_multi_arm | 1.0000 | 1.0000 | 1563 | 0.3123 | 2935.8440 | contested |
| 1.0 | gantry_multi_head | 1.0000 | 1.0000 | 1836 | 0.3672 | 14585.0204 | contested |
| 1.0 | rod_link_grabber_array | 0.9667 | 0.9667 | 929 | 0.1858 | 8910.3342 | contested |
| 1.5 | cartesian_multi_arm | 1.5000 | 1.0000 | 1563 | 0.3123 | 19424.9898 | contested |
| 1.5 | gantry_multi_head | 1.5000 | 1.0000 | 1836 | 0.3672 | 31996.1146 | contested |
| 1.5 | rod_link_grabber_array | 1.4333 | 0.9556 | 929 | 0.1858 | 15024.8964 | contested |
| 2.0 | cartesian_multi_arm | 1.7333 | 0.8667 | 1563 | 0.3123 | 3497.8591 | contested |
| 2.0 | gantry_multi_head | 1.8667 | 0.9333 | 1836 | 0.3672 | 31743.2438 | contested |
| 2.0 | rod_link_grabber_array | 1.6000 | 0.8000 | 929 | 0.1858 | -9979.7469 | contested |
| 3.0 | cartesian_multi_arm | 1.8333 | 0.6111 | 1563 | 0.3123 | -62208.2349 | edge |
| 3.0 | gantry_multi_head | 2.0667 | 0.6889 | 1836 | 0.3672 | -26056.8631 | edge |
| 3.0 | rod_link_grabber_array | 1.6000 | 0.5333 | 929 | 0.1858 | -97656.6561 | edge |
| 4.0 | cartesian_multi_arm | 1.9333 | 0.4833 | 1563 | 0.3123 | -144011.5117 | edge |
| 4.0 | gantry_multi_head | 2.0667 | 0.5167 | 1836 | 0.3672 | -102371.5819 | edge |
| 4.0 | rod_link_grabber_array | 1.5333 | 0.3833 | 929 | 0.1858 | -180762.0839 | edge |
| 5.0 | cartesian_multi_arm | 1.9667 | 0.3933 | 1563 | 0.3123 | -224748.3902 | edge |
| 5.0 | gantry_multi_head | 2.0333 | 0.4067 | 1836 | 0.3672 | -181535.5866 | edge |
| 5.0 | rod_link_grabber_array | 1.6333 | 0.3267 | 929 | 0.1858 | -251073.0835 | edge |
| 6.0 | cartesian_multi_arm | 1.8000 | 0.3000 | 1563 | 0.3123 | -307733.3038 | stress |
| 6.0 | gantry_multi_head | 2.1000 | 0.3500 | 1836 | 0.3672 | -250672.5753 | stress |
| 6.0 | rod_link_grabber_array | 1.6333 | 0.2722 | 929 | 0.1858 | -336504.4316 | stress |
| 8.0 | cartesian_multi_arm | 1.9000 | 0.2375 | 1563 | 0.3123 | -449703.3606 | stress |
| 8.0 | gantry_multi_head | 2.1667 | 0.2708 | 1836 | 0.3672 | -393127.5269 | stress |
| 8.0 | rod_link_grabber_array | 1.7333 | 0.2167 | 929 | 0.1858 | -478857.8673 | stress |

## Table B: Score Dominance By Rate

| Arrival Rate | Throughput Reward % | Deficit Penalty % | Waiting Penalty % | Conflict Penalty % | Cost + Complexity % | Regime |
|---:|---:|---:|---:|---:|---:|---|
| 0.5 | 46.3% | 0.0% | 0.0% | 1.3% | 51.3% | contested |
| 1.0 | 61.1% | 0.0% | 0.2% | 1.9% | 36.6% | contested |
| 1.5 | 68.2% | 0.0% | 0.4% | 1.9% | 29.5% | contested |
| 2.0 | 63.5% | 6.8% | 1.5% | 2.6% | 25.4% | contested |
| 3.0 | 43.2% | 29.3% | 4.8% | 1.8% | 20.8% | edge |
| 4.0 | 30.9% | 43.3% | 7.8% | 1.5% | 16.4% | edge |
| 5.0 | 23.6% | 51.7% | 9.6% | 1.3% | 13.7% | edge |
| 6.0 | 20.1% | 55.9% | 10.6% | 1.1% | 12.2% | stress |
| 8.0 | 15.3% | 61.8% | 11.0% | 1.0% | 10.8% | stress |

## Table C: Regime Summary

| Arrival Rate | Top Family | Second Family Gap | Families Near Target | Regime | Use For Claims |
|---:|---|---:|---:|---|---|
| 0.5 | gantry_multi_head | 353.5174 | 3 | contested | False |
| 1.0 | gantry_multi_head | 5674.6862 | 3 | contested | False |
| 1.5 | gantry_multi_head | 12571.1248 | 3 | contested | False |
| 2.0 | gantry_multi_head | 28245.3846 | 3 | contested | True |
| 3.0 | gantry_multi_head | 36151.3718 | 0 | edge | False |
| 4.0 | gantry_multi_head | 41639.9297 | 0 | edge | False |
| 5.0 | gantry_multi_head | 43212.8036 | 0 | edge | False |
| 6.0 | gantry_multi_head | 57060.7285 | 0 | stress | False |
| 8.0 | gantry_multi_head | 56575.8337 | 0 | stress | False |

## Selection Diagnostics

- policy result: `highest_contested`
- qualified rates: `[{'arrival_rate_fruit_per_s': 0.5, 'regime_label': 'contested'}, {'arrival_rate_fruit_per_s': 1.0, 'regime_label': 'contested'}, {'arrival_rate_fruit_per_s': 1.5, 'regime_label': 'contested'}, {'arrival_rate_fruit_per_s': 2.0, 'regime_label': 'contested'}, {'arrival_rate_fruit_per_s': 3.0, 'regime_label': 'edge'}, {'arrival_rate_fruit_per_s': 4.0, 'regime_label': 'edge'}, {'arrival_rate_fruit_per_s': 5.0, 'regime_label': 'edge'}]`
- rejected rates: `[{'arrival_rate_fruit_per_s': 6.0, 'regime_label': 'stress', 'reasons': ['regime is stress-classified']}, {'arrival_rate_fruit_per_s': 8.0, 'regime_label': 'stress', 'reasons': ['regime is stress-classified', 'deficit_plus_waiting_fraction 0.728231 exceeds threshold 0.700000']}]`
