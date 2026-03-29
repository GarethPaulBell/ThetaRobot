# Sprint 10 Implementation Brief

## Title

**Sprint 10: Coordination Realism and Feasibility Neutrality**

## Objective

Improve confidence in architecture ranking by upgrading the two remaining highest-impact realism bottlenecks in the current comparative regime:

- occupancy-aware coordination and 3D conflict handling
- family-neutral feasibility and reachable-volume geometry

This sprint should not add broad new benchmark features. It should improve the realism of the existing ranking pipeline at the selected primary comparative benchmark of `2.0 fruit/s`, while preserving the `8.0 fruit/s` stress benchmark as a secondary lens.

## Problem statement

Sprint 9 fixed the regime interpretation problem, but it also made the remaining modeling bottlenecks much clearer.

- At `2.0 fruit/s`, all three families are now in a meaningful contest band, so ranking margins are no longer dominated by global overload.
- Rod still has materially lower feasible density than gantry or cartesian, which means prefilter asymmetry can still shape the contest before scoring.
- Coordination is still heuristic. The selected comparative winner shows non-trivial waiting and conflict, and the `8.0 fruit/s` stress regime still exhibits very large reservation, corridor, and shared-zone conflict counts.
- Trajectory realism is still limited by corridor-style transfer estimation, but the immediate next risk is scheduler and feasibility distortion rather than pure travel calibration in isolation.

Sprint 10 should answer:

> If Theta compares families at a meaningful operating point, are the remaining ranking differences still mostly coming from geometry and scheduling approximations rather than real architecture advantages?

## Scope

### In scope

- occupancy-aware coordination instrumentation and scheduling logic
- explicit shared-zone and corridor reservation handling
- family-neutral feasibility calibration, especially rod
- stronger region-to-region coverage instrumentation
- coordination and feasibility artifacts that make ranking bias auditable

### Out of scope

- full physics integration
- full motion planner replacement
- cost model redesign
- major search redesign
- benchmark-regime redesign

## Required deliverables

1. occupancy-aware coordination upgrade
2. feasibility-neutrality calibration pass
3. region-to-region coverage diagnostics
4. updated benchmark artifacts exposing coordination and feasibility bias
5. tests covering new scheduler and feasibility logic

## Workstreams

### 1. Occupancy-aware coordination upgrade

#### Improvement objective

Replace the current heuristic coordination layer with a stronger reservation-style scheduler that reasons about shared occupancy in pick, transfer, and place phases.

#### Technical implementation plan

- Extend `theta/theta_core/coordination_sim.py` to model task phases as occupancy claims over shared zones and transfer corridors.
- Track per-worker reservation windows instead of only earliest-finish assignment.
- Add explicit conflict classes:
  - shared pick-zone overlap
  - transfer corridor overlap
  - place-zone overlap
  - dead-time induced by blocked release
- Separate these from simple queue delay so the scorer and reports can distinguish congestion source, not just total delay.
- Emit per-candidate diagnostics for:
  - reservation wait time
  - shared-zone occupied fraction
  - corridor occupied fraction
  - conflict counts by class
  - blocked-release or recirculation count if modeled

#### Expected confidence improvement

`3 -> 4`

#### Expected ranking sensitivity

`high` because the selected `2.0 fruit/s` regime is close enough that improved 3D conflict handling can plausibly reorder gantry, cartesian, and rod.

#### Estimated development effort

`large`

### 2. Feasibility-neutrality calibration

#### Improvement objective

Reduce family-specific prefilter distortion so all families enter the comparative benchmark from a more neutral feasible region.

#### Technical implementation plan

- Extend `theta/theta_core/reachability.py` and `theta/theta_core/candidate_geometry.py` with explicit region-to-region coverage checks instead of only extent-style reach heuristics.
- Add family-specific but comparable coverage measures for:
  - source region accessibility
  - destination region accessibility
  - overlap of feasible pick-to-place corridors
  - packaging-limited workspace loss
- Add more explicit diagnostics for rod rejection causes so rod feasibility loss is separated into coverage failure, packaging failure, and interference risk.
- Preserve the current fast reject path, but add a calibrated second-stage geometric assessment for borderline candidates.

#### Expected confidence improvement

`3 -> 4`

#### Expected ranking sensitivity

`high` because feasibility still determines which candidates get to participate in the contest at all.

#### Estimated development effort

`medium`

### 3. Reachable-volume trajectory follow-through

#### Improvement objective

Tie motion estimation more directly to the upgraded feasibility and occupancy geometry so travel remains consistent with the new scheduler and coverage model.

#### Technical implementation plan

- Extend `theta/theta_core/trajectory_estimator.py` so transfer estimates consume region-to-region envelope outputs rather than only compressed corridor summaries.
- Add candidate-level start/end corridor selection heuristics that are consistent with the new occupancy and feasibility diagnostics.
- Emit travel decomposition metrics that make it clear whether a family is being penalized for vertical travel, lateral travel, corridor restriction, or envelope loss.

#### Expected confidence improvement

`3 -> 4`

#### Expected ranking sensitivity

`high` because the contested regime is close enough that geometry-consistent travel penalties can still change family ordering.

#### Estimated development effort

`medium`

## Acceptance criteria

### Coordination

- benchmark outputs distinguish reservation delay, blocking delay, and queue delay
- conflict counts are broken down by conflict class
- shared occupancy metrics are available in run summaries
- the top candidates at `2.0 fruit/s` are no longer explained only by aggregate heuristic waiting

### Feasibility

- run artifacts report richer family-specific coverage diagnostics
- rod rejection causes are more granular than a single aggregate feasibility loss
- second-stage geometry assessment is visible in outputs and report summaries

### Trajectory

- trajectory metrics reflect reachable-volume or corridor-selection outputs from the upgraded geometry layer
- run artifacts expose travel decomposition that can be inspected family by family

### Reporting

- benchmark summary or regime artifacts make it easy to inspect whether ranking differences are coming from:
  - feasibility filtering
  - scheduler congestion
  - travel geometry

## Suggested file targets

- `theta/theta_core/coordination_sim.py`
- `theta/theta_core/reachability.py`
- `theta/theta_core/candidate_geometry.py`
- `theta/theta_core/trajectory_estimator.py`
- `theta/theta_core/search.py`
- `theta/evals/benchmark_runner.py`
- `theta/evals/regime_summary.py`
- `theta/tests/test_architecture_grammar.py`
- `theta/tests/test_benchmark_smoke.py`

## Definition of done

Sprint 10 is done when:

1. Theta exposes occupancy-aware conflict structure instead of only aggregate waiting and conflict penalties.
2. Theta reports family-neutral feasibility diagnostics that make rod asymmetry inspectable.
3. Trajectory estimates are tied more explicitly to reachable geometry outputs.
4. The `2.0 fruit/s` comparative benchmark can be re-audited with more confidence that ranking differences are not mostly prefilter or scheduler artifacts.

## Expected outcome

At the end of Sprint 10, Theta should still be regime-aware, but the main comparative benchmark should rely less on heuristic congestion and less on family-asymmetric feasibility filtering. The goal is not to prove the winner family yet. The goal is to make the comparative ranking substantially more about architecture tradeoffs and less about geometry and scheduler simplifications.
