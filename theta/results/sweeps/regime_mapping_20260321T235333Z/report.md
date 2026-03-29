# Theta Regime Mapping Report (theta_genotype_catalog_benchmark_v1)

- Regime mapping ID: `20260321T235333Z`
- Baseline winner: `rod_triple_fastlane`
- Baseline family: `rod_link_grabber_array`
- Winner stability fraction: `0.555556`
- Winner basin class: `sharp_peak`
- Recommended decision: `choose a broader-basin architecture`

## Boundary Summary

| Axis | First Degradation | First Failure | First Inversion |
|---|---|---|---|
| Throughput Pressure | Below target (cost / complexity trade-off) | not reached | Below target (cost / complexity trade-off) |
| Geometry Complexity | Lane-like (coordination / congestion collapse) | not reached | Lane-like (coordination / congestion collapse) |
| Coordination Density | Stressed congestion (coordination / congestion collapse) | not reached | Stressed congestion (coordination / congestion collapse) |

## Regime Points

| Axis | Level | Winner | Stable | Degraded | Failed | Inverted | Failure Mode |
|---|---|---|---|---|---|---|---|
| Throughput Pressure | Below target | rod_dual_longstroke | False | True | False | True | cost / complexity trade-off |
| Throughput Pressure | At target | rod_triple_fastlane | True | False | False | False | n/a |
| Throughput Pressure | Above target | rod_triple_fastlane | True | True | False | False | coordination / congestion collapse |
| Throughput Pressure | Clearly stressed | rod_triple_fastlane | True | True | False | False | coordination / congestion collapse |
| Geometry Complexity | Lane-like | rod_fixedpoint_widearc | False | True | False | True | coordination / congestion collapse |
| Geometry Complexity | Moderately richer | rod_dual_longstroke | False | True | False | True | cost / complexity trade-off |
| Geometry Complexity | Strongly constrained | rod_triple_fastlane | True | False | False | False | n/a |
| Coordination Density | Low conflict | rod_triple_fastlane | True | False | False | False | n/a |
| Coordination Density | Current level | rod_triple_fastlane | True | False | False | False | n/a |
| Coordination Density | Elevated conflict | rod_triple_fastlane | True | False | False | False | n/a |
| Coordination Density | Stressed congestion | rod_dual_longstroke | False | True | False | True | coordination / congestion collapse |

## Plant-Fit Interpretation

- Retrofit-style or irregular geometry environments may prefer a broader-basin alternative.

## Control vs Architecture

- Control policy and congestion management materially affect performance near the mapped coordination boundary.

## Boundary Artifacts

- `stable_case` available: `True`
- `stable_case` point: `Geometry Complexity / Strongly constrained`
- `stable_case` summary_path: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\geometry_complexity\constrained\summary.json`
- `stable_case` explanation: `Winner remains inside its basin at this regime point.`
- `degraded_case` available: `True`
- `degraded_case` point: `Throughput Pressure / Below target`
- `degraded_case` summary_path: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\below_target\summary.json`
- `degraded_case` explanation: `cost / complexity trade-off`
- `failed_case` available: `False`
- `failed_case` explanation: `No matching regime point was observed within the bounded sweep.`
- `inversion_case` available: `True`
- `inversion_case` point: `Throughput Pressure / Below target`
- `inversion_case` summary_path: `C:\Users\GGPC\Documents\ThetaRobot\theta\results\sweeps\regime_mapping_20260321T235333Z\throughput_pressure\below_target\summary.json`
- `inversion_case` explanation: `cost / complexity trade-off`
