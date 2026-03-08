# Ranking Confidence Roadmap

## Roadmap summary

This roadmap is based on [model_explainer_confidence_audit_run_20260308T030012Z.md](c:/Users/GGPC/Documents/ThetaRobot/theta/results/reports/model_explainer_confidence_audit_run_20260308T030012Z.md). Six audit findings passed the filter of `confidence <= 3` and `moderate` or `high` ranking impact. The upgrades that now dominate ranking-confidence improvement are: calibrating the throughput/scoring regime so the benchmark is not mainly ranking shared infeasibility, replacing heuristic coordination with more occupancy-aware scheduling and 3D conflict realism, and continuing family-neutral reachability calibration with emphasis on rod feasible density.

## Prioritized roadmap

### 1. Throughput-regime calibration and dual-regime benchmark framing

- Current model(s): `Scoring model`, `Benchmark task model`
- Priority score: `6`
- Why this can change architecture ranking confidence: the current verdict is still driven by a winner that reaches only `15.8333%` of target, so the benchmark is still mainly ranking how architectures fail rather than how they compete near a meaningful operating point.
1. Improvement objective
   Recalibrate the benchmark so architecture ranking can be interpreted separately in a realistic contested regime and in the current stress regime.
2. Technical implementation plan
   Extend [theta/benchmark/task_model.yaml](c:/Users/GGPC/Documents/ThetaRobot/theta/benchmark/task_model.yaml), [theta/benchmark/scoring.yaml](c:/Users/GGPC/Documents/ThetaRobot/theta/benchmark/scoring.yaml), [theta/evals/sensitivity_runner.py](c:/Users/GGPC/Documents/ThetaRobot/theta/evals/sensitivity_runner.py), and [theta/evals/benchmark_runner.py](c:/Users/GGPC/Documents/ThetaRobot/theta/evals/benchmark_runner.py) so the benchmark can report both a calibrated contested-throughput band and the existing high-stress band. Add a small fixed set of alternate target regimes and make the report separate "stress ranking" from "contested ranking" rather than collapsing both into one table. Keep the active scoring formula inspectable, but reduce reliance on a single target that no family can approach.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `high` because a regime where multiple families can approach target can reorder families that currently differ mainly by deficit magnitude.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 8`

### 2. Occupancy-aware coordination and 3D conflict scheduling

- Current model(s): `Middle-loop coordination model`
- Priority score: `6`
- Why this can change architecture ranking confidence: scheduling, collisions, and 3D shared-workspace geometry are still handled heuristically, so the current queue and conflict numbers may be the strongest remaining source of ranking distortion.
1. Improvement objective
   Replace the current event-based blocking proxy with a coordination model that reasons more directly about workspace occupancy, reservation timing, and collision-causing geometry.
2. Technical implementation plan
   Rework [theta/theta_core/coordination_sim.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/coordination_sim.py) around lightweight time-window reservation of pick, transfer, and place corridors. Track per-worker corridor occupancy, shared-zone contention, and delayed-release effects instead of only overlap plus family gap heuristics. Add explicit diagnostics for reservation conflicts, corridor blocking time, and 3D shared-zone usage, then feed those into [theta/theta_core/search.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/search.py) and benchmark reports so queueing, collisions, and geometry can be audited separately.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `high` because the current operating point is dominated by waiting and interference, and better scheduling realism can materially reorder families.
5. Estimated development effort
   `large`
6. Recommended sprint grouping
   `Sprint 8`

### 3. Rod-focused reachability and family-neutral feasible-density calibration

- Current model(s): `Reachability / feasibility screen`
- Priority score: `6`
- Why this can change architecture ranking confidence: Sprint 7 fixed the worst cartesian distortion, but rod still has materially lower feasible density, so the prefilter can still bias which families are allowed to compete.
1. Improvement objective
   Continue feasibility calibration so rod candidates are screened by more realistic region-to-region workspace logic rather than by conservative extent and interference proxies.
2. Technical implementation plan
   Extend [theta/theta_core/reachability.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/reachability.py) and [theta/theta_core/candidate_geometry.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/candidate_geometry.py) with explicit source-to-destination envelope checks for rod sweep coverage, lateral workspace holes, and carriage-plus-link transfer corridors. Preserve the current fast reject path, but add family-specific second-stage diagnostics that show why rod fails: insufficient source coverage, insufficient destination coverage, corridor clash, or packaging shortfall. Use those diagnostics to reduce proxy-heavy rejection reasons such as `rod_interference_risk`.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `high` because changing rod feasible density changes whether rod is losing on evaluation or being filtered out before full comparison.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 9`

### 4. Region-to-region trajectory corridor modeling

- Current model(s): `Inner-loop trajectory model`
- Priority score: `6`
- Why this can change architecture ranking confidence: as family feasibility becomes more balanced, the next ranking distortion is likely to come from reduced travel summaries that still ignore actual reachable start/end corridor choices.
1. Improvement objective
   Upgrade travel timing from compressed span heuristics to candidate-specific region-to-region corridor estimates that are consistent with the reachability and coordination layers.
2. Technical implementation plan
   Extend [theta/theta_core/trajectory_estimator.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/trajectory_estimator.py) so trajectory estimates use explicit pick corridor, transfer corridor, and place corridor components derived from reachability outputs. Save those components in the per-candidate metrics and use them consistently in coordination reservation timing. Keep the model reduced and deterministic, but make it geometry-linked rather than relying on a single aggregate path summary.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `high` because better corridor timing can reshuffle families once they are closer on feasibility and throughput.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 9`

### 5. Pose and grasp-state handling realism

- Current model(s): `Benchmark task model`
- Priority score: `4`
- Why this can change architecture ranking confidence: the task model now includes bursts, congestion, and retries, but it still treats objects as position-only work items rather than pose- and grasp-conditioned tasks.
1. Improvement objective
   Add the smallest extra realism layer that makes handling difficulty depend on object pose and graspability rather than only timing variability.
2. Technical implementation plan
   Extend [theta/benchmark/task_model.yaml](c:/Users/GGPC/Documents/ThetaRobot/theta/benchmark/task_model.yaml) and [theta/theta_core/coordination_sim.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/coordination_sim.py) with bounded pose classes or grasp-difficulty classes that affect retry probability, settle time, and handling delay. Keep the implementation scenario-based and explicit rather than moving into full perception simulation.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `moderate` because architectures with thin margins or weak handling slack may lose relative advantage once grasp difficulty is not uniform.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 10`

### 6. Load- and stiffness-aware family cost calibration

- Current model(s): `Cost model`
- Priority score: `4`
- Why this can change architecture ranking confidence: the cost model is now inspectable and broader than before, but remaining structural and integration proxies can still move ranking once top-family score margins narrow further.
1. Improvement objective
   Reduce the largest remaining family cost compression without turning the benchmark into a full BOM estimator.
2. Technical implementation plan
   Expand [theta/benchmark/cost_model.yaml](c:/Users/GGPC/Documents/ThetaRobot/theta/benchmark/cost_model.yaml) and [theta/theta_core/scoring.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/scoring.py) with a small set of load- and stiffness-aware structural multipliers, plus one or two family-specific integration terms tied to mover span, linkage length, or required structure size. Wire these into [theta/evals/sensitivity_runner.py](c:/Users/GGPC/Documents/ThetaRobot/theta/evals/sensitivity_runner.py) so their effect remains visible rather than hidden in the base score.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `moderate` because the main winner is still throughput-led, but cost compression can still reorder families once performance gets closer.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 10`

## Excluded items

- `Architecture grammar` is excluded because its confidence is now `4 / 5`, and the remaining issue is downstream feasible-density calibration rather than grammar expansion.
- `Search process` is excluded because its confidence is now `4 / 5`, and the practical imbalance that remains is mostly inherited from reachability and regime choice rather than from search generation itself.
- `Result interpretation` is excluded because its confidence is now `4 / 5`, and reporting is no longer the main limiter on ranking trust.
