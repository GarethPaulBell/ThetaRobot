# Inner And Middle Loop Background Notes

- Date: `2026-03-15`
- Intended audience: agent working on Theta inner-loop trajectory realism and middle-loop coordination realism
- Scope: current project state, current code paths, recent reachable-volume motion package, main constraints, and likely next work

## 1. Current benchmark framing

Theta is currently a comparative architecture benchmark across:
- `cartesian_multi_arm`
- `rod_link_grabber_array`
- `gantry_multi_head`

The benchmark is now explicitly regime-aware.

Current interpretation from the latest authoritative audit sweep:
- primary comparative benchmark: `2.0 fruit/s`
- engineering stretch target: `3.0 fruit/s`
- stress benchmark: `8.0 fruit/s`

Important current conclusion boundary:
- `gantry_multi_head` is the current winner under the present evaluator
- that is still a structured model conclusion, not a final real-world machine verdict

Current confidence is still `low` because the remaining ranking-sensitive realism gaps are upstream geometry and scheduler realism, not scoring legibility.

Current cross-family feasibility skew from the latest audit sweep:
- cartesian feasible fraction: `0.312288`
- gantry feasible fraction: `0.3672`
- rod feasible fraction: `0.1858`

This still matters because anything done in the inner or middle loop should be evaluated against the possibility that rod is being penalized by representation bias, not just physical weakness.

## 2. What changed recently

The main recent inner/middle-loop change is a new reachable-volume motion package.

New module:
- `theta/theta_core/motion_archetypes.py`

New generic motion archetypes:
- `direct_corridor`
- `vertical_first`
- `safe_shell`
- `arc_detour`

New coarse zonal workspace representation:
- `source_local`
- `destination_local`
- `shared_corridor`
- `high_clearance`
- `safe_shell`
- `congested_release_band`

Important compatibility choice:
- the canonical benchmark config in `theta/benchmark/task_model.yaml` still enables only `direct_corridor`
- that preserves old baseline behavior by default
- expanded motion is currently exercised explicitly through ablation or config overrides

Reason for that choice:
- keep the pre-existing benchmark baseline reproducible
- allow a clean `direct only` vs `expanded archetypes` comparison

## 3. Current inner-loop architecture

Primary files:
- `theta/theta_core/trajectory_estimator.py`
- `theta/theta_core/motion_archetypes.py`
- `theta/theta_core/search.py`

### 3.1 Baseline path

When `reachable_volume_motion.enabled_archetypes` is only `["direct_corridor"]`:
- `estimate_trajectory()` stays on the older cached corridor-style estimator
- it uses family-specific reduced path formulas plus envelope calibration
- output remains candidate-level, not transfer-level

Key retained baseline quantities:
- `trajectory_time_s`
- `energy_proxy`
- `path_length_m`
- `trajectory_calibration_factor`
- `trajectory_lateral_path_m`
- `trajectory_vertical_path_m`
- `trajectory_envelope_penalty_m`

### 3.2 Expanded motion path

When more than one archetype is enabled:
- `estimate_trajectory()` delegates to `motion_archetypes.evaluate_transfer_motion()`
- the search-stage trajectory estimate uses a representative transfer task
- the coordination simulator later performs actual per-transfer selection during task simulation

Per transfer, Theta now computes:
- `travel_time_est`
- `clearance_margin`
- `conflict_exposure`
- `shared_volume_exposure`
- `local_zone_exposure`
- `reentry_cost`
- `blocked_release_risk`
- `packaging_violation_risk`
- `admissible`

Current selection rule:
- evaluate all enabled archetypes
- discard inadmissible archetypes
- choose the admissible archetype with the lowest heuristic selection cost

Current heuristic nature:
- this is still not region-to-region motion planning
- it is a coarse topology selector over proxy geometry
- the new package is mainly a bias-reduction probe, not yet an engineering-grade motion solver

### 3.3 Inner-loop diagnostics now exposed

Search/evaluation metrics now include:
- `trajectory_selected_archetype`
- `trajectory_candidate_archetype_count`
- `trajectory_admissible_archetype_count`
- `trajectory_clearance_margin`
- `trajectory_conflict_exposure`
- `trajectory_shared_volume_exposure`
- `trajectory_local_zone_exposure`
- `trajectory_reentry_cost`
- `trajectory_blocked_release_risk`
- `trajectory_packaging_violation_risk`

The benchmark summary now also exposes motion-archetype family summaries through:
- `motion_archetype_summary`

### 3.4 Inner-loop limitations that still matter

Even after the new package, the inner loop is still limited by:
- no actual reachable start/end volume optimization
- no geometric corridor solver
- no explicit object pose or grasp-state geometry
- no coupling to a true occupancy-aware scheduler
- no learned or calibrated topology choice against physical data

The latest audit report still describes the dominant inner-loop realism gap as:
- motion over actual reachable volumes instead of corridor-style proxies

## 4. Current middle-loop architecture

Primary file:
- `theta/theta_core/coordination_sim.py`

### 4.1 What the scheduler is today

The current middle loop is still a heuristic reservation simulator, not a planner.

Core structure:
- build workers from family geometry
- generate arrival schedule over the evaluation horizon
- assign each task to the worker with the earliest predicted finish
- attempt reservations with iterative delay pushing
- simulate failures, retries, place congestion, and completion

The scheduler reasons in phases:
- pick
- transfer
- place

### 4.2 Current conflict logic

Current conflict sources include:
- pick-zone conflicts
- place-zone conflicts
- corridor conflicts during transfer
- blocked release events

Current reservation mechanism:
- create a reservation plan for a task
- compare it against active reservations
- if conflicts exist, push the start time later
- repeat for a bounded number of iterations

This is still greedy and local:
- no global optimization over multiple pending tasks
- no explicit 3D occupancy reservation table
- no time-expanded search
- no multi-agent routing

### 4.3 Expanded-motion effect inside the middle loop

When expanded archetypes are enabled:
- worker-level service-time prediction can select a non-direct motion topology
- reservation plans carry a transfer polyline instead of only a straight corridor proxy
- corridor conflict checks can use polyline separation and zone-exposure overlap
- per-candidate run metrics track actual archetype usage over the simulated transfers

Direct compatibility remains:
- if both compared transfers are `direct_corridor`, the old direct-vs-direct corridor conflict rule is preserved

### 4.4 Middle-loop diagnostics now exposed

Existing diagnostics still available:
- `reservation_delay_s`
- `shared_zone_delay_s`
- `corridor_delay_s`
- `shared_zone_conflicts`
- `corridor_conflicts`
- `pick_zone_conflicts`
- `place_zone_conflicts`
- `blocked_release_events`
- `shared_zone_occupied_fraction`
- `corridor_occupied_fraction`

New motion-linked coordination diagnostics:
- `motion_archetype_selection_counts`
- `motion_non_direct_selection_rate`
- `motion_shared_volume_exposure_mean`
- `motion_local_zone_exposure_mean`
- `motion_blocked_release_risk_mean`
- `motion_packaging_violation_risk_mean`
- `motion_selected_archetype`

### 4.5 Middle-loop limitations that still matter

The latest audit still identifies the middle loop as the clearest realism bottleneck.

Why:
- congestion is visible but still generated by heuristic rules
- blocked release remains a derived symptom, not a result of explicit occupancy planning
- transfer conflict checks are still proxy geometry, even with the new archetype polylines
- task assignment is still earliest-finish greedy rather than congestion-aware planning

The core missing realism term is still:
- occupancy-aware multi-agent scheduling in 3D with explicit temporal-spatial reservation logic

## 5. Current config and execution model

Primary config:
- `theta/benchmark/task_model.yaml`

Current motion section:
- `reachable_volume_motion.enabled_archetypes: [direct_corridor]`
- zonal workspace parameters are already present

Benchmark runner override path:
- `theta/evals/benchmark_runner.py`

Relevant override:
- `enabled_motion_archetypes`

This means agents can compare:
- baseline direct-only behavior
- expanded all-archetype behavior

without changing canonical config permanently.

## 6. Current ablation support

Primary file:
- `theta/evals/ablation_runner.py`

Current supported experiment:
- baseline: `direct_corridor` only
- expanded: all four archetypes enabled
- default comparison rates: `2.0` and `3.0 fruit/s`
- fixed seeds

Current output compares:
- feasible fraction delta
- waiting delta
- blocked release delta
- shared occupancy delta
- attained fraction delta
- selected archetype frequency by family
- non-direct selection rate by family

This runner exists specifically to answer:
- is rod underperformance partly due to motion-representation bias?

## 7. Suggested mental model for the next agent

Treat the current state as:
- a better diagnostic scaffold
- not yet a final realism upgrade

The new motion package is useful because it separates:
- "rod loses because motion representation forced straight corridors"
from
- "rod loses even when generic non-direct transfer topologies are allowed"

But it does not yet solve:
- true geometry
- true scheduling
- true coupling between geometry, trajectory, and coordination

## 8. Good next tasks for inner-loop work

High-value inner-loop directions:
- replace heuristic archetype admissibility with region-to-region reachable-volume checks
- make transfer selection depend on explicit reachable start/end volumes instead of only point proxies
- push more geometry from reachability into motion selection so admissibility is less duplicated
- improve candidate-specific calibration of archetype cost rather than family-level heuristics
- expose why each archetype was rejected for a transfer, not only the selected one
- measure whether non-direct archetypes materially improve rod at `2.0` and `3.0 fruit/s`

Questions worth answering:
- do non-direct archetypes meaningfully reduce rod blocked-release pressure?
- do they change attained fraction more than they change waiting?
- do they improve rod enough to change order, or only reduce the gap?

## 9. Good next tasks for middle-loop work

High-value middle-loop directions:
- replace iterative delay-pushing with explicit spatiotemporal reservations
- model shared occupancy over 3D zones instead of using only delay heuristics
- make task assignment congestion-aware rather than earliest-finish greedy
- explicitly reserve release-band occupancy, not just transfer occupancy
- support multi-step conflicts between pick, transfer, and place occupancy windows
- distinguish between local-zone blockage and shared-workspace blockage more cleanly

Questions worth answering:
- how much of waiting is assignment error vs unavoidable congestion?
- how many blocked-release events remain after occupancy-aware scheduling?
- does gantry still dominate when congestion is planned instead of heuristically delayed?

## 10. Practical file map

Inner loop:
- `theta/theta_core/trajectory_estimator.py`
- `theta/theta_core/motion_archetypes.py`
- `theta/theta_core/search.py`

Middle loop:
- `theta/theta_core/coordination_sim.py`

Benchmark/report plumbing:
- `theta/evals/benchmark_runner.py`
- `theta/theta_core/experiment_log.py`
- `theta/evals/ablation_runner.py`

Current audit framing:
- `theta/results/reports/model_explainer_confidence_audit_sweep_20260314T034925Z.md`

## 11. Useful commands

Run the benchmark with canonical direct-only motion:

```powershell
python theta/evals/benchmark_runner.py
```

Run the motion ablation:

```powershell
python theta/evals/ablation_runner.py
```

Run focused tests around the current package:

```powershell
python -m unittest theta.tests.test_architecture_grammar
python -m unittest theta.tests.test_ablation_runner
python -m unittest theta.tests.test_regime_sweep_integration
```

## 12. Bottom line

If you are working on the inner and middle loops, the main project fact to keep in mind is this:

Theta is now honest enough to show where the realism deficit lives, but it is not yet realistic enough to settle the ranking. The new reachable-volume motion archetype package is a useful probe for motion-representation bias, while the middle loop is still the largest unresolved realism bottleneck because it remains heuristic rather than occupancy-aware.
